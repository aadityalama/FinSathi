"""CSRF protection for the cookie-based authentication endpoints.

Django REST Framework marks every APIView as CSRF-exempt, because APIs
normally authenticate with an Authorization header instead of cookies. Three
of our endpoints (login, refresh, logout) read or write the refresh cookie, so
they need Django's CSRF check explicitly.
"""

from django.core.exceptions import PermissionDenied
from django.middleware.csrf import CsrfViewMiddleware

_csrf_middleware = CsrfViewMiddleware(lambda request: None)


def enforce_csrf(request):
    """Validate the CSRF token or raise PermissionDenied (HTTP 403).

    The browser must send the value of the "csrftoken" cookie back in the
    X-CSRFToken header. A malicious third-party site cannot read that cookie,
    so it cannot forge this header.

    Django's middleware returns a rejection response instead of raising, so we
    convert that response into an exception that DRF turns into JSON.
    """
    rejection = _csrf_middleware.process_view(request, None, (), {})
    if rejection is not None:
        raise PermissionDenied("CSRF verification failed.")
