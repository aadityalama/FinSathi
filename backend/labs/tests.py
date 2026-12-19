import time
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import OperationalError, connection
from django.test import TransactionTestCase, override_settings, skipIfDBFeature, skipUnlessDBFeature

from accounts.models import User
from labs import services
from labs.models import RaceDemoWallet
from labs.services import RowLockingUnsupported, run_race

DEV = override_settings(DEBUG=True, FINSATHI_ENABLE_DEV_COMMANDS=True)


class RaceServiceTests(TransactionTestCase):
    """Real threads need committed data, hence TransactionTestCase."""

    def test_unsafe_mode_loses_updates_deterministically(self):
        result = run_race("unsafe", workers=4, rounds=3, amount=10)
        self.assertTrue(result.completed, result.errors)
        self.assertEqual(result.expected, 120)
        # The barrier makes every worker read the same value each round, so
        # exactly one deposit per round survives.
        self.assertEqual(result.final, 30)
        self.assertEqual(result.lost_deposits, 9)

    def test_atomic_mode_is_always_correct(self):
        result = run_race("atomic", workers=6, rounds=4, amount=25)
        self.assertTrue(result.completed, result.errors)
        self.assertEqual(result.final, result.expected)
        self.assertEqual(result.lost_deposits, 0)

    @skipIfDBFeature("has_select_for_update")
    def test_lock_mode_is_skipped_without_row_locks(self):
        with self.assertRaises(RowLockingUnsupported):
            run_race("lock")
        self.assertFalse(RaceDemoWallet.objects.exists())

    @skipUnlessDBFeature("has_select_for_update")
    def test_lock_mode_is_correct_with_row_locks(self):  # runs on PostgreSQL
        result = run_race("lock", workers=5, rounds=3, amount=7)
        self.assertTrue(result.completed, result.errors)
        self.assertEqual(result.final, result.expected)

    def test_wallet_is_deleted_after_run(self):
        run_race("atomic", workers=2)
        self.assertFalse(RaceDemoWallet.objects.exists())

    def test_keep_leaves_wallet_for_inspection(self):
        result = run_race("atomic", workers=2, keep=True)
        self.assertTrue(RaceDemoWallet.objects.filter(run_id=result.run_id).exists())

    def test_never_touches_users(self):
        User.objects.create_user(email="real@example.com", password="FinSathi@2026")
        before = list(User.objects.values_list("pk", "email", "password"))
        run_race("unsafe", workers=3, rounds=2)
        self.assertEqual(list(User.objects.values_list("pk", "email", "password")), before)

    def test_worker_failure_aborts_barrier_without_hanging(self):
        def always_fail(func, retries):
            raise OperationalError("simulated failure")

        with mock.patch.object(services, "_with_lock_retry", side_effect=always_fail):
            started = time.monotonic()
            result = run_race("unsafe", workers=4, rounds=5, barrier_timeout=5, join_timeout=10)
        self.assertLess(time.monotonic() - started, 5)
        self.assertFalse(result.completed)
        self.assertTrue(any("simulated failure" in e for e in result.errors))
        self.assertFalse(RaceDemoWallet.objects.exists())

    def test_barrier_timeout_is_reported(self):
        real = services._with_lock_retry
        calls = {"n": 0}

        def slow_first_call(func, retries):
            calls["n"] += 1
            if calls["n"] == 1:
                time.sleep(1.0)  # one worker stalls past the barrier timeout
            return real(func, retries)

        with mock.patch.object(services, "_with_lock_retry", side_effect=slow_first_call):
            result = run_race("atomic", workers=3, rounds=3, barrier_timeout=0.3, join_timeout=10)
        self.assertFalse(result.completed)
        self.assertTrue(any("BrokenBarrierError" in e for e in result.errors))

    def test_lock_errors_are_retried(self):
        attempts = {"n": 0}

        def flaky():
            attempts["n"] += 1
            if attempts["n"] < 3:
                raise OperationalError("database is locked")
            return "done"

        counter = services._Counter()
        with mock.patch.object(services, "LOCK_RETRY_DELAY", 0):
            self.assertEqual(services._with_lock_retry(flaky, counter), "done")
        self.assertEqual(counter.value, 2)

    def test_other_operational_errors_are_not_retried(self):
        def broken():
            raise OperationalError("no such table")

        with self.assertRaises(OperationalError):
            services._with_lock_retry(broken, services._Counter())

    def test_invalid_arguments_rejected(self):
        for kwargs in ({"workers": 1}, {"workers": 21}, {"rounds": 0}, {"amount": 0}):
            with self.assertRaises(ValueError):
                run_race("atomic", **kwargs)
        with self.assertRaises(ValueError):
            run_race("bogus")


class RaceDemoCommandTests(TransactionTestCase):
    def run_cmd(self, **options):
        out, err = StringIO(), StringIO()
        call_command("race_demo", stdout=out, stderr=err, **options)
        return out.getvalue()

    def test_refused_without_dev_opt_in(self):
        with override_settings(DEBUG=True, FINSATHI_ENABLE_DEV_COMMANDS=False):
            with self.assertRaisesMessage(CommandError, "development-only"):
                self.run_cmd()
        self.assertFalse(RaceDemoWallet.objects.exists())

    @DEV
    def test_unsafe_command_reports_lost_deposits(self):
        output = self.run_cmd(mode="unsafe", workers=3, rounds=2)
        self.assertIn("Race condition reproduced: 4 deposit(s) lost", output)
        self.assertIn("Demo wallet deleted", output)

    @DEV
    def test_atomic_command_reports_success(self):
        output = self.run_cmd(mode="atomic", workers=3, rounds=2)
        self.assertIn("No deposits lost", output)

    @DEV
    def test_lock_command_skips_on_sqlite(self):
        if connection.features.has_select_for_update:
            self.skipTest("database supports row locks")
        output = self.run_cmd(mode="lock")
        self.assertIn("SKIPPED", output)
        self.assertIn("SQLite note", output)

    @DEV
    def test_out_of_range_options_rejected(self):
        with self.assertRaises(CommandError):
            self.run_cmd(workers=50)
        with self.assertRaises(CommandError):
            self.run_cmd(barrier_timeout=0)

    @DEV
    def test_worker_errors_exit_non_zero(self):
        with mock.patch.object(
            services, "_with_lock_retry", side_effect=OperationalError("simulated")
        ):
            with self.assertRaisesMessage(CommandError, "worker(s) failed"):
                self.run_cmd(mode="atomic", workers=2)
