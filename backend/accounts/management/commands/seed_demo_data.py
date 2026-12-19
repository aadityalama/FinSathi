import os
from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from accounts.demo import MAX_DEMO_USERS, demo_email, demo_users
from accounts.models import User
from core.safety import confirm, ensure_development_environment

PASSWORD_ENV_VAR = "FINSATHI_DEMO_PASSWORD"


class Command(BaseCommand):
    help = (
        "DEVELOPMENT ONLY. Create demo user accounts "
        "(demo-user-NN@demo.finsathi.test) for manual and frontend testing. "
        "Financial demo data will be added when those modules exist."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=3,
            help=f"How many demo users should exist (1-{MAX_DEMO_USERS}, default 3).",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help=(
                "Delete existing demo accounts first. Only accounts matching the "
                "demo email pattern that are not staff or superusers are deleted."
            ),
        )
        parser.add_argument(
            "--noinput",
            "--no-input",
            action="store_true",
            help=(
                f"Do not prompt. The password is then read from the "
                f"{PASSWORD_ENV_VAR} environment variable."
            ),
        )

    def handle(self, *args, **options):
        ensure_development_environment("seed_demo_data")

        count = options["count"]
        if not 1 <= count <= MAX_DEMO_USERS:
            raise CommandError(f"--count must be between 1 and {MAX_DEMO_USERS}.")
        noinput = options["noinput"]

        # Refuse if a non-demo account (e.g. staff) already uses a demo address.
        wanted = [demo_email(n) for n in range(1, count + 1)]
        blocked = User.objects.filter(email__in=wanted).exclude(
            pk__in=demo_users().values("pk")
        )
        if blocked.exists():
            raise CommandError(
                "A staff or superuser account already uses a demo email address. "
                "Refusing to touch it."
            )

        if options["reset"]:
            existing = demo_users().count()
            if existing and not confirm(
                f"This deletes {existing} demo account(s) and their tokens.", noinput
            ):
                raise CommandError("Cancelled. Nothing was changed.")

        existing_emails = set(
            demo_users().filter(email__in=wanted).values_list("email", flat=True)
        )
        to_create = (
            wanted if options["reset"] else [e for e in wanted if e not in existing_emails]
        )
        password = self.get_password(noinput) if to_create else None

        with transaction.atomic():
            deleted = 0
            if options["reset"]:
                doomed = demo_users()
                # Tokens use SET_NULL on user delete; remove them explicitly so
                # no orphaned token rows are left behind.
                OutstandingToken.objects.filter(user__in=doomed).delete()
                deleted, _ = doomed.delete()
            created = []
            for email in to_create:
                number = int(email.split("@")[0].rsplit("-", 1)[1])
                User.objects.create_user(
                    email=email,
                    password=password,
                    first_name="Demo",
                    last_name=f"User {number:02d}",
                )
                created.append(email)

        if options["reset"]:
            self.stdout.write(self.style.WARNING(f"Deleted demo accounts: {deleted}"))
        for email in created:
            self.stdout.write(self.style.SUCCESS(f"Created {email}"))
        skipped = len(wanted) - len(created)
        if skipped:
            self.stdout.write(f"Already present (unchanged): {skipped}")
        self.stdout.write(
            f"{len(created)} created. Demo accounts share the password you "
            "entered; it is not shown here."
        )

    def get_password(self, noinput):
        if noinput:
            password = os.environ.get(PASSWORD_ENV_VAR, "")
            if not password:
                raise CommandError(
                    f"--noinput needs the {PASSWORD_ENV_VAR} environment variable."
                )
        else:
            password = getpass("Password for the demo accounts: ")
            if password != getpass("Password (again): "):
                raise CommandError("The passwords did not match.")
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError("Password rejected: " + " ".join(exc.messages)) from exc
        return password
