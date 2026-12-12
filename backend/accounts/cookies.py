from django.conf import settings


def _max_age_seconds():
    return int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())


def set_refresh_cookie(response, refresh_token):
    """Attach the refresh token as a locked-down HttpOnly cookie.

    HttpOnly     -> JavaScript cannot read the token (protects against XSS).
    Secure       -> HTTPS only in production.
    SameSite=Lax -> not sent on most cross-site requests.
    Path         -> only sent to /api/v1/auth/ endpoints, not the whole API.
    """
    response.set_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token,
        max_age=_max_age_seconds(),
        httponly=True,
        secure=not settings.DEBUG,
        samesite="Lax",
        path=settings.REFRESH_TOKEN_COOKIE_PATH,
    )
    return response


def clear_refresh_cookie(response):
    response.delete_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        path=settings.REFRESH_TOKEN_COOKIE_PATH,
        samesite="Lax",
    )
    return response
