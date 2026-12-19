from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.utils import aware_utcnow

from core.safety import confirm


def expired_tokens(now):
    """Exactly the rows SimpleJWT's flushexpiredtokens command deletes."""
    return OutstandingToken.objects.filter(expires_at__lte=now)


class Command(BaseCommand):
    help = (
        "Report on and delete expired refresh-token records. A thin wrapper "
        "around SimpleJWT's flushexpiredtokens (same rows) that adds "
        "--dry-run, counts and a confirmation prompt. Expired tokens can never "
        "be used again, so deleting them logs nobody out."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Only report what would be deleted.",
        )
        parser.add_argument(
            "--noinput",
            "--no-input",
            action="store_true",
            help="Delete without asking for confirmation.",
        )

    def handle(self, *args, **options):
        now = aware_utcnow()
        expired = expired_tokens(now)
        total = OutstandingToken.objects.count()
        expired_count = expired.count()
        expired_blacklisted = BlacklistedToken.objects.filter(token__in=expired).count()

        self.stdout.write("Refresh-token records")
        self.stdout.write(f"  Outstanding (all):           {total}")
        self.stdout.write(f"  Expired:                     {expired_count}")
        self.stdout.write(f"    of which blacklisted:      {expired_blacklisted}")
        self.stdout.write(f"  Not expired (kept):          {total - expired_count}")

        if expired_count == 0:
            self.stdout.write(self.style.SUCCESS("Nothing to clean up."))
            return
        if options["dry_run"]:
            self.stdout.write(self.style.NOTICE("Dry run: nothing was deleted."))
            return
        if not confirm(
            f"Delete {expired_count} expired token record(s)?", options["noinput"]
        ):
            raise CommandError("Cancelled. Nothing was deleted.")

        with transaction.atomic():
            # Re-evaluate with the same cut-off so a token that expires during
            # the prompt is not silently included or missed.
            _, per_model = expired_tokens(now).delete()

        outstanding = per_model.get(OutstandingToken._meta.label, 0)
        blacklisted = per_model.get(BlacklistedToken._meta.label, 0)
        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {outstanding} expired token record(s) "
                f"and {blacklisted} matching blacklist entr(y/ies)."
            )
        )
