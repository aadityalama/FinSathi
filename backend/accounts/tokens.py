"""Helpers for password-reset links and refresh-token revocation."""

import binascii

from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from .models import User


def make_password_reset_token(user):
    """Return a (uid, token) pair for a password-reset link.

    uid   -> the user's primary key, encoded so it is safe inside a URL.
    token -> a signed value from Django that includes the current password
             hash and a timestamp. It expires after PASSWORD_RESET_TIMEOUT and
             stops working automatically once the password changes.
    """
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return uid, token


def get_user_from_uid(uid):
    """Decode a uid and return the matching user, or None if it is invalid."""
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        return User.objects.get(pk=user_id)
    except (
        TypeError,
        ValueError,
        OverflowError,
        UnicodeDecodeError,
        binascii.Error,
        DjangoValidationError,
        User.DoesNotExist,
    ):
        return None


def is_valid_password_reset_token(user, token):
    """Check the signature and expiry of a reset token."""
    return default_token_generator.check_token(user, token)


def blacklist_all_refresh_tokens(user):
    """Revoke every refresh token issued to a user.

    Used after a password change or reset so old sessions cannot obtain new
    access tokens. Already-issued access tokens still expire on their own
    after 15 minutes.
    """
    revoked = 0
    for outstanding in OutstandingToken.objects.filter(user=user):
        _, created = BlacklistedToken.objects.get_or_create(token=outstanding)
        if created:
            revoked += 1
    return revoked
