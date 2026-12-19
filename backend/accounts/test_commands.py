"""Tests for the accounts management commands.

Everything runs in Django's throwaway test database; the development
db.sqlite3 is never touched.
"""

import csv
import io
import json
import os
import tempfile
import uuid
from datetime import timedelta
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken

from .demo import demo_email, demo_users
from .models import User
from .tests import BaseAPITestCase

PASSWORD = "FinSathi@2026"
DEV = override_settings(DEBUG=True, FINSATHI_ENABLE_DEV_COMMANDS=True)
GETPASS = "accounts.management.commands.seed_demo_data.getpass"


def run(name, *args, **options):
    out, err = io.StringIO(), io.StringIO()
    call_command(name, *args, stdout=out, stderr=err, **options)
    return out.getvalue(), err.getvalue()


def expired_token(user, blacklisted=False):
    token = OutstandingToken.objects.create(
        user=user,
        jti=uuid.uuid4().hex,
        token="expired-test-token",
        created_at=timezone.now() - timedelta(days=10),
        expires_at=timezone.now() - timedelta(days=3),
    )
    if blacklisted:
        BlacklistedToken.objects.create(token=token)
    return token


# ---------------------------------------------------------------------------
# seed_demo_data
# ---------------------------------------------------------------------------
@DEV
class SeedDemoDataTests(BaseAPITestCase):
    def seed(self, **options):
        with mock.patch(GETPASS, side_effect=[PASSWORD, PASSWORD] * 5), mock.patch.dict(
            os.environ, {"FINSATHI_DEMO_PASSWORD": PASSWORD}
        ):
            return run("seed_demo_data", **options)

    def test_creates_demo_users_with_hashed_passwords(self):
        out, _ = self.seed(count=3)
        self.assertEqual(demo_users().count(), 3)
        user = User.objects.get(email=demo_email(1))
        self.assertTrue(user.check_password(PASSWORD))
        self.assertNotEqual(user.password, PASSWORD)
        self.assertFalse(user.is_staff or user.is_superuser)
        self.assertNotIn(PASSWORD, out)

    def test_seeded_user_can_log_in(self):
        self.seed(count=1)
        response = self.login(email=demo_email(1), password=PASSWORD)
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)

    def test_is_idempotent(self):
        self.seed(count=2)
        before = list(User.objects.values_list("pk", "password"))
        with mock.patch(GETPASS) as getpass:
            out, _ = run("seed_demo_data", count=2)
        getpass.assert_not_called()  # nothing to create, so no password needed
        self.assertEqual(list(User.objects.values_list("pk", "password")), before)
        self.assertIn("0 created", out)

    def test_reset_only_deletes_demo_accounts(self):
        real = self.create_user(email="real@example.com")
        staff_lookalike = User.objects.create_user(
            email="demo-user-99@demo.finsathi.test", password=PASSWORD, is_staff=True
        )
        superuser = User.objects.create_superuser(email="admin@example.com", password=PASSWORD)
        self.seed(count=2)
        demo_ids = set(demo_users().values_list("pk", flat=True))

        self.seed(count=2, reset=True, noinput=True)

        for user in (real, staff_lookalike, superuser):
            self.assertTrue(User.objects.filter(pk=user.pk).exists())
        self.assertEqual(demo_users().count(), 2)
        self.assertFalse(demo_ids & set(demo_users().values_list("pk", flat=True)))

    def test_reset_removes_demo_tokens(self):
        self.seed(count=1)
        RefreshToken.for_user(User.objects.get(email=demo_email(1)))
        self.seed(count=1, reset=True, noinput=True)
        self.assertFalse(OutstandingToken.objects.filter(user__isnull=True).exists())

    def test_refuses_when_staff_owns_a_demo_address(self):
        User.objects.create_user(email=demo_email(1), password=PASSWORD, is_staff=True)
        with self.assertRaisesMessage(CommandError, "Refusing"):
            self.seed(count=1)

    def test_reset_can_be_cancelled(self):
        self.seed(count=1)
        with mock.patch("builtins.input", return_value="no"):
            with self.assertRaisesMessage(CommandError, "Cancelled"):
                self.seed(count=1, reset=True)
        self.assertEqual(demo_users().count(), 1)

    def test_noinput_reads_password_from_environment(self):
        with mock.patch.dict(os.environ, {"FINSATHI_DEMO_PASSWORD": PASSWORD}):
            run("seed_demo_data", count=1, noinput=True)
        self.assertTrue(User.objects.get(email=demo_email(1)).check_password(PASSWORD))

    def test_noinput_without_password_fails(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesMessage(CommandError, "FINSATHI_DEMO_PASSWORD"):
                run("seed_demo_data", count=1, noinput=True)
        self.assertFalse(demo_users().exists())

    def test_weak_password_rejected(self):
        with mock.patch(GETPASS, side_effect=["123", "123"]):
            with self.assertRaisesMessage(CommandError, "Password rejected"):
                run("seed_demo_data", count=1)
        self.assertFalse(demo_users().exists())

    def test_mismatched_passwords_rejected(self):
        with mock.patch(GETPASS, side_effect=[PASSWORD, PASSWORD + "x"]):
            with self.assertRaisesMessage(CommandError, "did not match"):
                run("seed_demo_data", count=1)

    def test_count_bounds(self):
        for count in (0, 51):
            with self.assertRaises(CommandError):
                self.seed(count=count)


class SeedDemoDataGuardTests(TestCase):
    @override_settings(DEBUG=True, FINSATHI_ENABLE_DEV_COMMANDS=False)
    def test_debug_alone_is_refused(self):
        with self.assertRaisesMessage(CommandError, "development-only"):
            run("seed_demo_data")
        self.assertFalse(User.objects.exists())

    @override_settings(DEBUG=False, FINSATHI_ENABLE_DEV_COMMANDS=True)
    def test_production_is_refused(self):
        with self.assertRaisesMessage(CommandError, "DEBUG is off"):
            run("seed_demo_data")


# ---------------------------------------------------------------------------
# user_report
# ---------------------------------------------------------------------------
class UserReportTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(email="alice@example.com", password=PASSWORD)
        self.bob = User.objects.create_user(
            email="bob@example.com", password=PASSWORD, is_active=False
        )
        self.admin = User.objects.create_superuser(email="admin@example.com", password=PASSWORD)
        self.alice.last_login = timezone.now()
        self.alice.save(update_fields=["last_login"])
        # alice: 2 live tokens, 1 revoked, 1 expired
        RefreshToken.for_user(self.alice)
        RefreshToken.for_user(self.alice)
        RefreshToken.for_user(self.alice).blacklist()
        expired_token(self.alice)

    def report_json(self, **options):
        out, _ = run("user_report", format="json", **options)
        return json.loads(out)

    def test_summary_counts(self):
        summary = self.report_json()["summary"]
        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["active"], 2)
        self.assertEqual(summary["inactive"], 1)
        self.assertEqual(summary["superusers"], 1)
        self.assertEqual(summary["logged_in_recently"], 1)
        self.assertEqual(summary["never_logged_in"], 2)

    def test_token_count_excludes_expired_and_blacklisted(self):
        users = {u["id"]: u for u in self.report_json()["users"]}
        self.assertEqual(users[self.alice.pk]["unexpired_unrevoked_refresh_tokens"], 2)
        self.assertEqual(users[self.bob.pk]["unexpired_unrevoked_refresh_tokens"], 0)

    def test_report_does_not_call_tokens_sessions(self):
        out, _ = run("user_report")
        self.assertIn("not a count of active sessions", out)

    def test_emails_masked_by_default(self):
        out, _ = run("user_report")
        self.assertIn("a***@example.com", out)
        self.assertNotIn("alice@example.com", out)

    def test_show_emails_reveals_and_warns(self):
        out, err = run("user_report", show_emails=True)
        self.assertIn("alice@example.com", out)
        self.assertIn("personal data", err)

    def test_never_exposes_secrets(self):
        token = str(RefreshToken.for_user(self.alice))
        for fmt in ("table", "json", "csv"):
            out, _ = run("user_report", format=fmt, show_emails=True)
            self.assertNotIn(self.alice.password, out)
            self.assertNotIn(token, out)
            self.assertNotIn("pbkdf2", out)

    def test_csv_neutralises_formulas(self):
        User.objects.create_user(email="=HYPERLINK(evil)@example.com", password=PASSWORD)
        out, _ = run("user_report", format="csv", show_emails=True)
        emails = [row["email"] for row in csv.DictReader(io.StringIO(out))]
        self.assertIn("'=hyperlink(evil)@example.com", emails)
        self.assertFalse(any(e.startswith(("=", "+", "-", "@")) for e in emails))

    def test_output_file_is_private_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.csv"
            run("user_report", format="csv", output=str(path))
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            first = path.read_bytes()
            with self.assertRaisesMessage(CommandError, "refusing to overwrite"):
                run("user_report", format="csv", output=str(path))
            self.assertEqual(path.read_bytes(), first)

    def test_is_read_only(self):
        before = (
            list(User.objects.values_list("pk", "password", "last_login")),
            OutstandingToken.objects.count(),
            BlacklistedToken.objects.count(),
        )
        run("user_report")
        after = (
            list(User.objects.values_list("pk", "password", "last_login")),
            OutstandingToken.objects.count(),
            BlacklistedToken.objects.count(),
        )
        self.assertEqual(before, after)

    def test_limit_zero_is_summary_only(self):
        self.assertEqual(self.report_json(limit=0)["users"], [])

    def test_invalid_days_rejected(self):
        with self.assertRaises(CommandError):
            run("user_report", days=0)


# ---------------------------------------------------------------------------
# cleanup_tokens
# ---------------------------------------------------------------------------
class CleanupTokensTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="user@example.com", password=PASSWORD)
        self.live = RefreshToken.for_user(self.user)
        self.revoked_live = RefreshToken.for_user(self.user)
        self.revoked_live.blacklist()
        self.expired = expired_token(self.user)
        self.expired_revoked = expired_token(self.user, blacklisted=True)

    def test_dry_run_deletes_nothing(self):
        out, _ = run("cleanup_tokens", dry_run=True)
        self.assertIn("Expired:                     2", out)
        self.assertIn("Dry run", out)
        self.assertEqual(OutstandingToken.objects.count(), 4)
        self.assertEqual(BlacklistedToken.objects.count(), 2)

    def test_deletes_only_expired_tokens(self):
        out, _ = run("cleanup_tokens", noinput=True)
        self.assertIn("Deleted 2 expired token record(s) and 1 matching blacklist", out)
        remaining = set(OutstandingToken.objects.values_list("jti", flat=True))
        self.assertEqual(remaining, {self.live["jti"], self.revoked_live["jti"]})

    def test_revoked_unexpired_token_stays_revoked(self):
        run("cleanup_tokens", noinput=True)
        self.assertTrue(
            BlacklistedToken.objects.filter(token__jti=self.revoked_live["jti"]).exists()
        )

    def test_confirmation_can_cancel(self):
        with mock.patch("builtins.input", return_value="n"):
            with self.assertRaisesMessage(CommandError, "Cancelled"):
                run("cleanup_tokens")
        self.assertEqual(OutstandingToken.objects.count(), 4)

    def test_users_are_untouched(self):
        run("cleanup_tokens", noinput=True)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_nothing_to_clean(self):
        OutstandingToken.objects.filter(expires_at__lte=timezone.now()).delete()
        out, _ = run("cleanup_tokens")
        self.assertIn("Nothing to clean up", out)
