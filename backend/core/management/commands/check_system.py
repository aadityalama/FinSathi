from django.apps import apps
from django.conf import settings
from django.core import checks
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connections
from django.db.migrations.executor import MigrationExecutor

OK, WARN, FAIL = "OK", "WARN", "FAIL"


class Command(BaseCommand):
    help = (
        "Run a FinSathi health report: Django system checks, database "
        "connection and integrity, pending migrations, and security-relevant "
        "settings. Read-only. Exits with status 1 when a check fails."
    )

    # This command runs Django's checks itself and reports them as results,
    # so skip the automatic pre-run check that would abort on the first error.
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument(
            "--deploy",
            action="store_true",
            help="Also run Django's deployment checks and production rules.",
        )
        parser.add_argument(
            "--fail-level",
            choices=["warning", "error"],
            default="error",
            help="Exit with status 1 on warnings too (default: errors only).",
        )
        parser.add_argument(
            "--database",
            default="default",
            help="Database alias to inspect (default: 'default').",
        )

    def handle(self, *args, **options):
        self.results = []
        deploy = options["deploy"]
        alias = options["database"]
        if alias not in connections:
            raise CommandError(f"Unknown database alias '{alias}'.")

        self.check_django(deploy)
        if self.check_database(alias):
            self.check_migrations(alias)
            self.check_sqlite_integrity(alias)
        self.check_settings(deploy)

        self.print_report()
        failures = [r for r in self.results if r[0] == FAIL]
        warnings = [r for r in self.results if r[0] == WARN]
        if failures or (options["fail_level"] == "warning" and warnings):
            raise CommandError(
                f"System check failed: {len(failures)} failure(s), "
                f"{len(warnings)} warning(s)."
            )

    # -- helpers ------------------------------------------------------------
    def add(self, status, name, detail=""):
        self.results.append((status, name, detail))

    def print_report(self):
        styles = {
            OK: self.style.SUCCESS,
            WARN: self.style.WARNING,
            FAIL: self.style.ERROR,
        }
        self.stdout.write(self.style.MIGRATE_HEADING("FinSathi system check"))
        for status, name, detail in self.results:
            line = f"  [{status:4}] {name}"
            if detail:
                line += f" - {detail}"
            self.stdout.write(styles[status](line))
        counts = {s: sum(1 for r in self.results if r[0] == s) for s in (OK, WARN, FAIL)}
        self.stdout.write(
            f"Summary: {counts[OK]} ok, {counts[WARN]} warning(s), {counts[FAIL]} failure(s)."
        )

    # -- checks -------------------------------------------------------------
    def check_django(self, deploy):
        messages = [
            m
            for m in checks.run_checks(include_deployment_checks=deploy)
            if not m.is_silenced()
        ]
        errors = [m for m in messages if m.level >= checks.ERROR]
        warnings = [m for m in messages if checks.WARNING <= m.level < checks.ERROR]
        label = "Django system checks" + (" (--deploy)" if deploy else "")
        if errors:
            self.add(FAIL, label, f"{len(errors)} error(s), e.g. {errors[0].id}")
        elif warnings:
            ids = ", ".join(sorted({m.id for m in warnings}))
            self.add(WARN, label, f"{len(warnings)} warning(s): {ids}")
        else:
            self.add(OK, label, "no issues")

    def check_database(self, alias):
        try:
            with connections[alias].cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except DatabaseError as exc:
            self.add(FAIL, "Database connection", exc.__class__.__name__)
            return False
        vendor = connections[alias].vendor
        self.add(OK, "Database connection", vendor)
        return True

    def check_migrations(self, alias):
        executor = MigrationExecutor(connections[alias])
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if plan:
            names = ", ".join(f"{m.app_label}.{m.name}" for m, _ in plan[:5])
            self.add(FAIL, "Migrations", f"{len(plan)} unapplied: {names}")
        else:
            self.add(OK, "Migrations", "all applied")

    def check_sqlite_integrity(self, alias):
        connection = connections[alias]
        if connection.vendor != "sqlite":
            return
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA quick_check")
            result = "; ".join(row[0] for row in cursor.fetchall())
        if result == "ok":
            self.add(OK, "SQLite quick_check", "ok")
        else:
            self.add(FAIL, "SQLite quick_check", result[:200])

    def check_settings(self, deploy):
        # Secret key: only its presence and strength are reported, never its value.
        key = settings.SECRET_KEY or ""
        if len(key) < 50 or key.startswith("django-insecure") or "replace-me" in key:
            self.add(WARN if not deploy else FAIL, "SECRET_KEY", "weak or placeholder value")
        else:
            self.add(OK, "SECRET_KEY", "set (value hidden)")

        if settings.DEBUG:
            self.add(FAIL if deploy else OK, "DEBUG", "on (development)")
        else:
            self.add(OK, "DEBUG", "off")

        if not settings.ALLOWED_HOSTS or "*" in settings.ALLOWED_HOSTS:
            self.add(WARN, "ALLOWED_HOSTS", "empty or wildcard")
        else:
            self.add(OK, "ALLOWED_HOSTS", ", ".join(settings.ALLOWED_HOSTS))

        if settings.AUTH_USER_MODEL == "accounts.User":
            self.add(OK, "AUTH_USER_MODEL", "accounts.User")
        else:
            self.add(FAIL, "AUTH_USER_MODEL", settings.AUTH_USER_MODEL)

        jwt = getattr(settings, "SIMPLE_JWT", {})
        if not apps.is_installed("rest_framework_simplejwt.token_blacklist"):
            self.add(FAIL, "JWT blacklist app", "not installed (logout cannot revoke)")
        else:
            self.add(OK, "JWT blacklist app", "installed")
        if jwt.get("ROTATE_REFRESH_TOKENS") and jwt.get("BLACKLIST_AFTER_ROTATION"):
            self.add(OK, "JWT refresh rotation", "rotation + blacklist on")
        else:
            self.add(FAIL, "JWT refresh rotation", "rotation or blacklist disabled")
        access = jwt.get("ACCESS_TOKEN_LIFETIME")
        if access is not None and access.total_seconds() > 3600:
            self.add(WARN, "JWT access lifetime", f"{access} (longer than 1 hour)")
        elif access is not None:
            self.add(OK, "JWT access lifetime", str(access))

        frontend = getattr(settings, "FRONTEND_URL", "")
        if frontend and frontend in getattr(settings, "CORS_ALLOWED_ORIGINS", []):
            self.add(OK, "CORS / FRONTEND_URL", frontend)
        else:
            self.add(WARN, "CORS / FRONTEND_URL", "frontend origin not in CORS_ALLOWED_ORIGINS")

        mailers = getattr(settings, "MAILERS", None) or {}
        backend = mailers.get("default", {}).get("BACKEND") or getattr(
            settings, "EMAIL_BACKEND", ""
        )
        # "django.core.mail.backends.console.EmailBackend" -> "console"
        short = backend.rsplit(".", 2)[-2] if backend.count(".") >= 2 else backend
        if short in {"console", "locmem", "filebased", "dummy"}:
            self.add(WARN if deploy else OK, "Email backend", f"{short} (no real delivery)")
        else:
            self.add(OK, "Email backend", short or "unset")

        if getattr(settings, "FINSATHI_ENABLE_DEV_COMMANDS", False):
            self.add(FAIL if deploy else WARN, "Development commands", "enabled")
        else:
            self.add(OK, "Development commands", "disabled")
