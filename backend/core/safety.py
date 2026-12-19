"""Guards shared by commands that must only ever run on a developer machine.

DEBUG alone is not a safe boundary: it is easy to leave on by mistake. A
development-only command therefore needs all three of these to be true:

1. ``DEBUG`` is on.
2. The developer opted in explicitly with ``DJANGO_ENABLE_DEV_COMMANDS=true``
   (read into ``settings.FINSATHI_ENABLE_DEV_COMMANDS``). It is off by default.
3. The database is local: a SQLite file, or PostgreSQL on localhost.
"""

from django.conf import settings
from django.core.management.base import CommandError
from django.db import connections

LOCAL_DATABASE_HOSTS = {"", "localhost", "127.0.0.1", "::1"}


def database_is_local(alias="default"):
    """Return True if the database clearly lives on this machine."""
    db = connections[alias].settings_dict
    engine = db.get("ENGINE", "")
    if engine.endswith("sqlite3"):
        return True
    return str(db.get("HOST") or "").strip().lower() in LOCAL_DATABASE_HOSTS


def ensure_development_environment(command_name, alias="default"):
    """Raise CommandError unless every development-only condition holds."""
    problems = []
    if not settings.DEBUG:
        problems.append("DEBUG is off")
    if not getattr(settings, "FINSATHI_ENABLE_DEV_COMMANDS", False):
        problems.append("DJANGO_ENABLE_DEV_COMMANDS is not set to true")
    if not database_is_local(alias):
        problems.append("the database is not local")
    if problems:
        raise CommandError(
            f"{command_name} is a development-only command and was refused: "
            + "; ".join(problems)
            + ". Set DJANGO_DEBUG=True and DJANGO_ENABLE_DEV_COMMANDS=true in "
            "backend/.env on your own machine to allow it."
        )


def confirm(prompt, noinput):
    """Ask the user to type 'yes'. Returns True immediately with --noinput."""
    if noinput:
        return True
    answer = input(f"{prompt} Type 'yes' to continue: ")
    return answer.strip().lower() == "yes"
