"""How demo accounts are identified.

A demo account must match ALL of these, so a reset can never touch a real
account, a staff member or a superuser:

* email exactly ``demo-user-NN@demo.finsathi.test`` (``.test`` is a reserved
  top-level domain, so no real mailbox can ever have this address);
* ``is_staff`` is False and ``is_superuser`` is False.
"""

import re

from .models import User

DEMO_DOMAIN = "demo.finsathi.test"
DEMO_EMAIL_TEMPLATE = "demo-user-{number:02d}@" + DEMO_DOMAIN
DEMO_EMAIL_RE = re.compile(r"^demo-user-\d{2,3}@demo\.finsathi\.test$")
MAX_DEMO_USERS = 50


def demo_email(number):
    return DEMO_EMAIL_TEMPLATE.format(number=number)


def is_demo_email(email):
    return bool(DEMO_EMAIL_RE.match(email or ""))


def demo_users():
    """Queryset of accounts that are safe to treat as demo data."""
    return User.objects.filter(
        email__endswith="@" + DEMO_DOMAIN,
        email__regex=DEMO_EMAIL_RE.pattern,
        is_staff=False,
        is_superuser=False,
    )
