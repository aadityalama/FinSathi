from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections

from core.backup import BackupError, backup_sqlite
from core.files import permission_notice


class Command(BaseCommand):
    help = (
        "Create a consistent, integrity-checked backup of the SQLite database "
        "using SQLite's online backup API. Safe while runserver is running."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--output-dir",
            default=None,
            help="Folder for backups (default: backend/backups/, ignored by Git).",
        )
        parser.add_argument(
            "--keep",
            type=int,
            default=None,
            help=(
                "After a successful backup, keep only the newest N FinSathi "
                "backups in the folder. Off by default: nothing is pruned."
            ),
        )
        parser.add_argument(
            "--database",
            default="default",
            help="Database alias to back up (default: 'default').",
        )

    def handle(self, *args, **options):
        alias = options["database"]
        if alias not in connections:
            raise CommandError(f"Unknown database alias '{alias}'.")
        db = connections[alias].settings_dict

        if not db["ENGINE"].endswith("sqlite3"):
            raise CommandError(
                "backup_database only supports SQLite. For PostgreSQL use "
                "pg_dump, e.g. pg_dump --format=custom --file=finsathi.dump <db>."
            )
        name = str(db["NAME"])
        if name == ":memory:" or "mode=memory" in name:
            raise CommandError("An in-memory SQLite database cannot be backed up.")

        keep = options["keep"]
        if keep is not None and keep < 1:
            raise CommandError("--keep must be at least 1.")

        output_dir = Path(options["output_dir"] or settings.BASE_DIR / "backups")
        try:
            result = backup_sqlite(name, output_dir, keep=keep)
        except BackupError as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(self.style.SUCCESS(f"Backup created: {result.path}"))
        self.stdout.write(f"  Size:       {result.size_bytes:,} bytes")
        self.stdout.write(f"  Integrity:  {result.integrity}")
        self.stdout.write(f"  Tables:     {len(result.table_counts)}")
        if options["verbosity"] >= 2:
            for table, count in result.table_counts.items():
                self.stdout.write(f"    {table}: {count}")
        for path in result.pruned:
            self.stdout.write(self.style.WARNING(f"  Pruned old backup: {path.name}"))

        notice = permission_notice(result.path)
        style = self.style.WARNING if notice.startswith("WARNING") else self.style.NOTICE
        self.stdout.write(style(f"  {notice}"))
        self.stdout.write(
            "  The backup contains password hashes and token records: treat it "
            "as sensitive and never commit or share it."
        )
