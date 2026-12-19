import re
from datetime import timedelta

from django.conf import settings
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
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
FORGOT_PASSWORD_URL = "/api/v1/auth/forgot-password/"
RESET_PASSWORD_URL = "/api/v1/auth/reset-password/"
DASHBOARD_URL = "/api/v1/dashboard/"

RESET_LINK_PATTERN = re.compile(r"uid=([^&\s]+)&token=([^\s]+)")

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

    def request_password_reset(self, email="user@example.com"):
        """Call forgot-password and return (uid, token) from the sent email."""
        response = self.client.post(
            FORGOT_PASSWORD_URL, {"email": email}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(mail.outbox)
        match = RESET_LINK_PATTERN.search(mail.outbox[-1].body)
        self.assertIsNotNone(match)
        return match.group(1), match.group(2)

    def login_with_new_client(self, email="user@example.com", password=PASSWORD):
        """Create a separate session so revocation can be tested per session."""
        client = APIClient()
        response = client.post(
            LOGIN_URL,
            {"email": email, "password": password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return client, response.data["access"]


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


class LastLoginTests(BaseAPITestCase):
    """Regression tests: LoginView must honour SIMPLE_JWT["UPDATE_LAST_LOGIN"]."""

    def test_successful_login_sets_last_login(self):
        user = self.create_user()
        self.assertIsNone(user.last_login)
        before = timezone.now()
        response = self.login()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertIsNotNone(user.last_login)
        self.assertGreaterEqual(user.last_login, before)
        self.assertLessEqual(user.last_login, timezone.now())

    def test_successful_login_advances_existing_last_login(self):
        user = self.create_user()
        old = timezone.now() - timedelta(days=30)
        User.objects.filter(pk=user.pk).update(last_login=old)
        self.assertEqual(self.login().status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertGreater(user.last_login, old)

    def test_wrong_password_does_not_update_last_login(self):
        user = self.create_user()
        response = self.login(password="WrongPassword@1")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        user.refresh_from_db()
        self.assertIsNone(user.last_login)

    def test_failed_login_keeps_previous_last_login(self):
        user = self.create_user()
        old = timezone.now() - timedelta(days=3)
        User.objects.filter(pk=user.pk).update(last_login=old)
        self.login(password="WrongPassword@1")
        user.refresh_from_db()
        self.assertEqual(user.last_login, old)

    def test_inactive_user_login_does_not_update_last_login(self):
        user = self.create_user(is_active=False)
        self.assertEqual(self.login().status_code, status.HTTP_401_UNAUTHORIZED)
        user.refresh_from_db()
        self.assertIsNone(user.last_login)

    def test_unknown_email_does_not_update_any_user(self):
        user = self.create_user()
        self.login(email="nobody@example.com")
        user.refresh_from_db()
        self.assertIsNone(user.last_login)

    def test_csrf_rejected_login_does_not_update_last_login(self):
        user = self.create_user()
        client = APIClient(enforce_csrf_checks=True)
        response = client.post(
            LOGIN_URL, {"email": "user@example.com", "password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        user.refresh_from_db()
        self.assertIsNone(user.last_login)

    def test_setting_disabled_leaves_last_login_alone(self):
        user = self.create_user()
        with override_settings(
            SIMPLE_JWT={**settings.SIMPLE_JWT, "UPDATE_LAST_LOGIN": False}
        ):
            self.assertEqual(self.login().status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertIsNone(user.last_login)

    def test_refresh_does_not_update_last_login(self):
        user = self.create_user()
        self.login()
        user.refresh_from_db()
        first = user.last_login
        response = self.client.post(REFRESH_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertEqual(user.last_login, first)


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

    def test_change_password_revokes_all_existing_refresh_tokens(self):
        self.create_user()
        client_a, access = self.login_with_new_client()
        refresh_a = client_a.cookies[COOKIE].value
        client_b, _ = self.login_with_new_client()
        refresh_b = client_b.cookies[COOKIE].value

        response = client_a.post(
            CHANGE_PASSWORD_URL,
            {
                "old_password": PASSWORD,
                "new_password": "NewFinSathi@2026",
                "new_password_confirm": "NewFinSathi@2026",
            },
            format="json",
            **self.bearer(access),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        for client, refresh in ((client_a, refresh_a), (client_b, refresh_b)):
            client.cookies[COOKIE] = refresh
            self.assertEqual(
                client.post(REFRESH_URL, format="json").status_code,
                status.HTTP_401_UNAUTHORIZED,
            )

    def test_change_password_clears_the_refresh_cookie(self):
        self.create_user()
        client, access = self.login_with_new_client()

        response = client.post(
            CHANGE_PASSWORD_URL,
            {
                "old_password": PASSWORD,
                "new_password": "NewFinSathi@2026",
                "new_password_confirm": "NewFinSathi@2026",
            },
            format="json",
            **self.bearer(access),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        cleared = client.cookies.get(COOKIE)
        self.assertTrue(cleared is None or cleared.value == "")


class ForgotPasswordTests(BaseAPITestCase):
    def test_forgot_password_sends_email_for_existing_user(self):
        self.create_user(first_name="Student")

        response = self.client.post(
            FORGOT_PASSWORD_URL,
            {"email": "USER@Example.COM"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(
            "If an account with that email exists", response.data["detail"]
        )
        self.assertEqual(len(mail.outbox), 1)

        message = mail.outbox[0]
        self.assertEqual(message.to, ["user@example.com"])
        self.assertEqual(message.from_email, settings.DEFAULT_FROM_EMAIL)
        self.assertIn("Reset your FinSathi password", message.subject)
        self.assertIsNotNone(RESET_LINK_PATTERN.search(message.body))

    def test_reset_email_link_is_not_encoded_or_wrapped(self):
        """The raw email (what the console backend prints) has a copyable link."""
        self.create_user()

        self.client.post(FORGOT_PASSWORD_URL, {"email": "user@example.com"}, format="json")

        message = mail.outbox[0]
        reset_url = next(
            line for line in message.body.splitlines() if "reset-password?" in line
        )
        raw = message.message().as_string()

        self.assertIn(reset_url, raw.splitlines())
        self.assertNotIn("=3D", raw)
        self.assertNotIn("quoted-printable", raw)
        self.assertEqual(message.message()["Content-Transfer-Encoding"], "8bit")

    def test_reset_email_supports_non_ascii_names(self):
        self.create_user(first_name="सीता")

        self.client.post(FORGOT_PASSWORD_URL, {"email": "user@example.com"}, format="json")

        msg = mail.outbox[0].message()
        self.assertIn("Hello सीता,", msg.get_content())
        self.assertIsNotNone(RESET_LINK_PATTERN.search(msg.get_content()))
        self.assertEqual(msg.get_content_charset(), "utf-8")

    def test_forgot_password_unknown_email_is_indistinguishable(self):
        response = self.client.post(
            FORGOT_PASSWORD_URL,
            {"email": "missing@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(
            "If an account with that email exists", response.data["detail"]
        )
        self.assertEqual(mail.outbox, [])

    def test_forgot_password_inactive_user_gets_no_email(self):
        self.create_user(is_active=False)

        response = self.client.post(
            FORGOT_PASSWORD_URL,
            {"email": "user@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(mail.outbox, [])

    def test_forgot_password_rejects_invalid_email_format(self):
        response = self.client.post(
            FORGOT_PASSWORD_URL,
            {"email": "not-an-email"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.assertEqual(mail.outbox, [])

    def test_forgot_password_is_rate_limited(self):
        for _ in range(5):
            response = self.client.post(
                FORGOT_PASSWORD_URL,
                {"email": "missing@example.com"},
                format="json",
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.post(
            FORGOT_PASSWORD_URL,
            {"email": "missing@example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)


class ResetPasswordTests(BaseAPITestCase):
    def test_reset_password_success(self):
        user = self.create_user()
        uid, token = self.request_password_reset()
        new_password = "ResetFinSathi@2026"

        response = self.client.post(
            RESET_PASSWORD_URL,
            {
                "uid": uid,
                "token": token,
                "new_password": new_password,
                "new_password_confirm": new_password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.check_password(new_password))

        self.assertEqual(self.login(password=PASSWORD).status_code, 401)
        self.assertEqual(self.login(password=new_password).status_code, 200)

    def test_reset_token_is_single_use(self):
        user = self.create_user()
        uid, token = self.request_password_reset()
        first_password = "ResetFinSathi@2026"
        second_password = "AnotherReset@2026"

        first = self.client.post(
            RESET_PASSWORD_URL,
            {
                "uid": uid,
                "token": token,
                "new_password": first_password,
                "new_password_confirm": first_password,
            },
            format="json",
        )
        self.assertEqual(first.status_code, status.HTTP_200_OK)

        second = self.client.post(
            RESET_PASSWORD_URL,
            {
                "uid": uid,
                "token": token,
                "new_password": second_password,
                "new_password_confirm": second_password,
            },
            format="json",
        )
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)

        user.refresh_from_db()
        self.assertTrue(user.check_password(first_password))
        self.assertFalse(user.check_password(second_password))

    def test_reset_password_rejects_tampered_token(self):
        user = self.create_user()
        uid, token = self.request_password_reset()
        new_password = "ResetFinSathi@2026"

        response = self.client.post(
            RESET_PASSWORD_URL,
            {
                "uid": uid,
                "token": f"{token}tampered",
                "new_password": new_password,
                "new_password_confirm": new_password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("token", response.data)
        user.refresh_from_db()
        self.assertTrue(user.check_password(PASSWORD))

    def test_reset_password_rejects_invalid_uid(self):
        user = self.create_user()
        _, token = self.request_password_reset()
        new_password = "ResetFinSathi@2026"

        response = self.client.post(
            RESET_PASSWORD_URL,
            {
                "uid": "not-a-valid-uid",
                "token": token,
                "new_password": new_password,
                "new_password_confirm": new_password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("token", response.data)
        user.refresh_from_db()
        self.assertTrue(user.check_password(PASSWORD))

    def test_reset_password_rejects_mismatched_passwords(self):
        user = self.create_user()
        uid, token = self.request_password_reset()

        response = self.client.post(
            RESET_PASSWORD_URL,
            {
                "uid": uid,
                "token": token,
                "new_password": "ResetFinSathi@2026",
                "new_password_confirm": "DifferentReset@2026",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("new_password_confirm", response.data)
        user.refresh_from_db()
        self.assertTrue(user.check_password(PASSWORD))

    def test_reset_password_uses_django_password_validators(self):
        user = self.create_user()
        uid, token = self.request_password_reset()

        response = self.client.post(
            RESET_PASSWORD_URL,
            {
                "uid": uid,
                "token": token,
                "new_password": "12345678",
                "new_password_confirm": "12345678",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("new_password", response.data)
        user.refresh_from_db()
        self.assertTrue(user.check_password(PASSWORD))

    def test_reset_password_rejects_inactive_user(self):
        user = self.create_user()
        uid, token = self.request_password_reset()
        new_password = "ResetFinSathi@2026"

        user.is_active = False
        user.save(update_fields=["is_active"])

        response = self.client.post(
            RESET_PASSWORD_URL,
            {
                "uid": uid,
                "token": token,
                "new_password": new_password,
                "new_password_confirm": new_password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("token", response.data)

    @override_settings(PASSWORD_RESET_TIMEOUT=-1)
    def test_reset_token_expires(self):
        user = self.create_user()
        uid, token = self.request_password_reset()
        new_password = "ResetFinSathi@2026"

        response = self.client.post(
            RESET_PASSWORD_URL,
            {
                "uid": uid,
                "token": token,
                "new_password": new_password,
                "new_password_confirm": new_password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("token", response.data)
        user.refresh_from_db()
        self.assertTrue(user.check_password(PASSWORD))

    def test_reset_password_revokes_all_existing_refresh_tokens(self):
        self.create_user()
        client_a, _ = self.login_with_new_client()
        refresh_a = client_a.cookies[COOKIE].value
        client_b, _ = self.login_with_new_client()
        refresh_b = client_b.cookies[COOKIE].value

        uid, token = self.request_password_reset()
        new_password = "ResetFinSathi@2026"
        response = self.client.post(
            RESET_PASSWORD_URL,
            {
                "uid": uid,
                "token": token,
                "new_password": new_password,
                "new_password_confirm": new_password,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        for client, refresh in ((client_a, refresh_a), (client_b, refresh_b)):
            client.cookies[COOKIE] = refresh
            self.assertEqual(
                client.post(REFRESH_URL, format="json").status_code,
                status.HTTP_401_UNAUTHORIZED,
            )

    def test_reset_password_is_rate_limited(self):
        payload = {
            "uid": "invalid-uid",
            "token": "invalid-token",
            "new_password": "ResetFinSathi@2026",
            "new_password_confirm": "ResetFinSathi@2026",
        }

        for _ in range(10):
            response = self.client.post(
                RESET_PASSWORD_URL, payload, format="json"
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(RESET_PASSWORD_URL, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)


class DashboardTests(BaseAPITestCase):
    def test_dashboard_requires_authentication(self):
        response = self.client.get(DASHBOARD_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_dashboard_returns_user_and_placeholder_totals(self):
        self.create_user(first_name="Raj")
        access = self.login().data["access"]

        response = self.client.get(DASHBOARD_URL, **self.bearer(access))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user"]["email"], "user@example.com")
        self.assertNotIn("password", response.data["user"])
        self.assertEqual(response.data["currency"], "NPR")
        self.assertEqual(
            response.data["summary"],
            {
                "total_income": 0,
                "total_expenses": 0,
                "balance": 0,
                "monthly_budget": 0,
                "savings_goal": 0,
            },
        )

    def test_dashboard_rejects_invalid_token(self):
        response = self.client.get(DASHBOARD_URL, **self.bearer("not-a-real-token"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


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

    def test_password_reset_configuration(self):
        self.assertEqual(settings.PASSWORD_RESET_TIMEOUT, 15 * 60)
        rates = settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
        self.assertEqual(rates["forgot_password"], "5/hour")
        self.assertEqual(rates["reset_password"], "10/hour")
