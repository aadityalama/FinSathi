# FinSathi

FinSathi is a full-stack personal finance management application built as a
learning project. Phase 1 focuses on secure user accounts: registration, login,
logout, password change, password reset, a protected dashboard and a profile
page, with a Django REST API and a React frontend.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React 19 + Vite 8 + React Router 7 (JavaScript, plain CSS) |
| Backend | Python 3.14, Django 6.1, Django REST Framework 3.18 |
| Authentication | SimpleJWT 5.5 (access + refresh tokens, rotation, blacklist) |
| Database | SQLite (local development), PostgreSQL (future production) |
| API style | REST with JSON, versioned under `/api/v1/` |
| Pagination | `LimitOffsetPagination` (default 20, maximum 100) |
| Tests | Django `TestCase` + DRF `APIClient`; Vitest + Testing Library |
| Version control | Git + GitHub |

## Project structure

```text
FinSathi/
├── .gitignore
├── README.md
├── DEVELOPMENT_PROGRESS.md   # detailed development log and test results
├── backend/                  # Django + DRF API
│   ├── .env.example          # environment template (copy to .env)
│   ├── requirements.txt
│   ├── manage.py
│   ├── config/               # settings, root URLs, WSGI/ASGI
│   ├── core/                 # check_system, backup_database, shared helpers (no models)
│   ├── labs/                 # RaceDemoWallet + race_demo (isolated learning demo)
│   └── accounts/             # custom User model, auth API, tests
│       ├── management/commands/  # seed_demo_data, user_report, cleanup_tokens
│       ├── models.py         # email-based User + UserManager
│       ├── serializers.py    # register, login, password validation
│       ├── views.py          # all auth + dashboard endpoints
│       ├── urls.py
│       ├── cookies.py        # HttpOnly refresh-cookie helpers
│       ├── csrf.py           # CSRF enforcement for cookie endpoints
│       ├── tokens.py         # reset tokens + refresh-token revocation
│       ├── emails.py         # password-reset email
│       ├── pagination.py     # StandardLimitOffsetPagination
│       ├── tests.py          # 62 API tests
│       └── test_commands.py  # management command tests
└── frontend/                 # React + Vite app
    ├── .env.example          # VITE_API_BASE_URL template
    └── src/
        ├── api/              # client.js (tokens, CSRF, refresh) + auth.js (endpoints)
        ├── auth/             # AuthProvider, useAuth, ProtectedRoute, PublicOnlyRoute
        ├── components/       # Button, FormField, Alert, StatCard, Icon, ...
        ├── layouts/          # AuthLayout (login pages), AppLayout (sidebar shell)
        ├── pages/            # one file per screen
        ├── hooks/            # useForm, useDocumentTitle
        ├── utils/            # validation + formatting helpers
        └── styles/           # plain CSS with design tokens
```

The frontend and backend are deliberately kept in separate directories so they
can be developed, tested, and deployed independently.

Not committed (see `.gitignore`): `backend/.env`, `backend/db.sqlite3`,
`backend/backups/`, `backend/reports/`,
`backend/myenv/`, `frontend/node_modules/`, `frontend/dist/`,
`frontend/.env.local`, logs and `__pycache__/`.

## Phase 1 scope

- [x] User registration
- [x] User login
- [x] User logout
- [x] Change password
- [x] Forgot password (email reset link)
- [x] Reset password
- [x] Protected user dashboard
- [x] React frontend: login, register, forgot/reset password, change
      password, dashboard, profile, logout, 404

Future phases will add income tracking, expense tracking, budgeting, savings,
and financial reports. The dashboard totals are clearly labelled placeholders
until then.

---

## Getting started (local development)

### Prerequisites

- Python **3.12+** (developed with 3.14)
- Node.js **20+** and npm (developed with Node 24 / npm 11)
- Git

### 1. Clone the repository

```bash
git clone <repository-url> FinSathi
cd FinSathi
```

### 2. Backend setup (Django)

```bash
cd backend

# Create and activate a virtual environment (first time only)
python3 -m venv myenv
source myenv/bin/activate            # Windows: myenv\Scripts\activate

# Install the pinned dependencies
python -m pip install -r requirements.txt

# Create your local environment file and generate a secret key
cp .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# paste the generated key into DJANGO_SECRET_KEY inside backend/.env

# Create the database tables and an admin account
python manage.py migrate
python manage.py createsuperuser     # asks for email + password (no username)

# Start the API
python manage.py runserver
```

- API: `http://localhost:8000/api/v1/`
- Django admin: `http://localhost:8000/admin/` (log in with email + password)

### 3. Frontend setup (React)

In a **second terminal**, keeping the backend running:

```bash
cd frontend
npm install
cp .env.example .env.local           # first time only
npm run dev
```

Open **http://localhost:5173**.

> Use `localhost` for both the app and the API. Do not open the app at
> `127.0.0.1:5173`: the browser would treat it as a different site and the
> refresh cookie would not be sent. Vite is pinned to port 5173 because that is
> the only origin Django allows (CORS/CSRF).

### 4. Run the tests

Backend (from `backend/`, with `myenv` active):

```bash
python manage.py test                # 136 tests (62 API + 74 command tests)
python manage.py check
python manage.py check_system        # FinSathi health report
python manage.py makemigrations --check --dry-run
```

Frontend (from `frontend/`):

| Command | What it does |
|---|---|
| `npm run lint` | Lint with oxlint |
| `npm test` | Run the Vitest + Testing Library suite (33 tests) |
| `npm run build` | Production build into `frontend/dist/` |
| `npm run preview` | Serve the production build on port 5173 |

### 5. Try password reset locally

1. With both servers running, click **Forgot password?** on the login page.
2. No real email is sent. Django's **console email backend** prints the email
   in the terminal running `runserver`. The reset link is on one line, for
   example `http://localhost:5173/reset-password?uid=...&token=...`.
3. Open that link in the browser where FinSathi is open. It works once and
   expires after 15 minutes.

### Environment variables

`backend/.env` (copy from `backend/.env.example`):

| Variable | Purpose | Default in template |
|---|---|---|
| `DJANGO_SECRET_KEY` | Django secret key (**required**, keep private) | placeholder |
| `DJANGO_DEBUG` | `True` for local development | `True` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names | `127.0.0.1,localhost` |
| `DJANGO_FRONTEND_URL` | React origin, used for CORS/CSRF and reset links | `http://localhost:5173` |
| `EMAIL_BACKEND` | Email backend | console backend |
| `DEFAULT_FROM_EMAIL` | Sender address | `no-reply@finsathi.local` |
| `PASSWORD_RESET_TIMEOUT_MINUTES` | Reset-link lifetime | `15` |
| `ACCESS_TOKEN_LIFETIME_MINUTES` | Access-token lifetime | `15` |
| `REFRESH_TOKEN_LIFETIME_DAYS` | Refresh-token lifetime | `7` |
| `DJANGO_ENABLE_DEV_COMMANDS` | Allows `seed_demo_data` and `race_demo` (also needs `DEBUG=True` and a local DB) | `False` |

`frontend/.env.local` (copy from `frontend/.env.example`):

| Variable | Purpose | Default |
|---|---|---|
| `VITE_API_BASE_URL` | API base URL | `http://localhost:8000/api/v1` |

---

## Architecture and security

- The API is versioned under `/api/v1/` so future mobile applications and
  external integrations can rely on stable endpoints.
- Custom `User` model: email is the login identifier (no username).
- **Access token** (15 minutes) is returned in JSON and kept **only in React
  memory**, never in `localStorage` or `sessionStorage`.
- **Refresh token** (7 days) is stored only in an `HttpOnly`, `SameSite=Lax`
  cookie named `finsathi_refresh`, limited to the path `/api/v1/auth/`
  (`Secure` when `DEBUG=False`). JavaScript can never read it.
- Refresh tokens are **rotated** on every refresh, and the old one is
  **blacklisted**. Logout blacklists the current refresh token.
- Changing or resetting a password **revokes every refresh token** for that
  user (all devices are logged out).
- **CSRF** is enforced on login, refresh and logout (the endpoints that use the
  cookie). The frontend sends the token in the `X-CSRFToken` header.
- **CORS** allows only the React origin, with credentials.
- Django's four **password validators** run on register, change and reset.
- **Rate limits** protect the auth endpoints (see the table below).
- Private endpoints are `IsAuthenticated` by default; public ones opt in with
  `AllowAny`.
- Secrets live in `backend/.env`, which is ignored by Git. Only `.env.example`
  is committed.

### How the frontend handles authentication

- All token handling is in `frontend/src/api/client.js`.
- On page load the app calls `/auth/refresh/` once to restore the session.
- If a private request returns 401, the app refreshes **once** (shared by all
  parallel requests, because refresh rotates the cookie) and retries the
  request **once**. If refresh fails, the user is signed out and sent to the
  login page.
- Validation errors from the API are shown next to the matching form field.

---

## API documentation

Base URL: `http://localhost:8000/api/v1`. All requests and responses use JSON.
Browsers must send requests with credentials (`credentials: "include"`) so the
refresh cookie is sent and received.

| Method | Endpoint | Auth | CSRF header | Rate limit | Purpose |
|---|---|---|---|---|---|
| GET | `/auth/csrf/` | Public | No | 60/min | Get a CSRF token (also sets the `csrftoken` cookie) |
| POST | `/auth/register/` | Public | No | 5/hour | Create an account |
| POST | `/auth/login/` | Public | **Yes** | 5/min | Get an access token; sets the refresh cookie |
| POST | `/auth/refresh/` | Refresh cookie | **Yes** | 60/min | Rotate the refresh cookie; get a new access token |
| POST | `/auth/logout/` | Refresh cookie | **Yes** | 30/min | Blacklist the refresh token; clear the cookie |
| GET | `/auth/me/` | Bearer token | No | 1000/day | Current user profile |
| POST | `/auth/change-password/` | Bearer token | No | 5/hour | Change password (logs out all devices) |
| POST | `/auth/forgot-password/` | Public | No | 5/hour | Send a reset link (always the same response) |
| POST | `/auth/reset-password/` | Reset token | No | 10/hour | Set a new password from `uid` + `token` |
| GET | `/dashboard/` | Bearer token | No | 1000/day | Profile plus placeholder finance totals |

Anonymous requests are also limited to 60/min overall.

**Bearer token** means the header `Authorization: Bearer <access-token>`.
**CSRF header** means `X-CSRFToken: <csrfToken from /auth/csrf/>`.

### `GET /auth/csrf/`

```json
200 OK
{ "csrfToken": "<masked-csrf-token>" }
```

### `POST /auth/register/`

```json
{
  "email": "user@example.com",
  "first_name": "Optional",
  "last_name": "Optional",
  "password": "<strong-password>",
  "password_confirm": "<strong-password>"
}
```

```json
201 Created
{ "id": 2, "email": "user@example.com", "first_name": "Optional",
  "last_name": "Optional", "date_joined": "2026-12-12T21:00:00+05:45" }
```

Registration does not log the user in. Errors (400) are per field, for example
`{"email": ["An account with this email already exists."]}` or
`{"password": ["This password is too common."]}`.

### `POST /auth/login/` (CSRF header required)

```json
{ "email": "user@example.com", "password": "<password>" }
```

```json
200 OK
{
  "access": "<access-token>",
  "user": { "id": 2, "email": "user@example.com", "first_name": "",
            "last_name": "", "date_joined": "..." }
}
```

The refresh token is **not** in the body; it is set as the `finsathi_refresh`
HttpOnly cookie. Wrong credentials or an inactive account return
`401 {"detail": "Invalid email or password."}`.

### `POST /auth/refresh/` (CSRF header required, no body)

```json
200 OK
{ "access": "<new-access-token>" }
```

A new refresh cookie is set and the old one is blacklisted. A missing,
expired, blacklisted or tampered cookie returns `401`.

### `POST /auth/logout/` (CSRF header required, no body)

```json
200 OK
{ "detail": "Logged out successfully." }
```

Works even if the cookie is already missing.

### `GET /auth/me/` (Bearer token)

```json
200 OK
{ "id": 2, "email": "user@example.com", "first_name": "", "last_name": "",
  "date_joined": "..." }
```

### `POST /auth/change-password/` (Bearer token)

```json
{
  "old_password": "<current-password>",
  "new_password": "<new-password>",
  "new_password_confirm": "<new-password>"
}
```

```json
200 OK
{ "detail": "Password changed successfully." }
```

All refresh tokens for the user are revoked and the cookie is cleared.

### `POST /auth/forgot-password/`

```json
{ "email": "user@example.com" }
```

```json
200 OK
{ "detail": "If an account with that email exists, a password reset link has been sent." }
```

The response is identical for unknown and inactive accounts, so it cannot be
used to discover who is registered. Only active accounts receive an email.

### `POST /auth/reset-password/`

```json
{
  "uid": "<uid from the email link>",
  "token": "<token from the email link>",
  "new_password": "<new-password>",
  "new_password_confirm": "<new-password>"
}
```

```json
200 OK
{ "detail": "Password has been reset successfully." }
```

The link expires after 15 minutes and stops working once the password has
changed (single use). An invalid link returns
`400 {"token": ["This password reset link is invalid or has expired."]}`.
All refresh tokens for the user are revoked.

### `GET /dashboard/` (Bearer token)

```json
200 OK
{
  "user": { "id": 2, "email": "user@example.com", "first_name": "",
            "last_name": "", "date_joined": "..." },
  "currency": "NPR",
  "summary": { "total_income": 0, "total_expenses": 0, "balance": 0,
               "monthly_budget": 0, "savings_goal": 0 },
  "note": "Income, expense, budget and savings modules will fill these totals in future phases."
}
```

### Common error responses

| Status | Meaning | Example body |
|---|---|---|
| 400 | Validation error | `{"field": ["message"]}` |
| 401 | Missing/expired access token or invalid credentials | `{"detail": "..."}` |
| 403 | CSRF check failed | `{"detail": "CSRF verification failed."}` |
| 429 | Rate limit reached | `{"detail": "Request was throttled. Expected available in 42 seconds."}` |

### Pagination (for future list endpoints)

List endpoints use `LimitOffsetPagination`: `?limit=20&offset=40`
(default 20, maximum 100). Responses have the shape
`{"count": 137, "next": "...", "previous": "...", "results": [...]}`.

---

## Management commands

Custom `manage.py` commands (Step 7). Run them from `backend/` with `myenv`
active. Every command supports `--help`.

| Command | App | Purpose | Writes data? |
|---|---|---|---|
| `check_system` | core | Health report: Django checks, DB connection, `PRAGMA quick_check`, pending migrations, JWT/CORS/secret settings. Exit code 1 on failure. | No |
| `backup_database` | core | Consistent SQLite backup with the online backup API, integrity-checked, never overwrites. | New file only |
| `user_report` | accounts | User totals and activity; emails masked by default; table/JSON/CSV. | No (optional new file) |
| `cleanup_tokens` | accounts | Wrapper around SimpleJWT `flushexpiredtokens` with `--dry-run`, counts and confirmation. | Deletes expired token rows |
| `seed_demo_data` | accounts | **Dev only.** Creates `demo-user-NN@demo.finsathi.test` accounts. | Demo users |
| `race_demo` | labs | **Dev only.** Shows a lost-update race condition with real threads, and the fix. | Throwaway row, deleted after |

```bash
python manage.py check_system                 # add --deploy before going live
python manage.py backup_database              # -> backend/backups/finsathi-YYYYmmdd-HHMMSS.sqlite3
python manage.py user_report --days 7 --format json
python manage.py cleanup_tokens --dry-run     # then without --dry-run
python manage.py seed_demo_data --count 3     # prompts for the password (never a CLI argument)
python manage.py race_demo --mode unsafe      # then --mode atomic
```

Safety notes:

- **Development-only commands** (`seed_demo_data`, `race_demo`) need all three:
  `DJANGO_DEBUG=True`, `DJANGO_ENABLE_DEV_COMMANDS=true`, and a local database.
  `DEBUG` alone is not enough.
- `seed_demo_data --reset` deletes only accounts matching
  `demo-user-NN@demo.finsathi.test` that are not staff or superusers. The demo
  password is entered with a hidden prompt, or read from
  `FINSATHI_DEMO_PASSWORD` with `--noinput`. It is never printed.
- `backup_database` and `user_report --output` create files with mode `0600`.
  **On a volume with "Ignore ownership" enabled (this SSD), macOS does not
  enforce file permissions**, and the commands print a warning saying so.
  Backups contain password hashes: never commit or share them.
- `user_report` counts *unexpired, non-blacklisted refresh tokens*. That is an
  upper bound, not a count of active sessions. CSV output neutralises
  spreadsheet formulas (`=`, `+`, `-`, `@`).
- `race_demo --mode lock` (`select_for_update`) is skipped on SQLite, which
  has no row-level locks. Use `--mode atomic` (F() expressions) there.
- Built-ins that were **not** duplicated: `check`, `migrate --check`,
  `dumpdata`, `clearsessions`, `flushexpiredtokens`.

---

## Status

Completed:

- Step 0: Git repository, root files, environment template.
- Step 1: Backend dependencies pinned in `requirements.txt`.
- Step 2: Django project `config` and app `accounts`.
- Step 3: Custom email-based `User` model, manager, admin, settings,
  migrations, and superuser verification.
- Step 4: JWT authentication API (register, login, refresh, logout, me,
  change password), CSRF-protected cookies, pagination, throttling, and 30
  automated tests.
- Step 5: Forgot/reset password with expiring single-use tokens and console
  email, protected dashboard endpoint, refresh-token revocation on password
  change/reset, and 51 automated tests.
- Step 6: React + Vite frontend with in-memory access tokens, cookie-based
  refresh with single-flight retry, CSRF handling, session restore, protected
  routes, responsive sidebar layout, profile and 404 pages, and 28 frontend
  tests. Reset emails are now sent as plain text so the printed link can be
  copied directly (53 backend tests).
- Manual verification by the developer: login, logout, profile, change
  password, forgot password and reset password all confirmed working.
- UI redesign: the frontend now follows the finalized FinSathi Figma design
  system — Light and Dark mode (follows the OS until toggled), self-hosted
  Inter / Fraunces / JetBrains Mono fonts, an ink sidebar with a mobile
  drawer, a password-strength guide, and a redesigned dashboard. Dashboard
  totals come from the API and are labelled "Placeholder"; charts,
  transactions and budgets are clearly labelled "Demo data" until those
  modules exist. 33 frontend tests, 53 backend tests, 0 axe accessibility
  violations.

- Step 7: Django custom management commands and backend automation —
  `check_system`, `backup_database`, `user_report`, `cleanup_tokens`,
  `seed_demo_data` and `race_demo`, new `core` and `labs` apps, 74 command
  tests. Also fixed: login now records `last_login` (honours SimpleJWT's
  `UPDATE_LAST_LOGIN`), with 9 regression tests. 136 backend tests in total.

Phase 1 (authentication) is complete on both backend and frontend. See
`DEVELOPMENT_PROGRESS.md` for the detailed development log and test results.
