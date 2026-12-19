import csv
import io
import json
from datetime import timedelta
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, Q
from django.utils import timezone

from accounts.models import User
from core.files import create_private_file, permission_notice

# Cells starting with these characters are treated as formulas by Excel,
# Numbers and Google Sheets (CSV / formula injection).
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

TOKEN_COLUMN = "unexpired_unrevoked_refresh_tokens"
TOKEN_NOTE = (
    "unexpired_unrevoked_refresh_tokens counts refresh tokens that have not "
    "expired and are not blacklisted. It is an upper bound, not a count of "
    "active sessions: a browser may have discarded its cookie without logging out."
)


def mask_email(email):
    """raj@example.com -> r***@example.com"""
    local, _, domain = (email or "").partition("@")
    if not domain:
        return "***"
    return f"{local[:1]}***@{domain}"


def csv_safe(value):
    """Neutralise spreadsheet formulas by prefixing a single quote."""
    text = "" if value is None else str(value)
    if text.startswith(FORMULA_PREFIXES):
        return "'" + text
    return text


class Command(BaseCommand):
    help = (
        "Read-only report of user accounts: totals, activity and refresh-token "
        "counts. Emails are masked unless --show-emails is given. Never shows "
        "passwords, password hashes or token values."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=30,
            help="Window for 'joined' and 'logged in' counts (default 30).",
        )
        parser.add_argument(
            "--format",
            choices=["table", "json", "csv"],
            default="table",
            help="Output format (default: table).",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=50,
            help="Maximum users to list, newest first (default 50, 0 = summary only).",
        )
        parser.add_argument(
            "--show-emails",
            action="store_true",
            help="Show full email addresses instead of masked ones.",
        )
        parser.add_argument(
            "--output",
            help="Write the report to this new file (owner-only, never overwritten).",
        )

    def handle(self, *args, **options):
        days = options["days"]
        if not 1 <= days <= 3650:
            raise CommandError("--days must be between 1 and 3650.")
        if options["limit"] < 0:
            raise CommandError("--limit cannot be negative.")

        report = self.build_report(days, options["limit"], options["show_emails"])
        renderer = {
            "table": self.render_table,
            "json": self.render_json,
            "csv": self.render_csv,
        }[options["format"]]
        text = renderer(report)

        output = options["output"]
        if output:
            path = Path(output)
            try:
                with create_private_file(path) as handle:
                    handle.write(text.encode("utf-8"))
            except FileExistsError as exc:
                raise CommandError(f"{path} already exists; refusing to overwrite.") from exc
            except OSError as exc:
                raise CommandError(f"Could not write {path}: {exc.strerror}") from exc
            self.stdout.write(self.style.SUCCESS(f"Report written to {path}"))
            notice = permission_notice(path)
            style = self.style.WARNING if notice.startswith("WARNING") else self.style.NOTICE
            self.stdout.write(style(notice))
        else:
            self.stdout.write(text, ending="" if text.endswith("\n") else "\n")
        if options["show_emails"]:
            self.stderr.write(
                self.style.WARNING("Full email addresses shown: handle this report as personal data.")
            )

    def build_report(self, days, limit, show_emails):
        now = timezone.now()
        since = now - timedelta(days=days)
        totals = User.objects.aggregate(
            total=Count("pk"),
            active=Count("pk", filter=Q(is_active=True)),
            inactive=Count("pk", filter=Q(is_active=False)),
            staff=Count("pk", filter=Q(is_staff=True)),
            superusers=Count("pk", filter=Q(is_superuser=True)),
            joined_recently=Count("pk", filter=Q(date_joined__gte=since)),
            logged_in_recently=Count("pk", filter=Q(last_login__gte=since)),
            never_logged_in=Count("pk", filter=Q(last_login__isnull=True)),
        )

        live_tokens = Q(
            outstandingtoken__expires_at__gt=now,
            outstandingtoken__blacklistedtoken__isnull=True,
        )
        users = (
            User.objects.annotate(
                live_tokens=Count("outstandingtoken", filter=live_tokens, distinct=True)
            )
            .order_by("-date_joined", "-pk")
            .values(
                "pk", "email", "is_active", "is_staff", "is_superuser",
                "date_joined", "last_login", "live_tokens",
            )[:limit]
        ) if limit else []

        rows = [
            {
                "id": u["pk"],
                "email": u["email"] if show_emails else mask_email(u["email"]),
                "active": u["is_active"],
                "role": "superuser" if u["is_superuser"] else "staff" if u["is_staff"] else "user",
                "date_joined": timezone.localtime(u["date_joined"]).strftime("%Y-%m-%d %H:%M"),
                "last_login": (
                    timezone.localtime(u["last_login"]).strftime("%Y-%m-%d %H:%M")
                    if u["last_login"] else "never"
                ),
                TOKEN_COLUMN: u["live_tokens"],
            }
            for u in users
        ]
        return {
            "generated_at": timezone.localtime(now).isoformat(timespec="seconds"),
            "window_days": days,
            "summary": totals,
            "users": rows,
            "note": TOKEN_NOTE,
        }

    # -- renderers ----------------------------------------------------------
    def render_table(self, report):
        s = report["summary"]
        d = report["window_days"]
        lines = [
            f"FinSathi user report  ({report['generated_at']})",
            f"  Total users:            {s['total']}",
            f"  Active / inactive:      {s['active']} / {s['inactive']}",
            f"  Staff / superusers:     {s['staff']} / {s['superusers']}",
            f"  Joined last {d} days:    {s['joined_recently']}",
            f"  Logged in last {d} days: {s['logged_in_recently']}",
            f"  Never logged in:        {s['never_logged_in']}",
        ]
        if report["users"]:
            header = f"  {'ID':>4}  {'Email':32}  {'Active':6}  {'Role':9}  {'Joined':16}  {'Last login':16}  Tokens*"
            lines += ["", header, "  " + "-" * (len(header) - 2)]
            for r in report["users"]:
                lines.append(
                    f"  {r['id']:>4}  {r['email'][:32]:32}  {'yes' if r['active'] else 'no':6}  "
                    f"{r['role']:9}  {r['date_joined']:16}  {r['last_login']:16}  {r[TOKEN_COLUMN]}"
                )
            lines += ["", "  * " + report["note"]]
        return "\n".join(lines) + "\n"

    def render_json(self, report):
        return json.dumps(report, indent=2) + "\n"

    def render_csv(self, report):
        buffer = io.StringIO()
        fields = ["id", "email", "active", "role", "date_joined", "last_login", TOKEN_COLUMN]
        writer = csv.writer(buffer)
        writer.writerow(fields)
        for row in report["users"]:
            writer.writerow([csv_safe(row[f]) for f in fields])
        return buffer.getvalue()
