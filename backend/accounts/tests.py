from django.conf import settings
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken

from .models import User
from .pagination import StandardLimitOffsetPagination

CSRF_URL = "/api/v1/auth/csrf/"
REGISTER_URL = "/api/v1/auth/register/"
LOGIN_URL = "/api/v1/auth/login/"
LOGOUT_URL = "/api/v1/auth/logout/"
REFRESH_URL = "/api/v1/auth/refresh/"
ME_URL = "/api/v1/auth/me/"
CHANGE_PASSWORD_URL = "/api/v1/auth/change-password/"

PASSWORD = "FinSathi@2026"
COOKIE = settings.REFRESH_TOKEN_COOKIE_NAME


class BaseAPITestCase(TestCase):
    def setUp(self):
        # Throttle counters live in the cache, which is not rolled back by
        # TestCase, so reset it before every test.
        cache.clear()
        self.client = APIClient()

    def create_user(self, email="user@example.com", password=PASSWORD, **extra):
        return User.objects.create_user(email=email, password=password, **extra)

    def login(self, email="user@example.com", password=PASSWORD):
        return self.client.post(
            LOGIN_URL, {"email": email, "password": password}, format="json"
        )

    def bearer(self, access_token):
        return {"HTTP_AUTHORIZATION": f"Bearer {access_token}"}


class RegistrationTests(BaseAPITestCase):
    def test_register_success(self):
        response = self.client.post(
            REGISTER_URL,
            {
                "email": "New.User@Example.COM",
                "first_name": "New",
                "last_name": "User",
                "password": PASSWORD,
                "password_confirm": PASSWORD,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["email"], "new.user@example.com")
        self.assertNotIn("password", response.data)

        user = User.objects.get(email="new.user@example.com")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertNotEqual(user.password, PASSWORD)

    def test_register_rejects_duplicate_email_case_insensitively(self):
        self.create_user(email="taken@example.com")
        response = self.client.post(
            REGISTER_URL,
            {
                "email": "TAKEN@example.com",
                "password": PASSWORD,
                "password_confirm": PASSWORD,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_register_rejects_mismatched_passwords(self):
        response = self.client.post(
            REGISTER_URL,
            {
                "email": "mismatch@example.com",
                "password": PASSWORD,
                "password_confirm": "Different@2026",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password_confirm", response.data)

    def test_register_uses_django_password_validators(self):
        response = self.client.post(
            REGISTER_URL,
            {
                "email": "weak@example.com",
                "password": "short",
                "password_confirm": "short",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)


class LoginTests(BaseAPITestCase):
    def test_login_returns_access_token_and_cookie(self):
        self.create_user()
        response = self.login()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertEqual(response.data["user"]["email"], "user@example.com")
        # The refresh token must never appear in the JSON body.
        self.assertNotIn("refresh", response.data)

        cookie = response.cookies[COOKIE]
        self.assertTrue(cookie.get("httponly", False))
        self.assertEqual(cookie.get("samesite"), "Lax")
        self.assertEqual(cookie.get("path"), settings.REFRESH_TOKEN_COOKIE_PATH)
        self.assertEqual(bool(cookie.get("secure", False)), not settings.DEBUG)

    def test_login_is_case_insensitive_for_email(self):
        self.create_user(email="case@example.com")
        response = self.login(email="CASE@Example.COM")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_login_rejects_wrong_password(self):
        self.create_user()
        response = self.login(password="WrongPassword@1")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_rejects_inactive_user(self):
        self.create_user(is_active=False)
        response = self.login()
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_is_rate_limited(self):
        self.create_user()
        for _ in range(5):
            self.login(password="WrongPassword@1")
        response = self.login(password="WrongPassword@1")
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)


class MeTests(BaseAPITestCase):
    def test_me_requires_authentication(self):
        response = self.client.get(ME_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_returns_profile_for_valid_access_token(self):
        self.create_user(first_name="Raj")
        access = self.login().data["access"]

        response = self.client.get(ME_URL, **self.bearer(access))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], "user@example.com")
        self.assertEqual(response.data["first_name"], "Raj")
        self.assertNotIn("password", response.data)

    def test_me_rejects_invalid_token(self):
        response = self.client.get(ME_URL, **self.bearer("not-a-real-token"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class RefreshTests(BaseAPITestCase):
    def test_refresh_requires_cookie(self):
        response = self.client.post(REFRESH_URL, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_rotates_refresh_token(self):
        self.create_user()
        self.login()
        old_cookie = self.client.cookies[COOKIE].value

        response = self.client.post(REFRESH_URL, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertNotIn("refresh", response.data)

        new_cookie = self.client.cookies[COOKIE].value
        self.assertNotEqual(old_cookie, new_cookie)

    def test_old_refresh_token_is_blacklisted_after_rotation(self):
        self.create_user()
        self.login()
        old_cookie = self.client.cookies[COOKIE].value

        self.client.post(REFRESH_URL, format="json")  # rotates
        self.client.cookies[COOKIE] = old_cookie

        response = self.client.post(REFRESH_URL, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_tampered_refresh_token_is_rejected(self):
        self.client.cookies[COOKIE] = "tampered-token"
        response = self.client.post(REFRESH_URL, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class LogoutTests(BaseAPITestCase):
    def test_logout_blacklists_refresh_token(self):
        self.create_user()
        self.login()
        old_cookie = self.client.cookies[COOKIE].value
        before = BlacklistedToken.objects.count()

        response = self.client.post(LOGOUT_URL, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(BlacklistedToken.objects.count(), before + 1)

        # The cookie is cleared (empty value in the test client jar).
        cleared = self.client.cookies.get(COOKIE)
        self.assertTrue(cleared is None or cleared.value == "")

        # The blacklisted refresh token cannot be reused.
        self.client.cookies[COOKIE] = old_cookie
        response = self.client.post(REFRESH_URL, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_without_cookie_is_idempotent(self):
        response = self.client.post(LOGOUT_URL, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_access_token_stays_valid_until_it_expires(self):
        # Documents an important JWT property: logout revokes the refresh
        # token, but an already-issued access token remains valid (15 minutes).
        self.create_user()
        access = self.login().data["access"]
        self.client.post(LOGOUT_URL, format="json")

        response = self.client.get(ME_URL, **self.bearer(access))
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class ChangePasswordTests(BaseAPITestCase):
    def test_change_password_success(self):
        user = self.create_user()
        access = self.login().data["access"]
        new_password = "NewFinSathi@2026"

        response = self.client.post(
            CHANGE_PASSWORD_URL,
            {
                "old_password": PASSWORD,
                "new_password": new_password,
                "new_password_confirm": new_password,
            },
            format="json",
            **self.bearer(access),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        user.refresh_from_db()
        self.assertTrue(user.check_password(new_password))

        # The old password no longer works, the new one does.
        self.assertEqual(self.login(password=PASSWORD).status_code, 401)
        self.assertEqual(self.login(password=new_password).status_code, 200)

    def test_change_password_requires_authentication(self):
        response = self.client.post(
            CHANGE_PASSWORD_URL,
            {
                "old_password": PASSWORD,
                "new_password": "NewFinSathi@2026",
                "new_password_confirm": "NewFinSathi@2026",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_change_password_rejects_wrong_old_password(self):
        self.create_user()
        access = self.login().data["access"]
        response = self.client.post(
            CHANGE_PASSWORD_URL,
            {
                "old_password": "NotMyPassword@1",
                "new_password": "NewFinSathi@2026",
                "new_password_confirm": "NewFinSathi@2026",
            },
            format="json",
            **self.bearer(access),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("old_password", response.data)

    def test_change_password_rejects_mismatched_new_passwords(self):
        self.create_user()
        access = self.login().data["access"]
        response = self.client.post(
            CHANGE_PASSWORD_URL,
            {
                "old_password": PASSWORD,
                "new_password": "NewFinSathi@2026",
                "new_password_confirm": "Different@2026",
            },
            format="json",
            **self.bearer(access),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_change_password_uses_django_password_validators(self):
        self.create_user()
        access = self.login().data["access"]
        response = self.client.post(
            CHANGE_PASSWORD_URL,
            {
                "old_password": PASSWORD,
                "new_password": "12345678",
                "new_password_confirm": "12345678",
            },
            format="json",
            **self.bearer(access),
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("new_password", response.data)


class CsrfProtectionTests(TestCase):
    """These tests use a client that does NOT bypass CSRF checks."""

    def setUp(self):
        cache.clear()
        self.client = APIClient(enforce_csrf_checks=True)
        User.objects.create_user(email="csrf@example.com", password=PASSWORD)

    def csrf_token(self):
        response = self.client.get(CSRF_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data["csrfToken"]

    def test_csrf_endpoint_returns_token_and_readable_cookie(self):
        token = self.csrf_token()
        self.assertTrue(token)
        cookie = self.client.cookies[settings.CSRF_COOKIE_NAME]
        self.assertTrue(cookie.value)
        # Readable by JavaScript so React can copy it into X-CSRFToken.
        self.assertFalse(cookie.get("httponly", False))

    def test_login_requires_csrf(self):
        response = self.client.post(
            LOGIN_URL, {"email": "csrf@example.com", "password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        token = self.csrf_token()
        response = self.client.post(
            LOGIN_URL,
            {"email": "csrf@example.com", "password": PASSWORD},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_refresh_and_logout_require_csrf(self):
        token = self.csrf_token()
        login = self.client.post(
            LOGIN_URL,
            {"email": "csrf@example.com", "password": PASSWORD},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(login.status_code, status.HTTP_200_OK)

        self.assertEqual(
            self.client.post(REFRESH_URL, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(LOGOUT_URL, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            self.client.post(
                REFRESH_URL, format="json", HTTP_X_CSRFTOKEN=token
            ).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.post(
                LOGOUT_URL, format="json", HTTP_X_CSRFTOKEN=token
            ).status_code,
            status.HTTP_200_OK,
        )


class CorsTests(BaseAPITestCase):
    def test_preflight_allows_react_origin_and_csrf_header(self):
        response = self.client.options(
            LOGIN_URL,
            HTTP_ORIGIN=settings.FRONTEND_URL,
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="content-type,x-csrftoken",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.headers["Access-Control-Allow-Origin"], settings.FRONTEND_URL
        )
        self.assertEqual(response.headers["Access-Control-Allow-Credentials"], "true")
        self.assertIn(
            "x-csrftoken",
            response.headers["Access-Control-Allow-Headers"].lower(),
        )


class PaginationAndJwtConfigTests(TestCase):
    def test_limit_offset_pagination_defaults(self):
        paginator = StandardLimitOffsetPagination()
        self.assertEqual(paginator.default_limit, 20)
        self.assertEqual(paginator.max_limit, 100)
        self.assertEqual(
            settings.REST_FRAMEWORK["DEFAULT_PAGINATION_CLASS"],
            "accounts.pagination.StandardLimitOffsetPagination",
        )
        self.assertEqual(settings.REST_FRAMEWORK["PAGE_SIZE"], 20)

    def test_jwt_rotation_and_blacklisting_enabled(self):
        self.assertTrue(settings.SIMPLE_JWT["ROTATE_REFRESH_TOKENS"])
        self.assertTrue(settings.SIMPLE_JWT["BLACKLIST_AFTER_ROTATION"])
        self.assertEqual(
            settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds(), 15 * 60
        )
        self.assertEqual(
            settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].days, 7
        )
