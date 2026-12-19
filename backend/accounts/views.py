from django.conf import settings
from django.contrib.auth.models import update_last_login
from django.middleware.csrf import get_token
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt import settings as simplejwt_settings
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from .cookies import clear_refresh_cookie, set_refresh_cookie
from .csrf import enforce_csrf
from .emails import send_password_reset_email
from .models import User
from .serializers import (
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    LoginSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
    UserSerializer,
)
from .tokens import blacklist_all_refresh_tokens, make_password_reset_token


class CsrfTokenView(APIView):
    """GET /api/v1/auth/csrf/

    Returns a CSRF token and makes sure the readable "csrftoken" cookie is set.
    React calls this once, then sends the token in the X-CSRFToken header for
    login, refresh and logout.
    """

    permission_classes = [AllowAny]
    throttle_scope = "csrf"

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class RegisterView(APIView):
    """POST /api/v1/auth/register/ - create an account (no auto-login)."""

    permission_classes = [AllowAny]
    throttle_scope = "register"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """POST /api/v1/auth/login/

    Returns a short-lived access token in the JSON body and stores the
    long-lived refresh token in an HttpOnly cookie.
    """

    permission_classes = [AllowAny]
    throttle_scope = "login"

    def post(self, request):
        # Login sets a cookie, so it must be protected against login CSRF.
        enforce_csrf(request)

        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]

        refresh = RefreshToken.for_user(user)

        # SimpleJWT only applies UPDATE_LAST_LOGIN inside its own
        # TokenObtainPairSerializer. This view issues tokens itself, so honour
        # the same setting here. It runs only after the credentials were
        # accepted, so a failed login never touches last_login. The setting is
        # read through the module because SimpleJWT replaces its api_settings
        # object when settings change, so an imported reference can go stale.
        if simplejwt_settings.api_settings.UPDATE_LAST_LOGIN:
            update_last_login(None, user)

        response = Response(
            {
                "access": str(refresh.access_token),
                "user": UserSerializer(user).data,
            }
        )
        set_refresh_cookie(response, str(refresh))
        return response


class RefreshView(APIView):
    """POST /api/v1/auth/refresh/

    Reads the refresh token from the HttpOnly cookie, rotates it (issues a new
    refresh token and blacklists the old one), and returns a new access token.
    """

    permission_classes = [AllowAny]
    throttle_scope = "refresh"

    def post(self, request):
        enforce_csrf(request)

        raw_refresh = request.COOKIES.get(settings.REFRESH_TOKEN_COOKIE_NAME)
        if not raw_refresh:
            return Response(
                {"detail": "Refresh token cookie is missing."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        serializer = TokenRefreshSerializer(data={"refresh": raw_refresh})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError:
            response = Response(
                {"detail": "Refresh token is invalid or expired."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
            clear_refresh_cookie(response)
            return response

        data = serializer.validated_data
        response = Response({"access": data["access"]})
        if data.get("refresh"):
            set_refresh_cookie(response, data["refresh"])
        return response


class LogoutView(APIView):
    """POST /api/v1/auth/logout/ - blacklist the refresh token and clear it.

    AllowAny on purpose: logout must still work when the access token has
    already expired. The refresh cookie itself is the credential here, and it
    is protected by the CSRF check.
    """

    permission_classes = [AllowAny]
    throttle_scope = "logout"

    def post(self, request):
        enforce_csrf(request)

        raw_refresh = request.COOKIES.get(settings.REFRESH_TOKEN_COOKIE_NAME)
        if raw_refresh:
            try:
                RefreshToken(raw_refresh).blacklist()
            except TokenError:
                # Already expired or invalid: clearing the cookie is enough.
                pass

        response = Response({"detail": "Logged out successfully."})
        clear_refresh_cookie(response)
        return response


class MeView(APIView):
    """GET /api/v1/auth/me/ - profile of the authenticated user."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ChangePasswordView(APIView):
    """POST /api/v1/auth/change-password/ - requires the current password."""

    permission_classes = [IsAuthenticated]
    throttle_scope = "change_password"

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        # A password change logs the user out everywhere: revoke every refresh
        # token and clear the browser's refresh cookie.
        blacklist_all_refresh_tokens(request.user)

        response = Response({"detail": "Password changed successfully."})
        clear_refresh_cookie(response)
        return response


class ForgotPasswordView(APIView):
    """POST /api/v1/auth/forgot-password/

    Always returns the same message, whether or not the email is registered.
    This prevents attackers from using the endpoint to discover accounts.
    """

    permission_classes = [AllowAny]
    throttle_scope = "forgot_password"

    GENERIC_MESSAGE = (
        "If an account with that email exists, a password reset link has been sent."
    )

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]

        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user is not None:
            uid, token = make_password_reset_token(user)
            send_password_reset_email(user, uid, token)

        return Response({"detail": self.GENERIC_MESSAGE})


class ResetPasswordView(APIView):
    """POST /api/v1/auth/reset-password/

    Accepts uid + token from the emailed link and a new password. The token is
    signed, expires, and stops working once the password changes.
    """

    permission_classes = [AllowAny]
    throttle_scope = "reset_password"

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Reset also logs the user out everywhere.
        blacklist_all_refresh_tokens(user)

        response = Response({"detail": "Password has been reset successfully."})
        clear_refresh_cookie(response)
        return response


class DashboardView(APIView):
    """GET /api/v1/dashboard/ - protected landing data for the React app."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {
                "user": UserSerializer(request.user).data,
                "currency": "NPR",
                "summary": {
                    "total_income": 0,
                    "total_expenses": 0,
                    "balance": 0,
                    "monthly_budget": 0,
                    "savings_goal": 0,
                },
                "note": (
                    "Income, expense, budget and savings modules will fill "
                    "these totals in future phases."
                ),
            }
        )
