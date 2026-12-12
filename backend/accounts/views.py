from django.conf import settings
from django.middleware.csrf import get_token
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from .cookies import clear_refresh_cookie, set_refresh_cookie
from .csrf import enforce_csrf
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
)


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
        return Response({"detail": "Password changed successfully."})
