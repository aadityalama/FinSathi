import sqlite3
import tempfile
from datetime import datetime
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connections
from django.test import SimpleTestCase, TestCase, override_settings

from core import files
from core.backup import BackupError, backup_sqlite, integrity_check, prune_backups
from core.safety import ensure_development_environment


def make_sqlite_db(path, rows=3):
    """Create a small file-backed SQLite database for backup tests."""
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE people (id INTEGER PRIMARY KEY, name TEXT)")
    conn.executemany("INSERT INTO people (name) VALUES (?)", [(f"p{i}",) for i in range(rows)])
    conn.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT)")
    conn.execute("INSERT INTO notes (body) VALUES ('hello')")
    conn.commit()
    conn.close()


class BackupServiceTests(SimpleTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "source.sqlite3"
        make_sqlite_db(self.source)
        self.out = self.root / "backups"

    def test_backup_is_valid_and_matches_source(self):
        result = backup_sqlite(self.source, self.out)
        self.assertTrue(result.path.is_file())
        self.assertEqual(result.integrity, "ok")
        self.assertEqual(integrity_check(result.path), "ok")
        self.assertEqual(result.table_counts, {"notes": 1, "people": 3})
        self.assertEqual(result.path.stat().st_mode & 0o777, 0o600)

    def test_never_overwrites_an_existing_backup(self):
        now = datetime(2026, 1, 2, 3, 4, 5)
        first = backup_sqlite(self.source, self.out, now=now)
        original = first.path.read_bytes()
        second = backup_sqlite(self.source, self.out, now=now)
        self.assertNotEqual(first.path, second.path)
        self.assertEqual(first.path.read_bytes(), original)
        self.assertTrue(second.path.name.endswith("-1.sqlite3"))

    def test_source_is_not_modified(self):
        before = self.source.read_bytes()
        backup_sqlite(self.source, self.out)
        self.assertEqual(self.source.read_bytes(), before)

    def test_missing_source_raises(self):
        with self.assertRaises(BackupError):
            backup_sqlite(self.root / "missing.sqlite3", self.out)
        self.assertFalse(any(self.out.glob("*.sqlite3")) if self.out.exists() else False)

    def test_corrupt_source_leaves_no_partial_backup(self):
        bad = self.root / "bad.sqlite3"
        bad.write_bytes(b"this is not a database" * 100)
        with self.assertRaises(BackupError):
            backup_sqlite(bad, self.out)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_keep_prunes_only_own_backups(self):
        self.out.mkdir()
        unrelated = self.out / "my-notes.sqlite3"
        unrelated.write_text("keep me")
        for day in (1, 2, 3):
            backup_sqlite(self.source, self.out, now=datetime(2026, 1, day, 9, 0, 0))
        newest = backup_sqlite(self.source, self.out, now=datetime(2026, 1, 4, 9, 0, 0), keep=2)
        remaining = sorted(p.name for p in self.out.iterdir())
        self.assertEqual(
            remaining,
            ["finsathi-20260103-090000.sqlite3", "finsathi-20260104-090000.sqlite3", "my-notes.sqlite3"],
        )
        self.assertEqual(len(newest.pruned), 2)
        self.assertTrue(unrelated.exists())

    def test_prune_rejects_keep_below_one(self):
        with self.assertRaises(BackupError):
            prune_backups(self.out, 0, protect=None)


class BackupCommandTests(SimpleTestCase):
    databases = {"default"}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "app.sqlite3"
        make_sqlite_db(self.source, rows=5)

    def run_backup(self, **settings_overrides):
        out = StringIO()
        db = connections["default"].settings_dict
        patch = {"NAME": str(self.source), **settings_overrides}
        with mock.patch.dict(db, patch):
            call_command("backup_database", output_dir=str(self.root / "b"), stdout=out)
        return out.getvalue()

    def test_command_creates_verified_backup(self):
        output = self.run_backup()
        self.assertIn("Backup created", output)
        self.assertIn("Integrity:  ok", output)
        backups = list((self.root / "b").glob("finsathi-*.sqlite3"))
        self.assertEqual(len(backups), 1)
        conn = sqlite3.connect(backups[0])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM people").fetchone()[0], 5)
        conn.close()

    def test_command_refuses_non_sqlite(self):
        with self.assertRaisesMessage(CommandError, "pg_dump"):
            self.run_backup(ENGINE="django.db.backends.postgresql")

    def test_command_refuses_in_memory_database(self):
        with self.assertRaisesMessage(CommandError, "in-memory"):
            self.run_backup(NAME="file:memorydb_default?mode=memory&cache=shared")

    def test_command_rejects_invalid_keep(self):
        with mock.patch.dict(connections["default"].settings_dict, {"NAME": str(self.source)}):
            with self.assertRaises(CommandError):
                call_command("backup_database", keep=0, output_dir=str(self.root), stdout=StringIO())


class OwnershipDetectionTests(SimpleTestCase):
    MOUNT_OUTPUT = (
        "/dev/disk1s1 on / (apfs, local, journaled)\n"
        "/dev/disk3s1 on /Volumes/EXT (apfs, local, nodev, nosuid, journaled, noowners)\n"
    )

    def detect(self, path):
        completed = mock.Mock(stdout=self.MOUNT_OUTPUT)
        with mock.patch.object(files.sys, "platform", "darwin"), mock.patch.object(
            files.subprocess, "run", return_value=completed
        ):
            return files.ownership_is_ignored(path)

    def test_detects_noowners_volume(self):
        self.assertTrue(self.detect("/Volumes/EXT/project/backups/x.sqlite3"))

    def test_internal_volume_enforces_ownership(self):
        self.assertFalse(self.detect("/Users/someone/x.sqlite3"))

    def test_notice_warns_when_not_enforced(self):
        with mock.patch.object(files, "ownership_is_ignored", return_value=True):
            self.assertIn("NOT enforced", files.permission_notice("/x"))

    def test_unknown_platform_returns_none(self):
        with mock.patch.object(files.sys, "platform", "linux"):
            self.assertIsNone(files.ownership_is_ignored("/tmp"))


class DevelopmentGuardTests(SimpleTestCase):
    @override_settings(DEBUG=True, FINSATHI_ENABLE_DEV_COMMANDS=True)
    def test_allows_local_debug_opt_in(self):
        ensure_development_environment("x")  # does not raise

    @override_settings(DEBUG=True, FINSATHI_ENABLE_DEV_COMMANDS=False)
    def test_debug_alone_is_not_enough(self):
        with self.assertRaisesMessage(CommandError, "DJANGO_ENABLE_DEV_COMMANDS"):
            ensure_development_environment("x")

    @override_settings(DEBUG=False, FINSATHI_ENABLE_DEV_COMMANDS=True)
    def test_requires_debug(self):
        with self.assertRaisesMessage(CommandError, "DEBUG is off"):
            ensure_development_environment("x")

    @override_settings(DEBUG=True, FINSATHI_ENABLE_DEV_COMMANDS=True)
    def test_refuses_remote_database(self):
        remote = {"ENGINE": "django.db.backends.postgresql", "HOST": "db.example.com"}
        with mock.patch.dict(connections["default"].settings_dict, remote):
            with self.assertRaisesMessage(CommandError, "not local"):
                ensure_development_environment("x")


class CheckSystemTests(TestCase):
    def run_check(self, **options):
        out = StringIO()
        call_command("check_system", stdout=out, **options)
        return out.getvalue()

    def test_healthy_project_passes(self):
        output = self.run_check()
        self.assertIn("Database connection", output)
        self.assertIn("Migrations - all applied", output)
        self.assertIn("SQLite quick_check - ok", output)
        self.assertIn("0 failure(s)", output)

    def test_secret_key_value_is_never_printed(self):
        output = self.run_check()
        self.assertNotIn(settings.SECRET_KEY, output)
        self.assertIn("value hidden", output)

    @override_settings(SIMPLE_JWT={**settings.SIMPLE_JWT, "BLACKLIST_AFTER_ROTATION": False})
    def test_disabled_blacklist_fails(self):
        with self.assertRaisesMessage(CommandError, "System check failed"):
            self.run_check()

    def test_pending_migrations_fail(self):
        fake_migration = mock.Mock(app_label="labs", name="0002_fake")
        fake_migration.name = "0002_fake"
        with mock.patch(
            "core.management.commands.check_system.MigrationExecutor.migration_plan",
            return_value=[(fake_migration, False)],
        ):
            with self.assertRaises(CommandError):
                self.run_check()

    @override_settings(SECRET_KEY="short")
    def test_fail_level_warning_turns_warnings_into_failure(self):
        self.run_check()  # weak key is only a warning by default
        with self.assertRaises(CommandError):
            self.run_check(fail_level="warning")

    @override_settings(DEBUG=True)
    def test_deploy_flags_debug(self):
        out = StringIO()
        with self.assertRaises(CommandError):
            call_command("check_system", deploy=True, stdout=out)
        self.assertIn("[FAIL] DEBUG", out.getvalue())
