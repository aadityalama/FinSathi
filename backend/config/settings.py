"""
Django settings for the FinSathi backend.

Anything that changes between machines (secret key, debug flag, allowed hosts,
email backend) is read from ``backend/.env``. Copy ``.env.example`` to ``.env``
and fill in real values. The real ``.env`` is ignored by Git.
"""

import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

# BASE_DIR points at the "backend" folder (the folder that contains manage.py).
BASE_DIR = Path(__file__).resolve().parent.parent

# Load backend/.env into the process environment.
load_dotenv(BASE_DIR / ".env")


# ---------------------------------------------------------------------------
# Core security settings
# ---------------------------------------------------------------------------
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY is missing. Copy backend/.env.example to "
        "backend/.env and set a secret key."
    )

DEBUG = os.getenv("DJANGO_DEBUG", "False").strip().lower() == "true"

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
    if host.strip()
]

# Where the React app runs during development. Used for CORS and, later, for
# the password-reset link that is emailed to users.
FRONTEND_URL = os.getenv("DJANGO_FRONTEND_URL", "http://localhost:5173")


# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party packages
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",  # lets logout revoke tokens
    "corsheaders",
    # Local apps
    "accounts",
    "core",  # health checks, backups, shared command helpers (no models)
    "labs",  # isolated learning demos (race_demo); never real data
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # CorsMiddleware must sit above CommonMiddleware.
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
# SQLite is used for local development. PostgreSQL will replace this in
# production by reading the same settings from environment variables.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# This is the custom user model created in the "accounts" app. It must be set
# before the first migration, otherwise Django's built-in User is used.
AUTH_USER_MODEL = "accounts.User"


# ---------------------------------------------------------------------------
# Password validation
# ---------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# ---------------------------------------------------------------------------
# Internationalization
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kathmandu"
USE_I18N = True
USE_TZ = True


# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
# Locally, emails (including password-reset links) are printed in the terminal.
# Django 6.1 configures mail backends through MAILERS.
MAILERS = {
    "default": {
        "BACKEND": os.getenv(
            "EMAIL_BACKEND",
            "django.core.mail.backends.console.EmailBackend",
        ),
    },
}
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "no-reply@finsathi.local")

# Password-reset links expire after 15 minutes by default. Django's
# default_token_generator also invalidates a link as soon as the user's
# password changes, which makes every link single-use.
PASSWORD_RESET_TIMEOUT = int(os.getenv("PASSWORD_RESET_TIMEOUT_MINUTES", "15")) * 60


# ---------------------------------------------------------------------------
# Django REST Framework
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    # Clients authenticate by sending: Authorization: Bearer <access-token>
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    # Endpoints are private unless a view explicitly allows anonymous access.
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    # Every list endpoint is paginated as ?limit=20&offset=0 by default.
    "DEFAULT_PAGINATION_CLASS": "accounts.pagination.StandardLimitOffsetPagination",
    "PAGE_SIZE": 20,
    # Basic protection against brute-force and abuse. ScopedRateThrottle lets
    # individual views use their own rate from DEFAULT_THROTTLE_RATES.
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/min",
        "user": "1000/day",
        "csrf": "60/min",
        "register": "5/hour",
        "login": "5/min",
        "refresh": "60/min",
        "logout": "30/min",
        "change_password": "5/hour",
        "forgot_password": "5/hour",
        "reset_password": "10/hour",
    },
}


# ---------------------------------------------------------------------------
# Simple JWT
# ---------------------------------------------------------------------------
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=int(os.getenv("ACCESS_TOKEN_LIFETIME_MINUTES", "15"))
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=int(os.getenv("REFRESH_TOKEN_LIFETIME_DAYS", "7"))
    ),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}


# ---------------------------------------------------------------------------
# CORS (browser requests from the React app)
# ---------------------------------------------------------------------------
# A wildcard is not allowed together with credentials, so we list origins.
CORS_ALLOWED_ORIGINS = [FRONTEND_URL]
CORS_ALLOW_CREDENTIALS = True

# Allows the React app to send CSRF-protected requests (needed later when the
# refresh token is stored in an HttpOnly cookie).
CSRF_TRUSTED_ORIGINS = [FRONTEND_URL]


# ---------------------------------------------------------------------------
# Authentication cookies
# ---------------------------------------------------------------------------
# The refresh token is stored in an HttpOnly cookie: JavaScript cannot read it.
# The access token is returned in JSON and kept in React memory only.
REFRESH_TOKEN_COOKIE_NAME = "finsathi_refresh"
REFRESH_TOKEN_COOKIE_PATH = "/api/v1/auth/"

# The CSRF cookie is intentionally readable by JavaScript so React can copy its
# value into the X-CSRFToken header. It is not a secret by itself.
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SAMESITE = "Lax"

# Secure cookies travel over HTTPS only. They switch on automatically when
# DEBUG=False (production) and stay off for local http:// development.
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG


# ---------------------------------------------------------------------------
# Development-only management commands
# ---------------------------------------------------------------------------
# seed_demo_data and race_demo write throwaway data. They refuse to run unless
# DEBUG is on, this flag is true AND the database is local. Off by default.
FINSATHI_ENABLE_DEV_COMMANDS = (
    os.getenv("DJANGO_ENABLE_DEV_COMMANDS", "False").strip().lower() == "true"
)
