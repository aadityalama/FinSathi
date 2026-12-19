# FinSathi — Development Handover

**Prepared for:** Claude Code
**Prepared by:** OpenCode (Steps 0–5), Claude Code (Step 6)
**Date:** 12 December 2026 (updated after Step 6)
**Project path:** `~/Desktop/FinSathi`
**Branch:** `main`
**Current phase:** Phase 1 — Authentication
**Backend status:** Complete
**Frontend status:** Complete (Step 6)
**Development server at handover:** Stopped (port 8000 free)
**Working tree at handover:** Clean
**Manual verification:** Passed (confirmed by the developer, 13 December 2026)
**Submission status:** Prepared for GitHub; not pushed (no remote configured yet)
**Next gate:** Wait for explicit approval before pushing to GitHub or starting Step 7

This document is the complete hand-off report for continuing FinSathi in Claude
Code. It contains **no passwords, secret keys, authentication tokens, or reset
tokens**.

---

## 1. Executive summary

FinSathi is a full-stack personal finance application. Phase 1 is the secure
authentication system, and the Django backend for that phase is complete.

- **53 backend tests pass. 28 frontend tests pass. 19/19 end-to-end browser
  checks pass.**
- All requested authentication endpoints are implemented.
- JWT rotation, refresh-token blacklisting, HttpOnly cookies, CSRF protection,
  CORS, throttling, and `LimitOffsetPagination` are working.
- The local superuser, admin account, database records, virtual environment, and
  Git history have been preserved.
- **Step 6 is complete:** the React + Vite frontend covers login, registration,
  forgot/reset password, change password, protected dashboard, profile, logout
  and a 404 page, all connected to the existing API.
- The next step (Step 7) must not begin without the user's explicit approval.

---

## 2. Project architecture

### 2.1 Separation of concerns

```text
React + Vite frontend  ──HTTP/JSON──>  Django REST API  ──ORM──>  SQLite
        │                                   │
        │                                   ├── JWT access token in memory
        │                                   ├── HttpOnly refresh cookie
        │                                   ├── token blacklist tables
        │                                   └── console email backend
        └── frontend/ (Step 6, complete)
```

- `backend/` is a Django 6.1 + Django REST Framework project.
- `frontend/` is a separate React 19 + Vite 8 project (JavaScript, plain CSS).
- The API is versioned under `/api/v1/`.
- SQLite is used locally. PostgreSQL is planned for production.
- The Django admin is available at `/admin/` and uses email-based login.

### 2.2 Authentication request flow

1. React calls `GET /api/v1/auth/csrf/`.
2. React sends login credentials with the `X-CSRFToken` header.
3. The API returns a **15-minute access token** in JSON and sets a **7-day
   refresh token** in an `HttpOnly` cookie.
4. React keeps the access token in memory only.
5. Private requests send `Authorization: Bearer <access-token>`.
6. When the access token expires, React calls `/api/v1/auth/refresh/`.
7. Refresh rotation issues a new refresh token and blacklists the old one.
8. Logout blacklists the current refresh token and clears the cookie.
9. Password change and password reset revoke **all** outstanding refresh
   tokens for that user.

### 2.3 Password-reset flow

1. React calls `POST /api/v1/auth/forgot-password/` with an email address.
2. The backend always returns the same generic message, so account existence is
   not revealed.
3. For an active account, Django creates a signed, expiring reset token and
   sends an email through the **console email backend**.
4. Locally, the reset link is printed in the Django terminal.
5. React calls `POST /api/v1/auth/reset-password/` with `uid`, `token`, and the
   new password.
6. The reset token expires after **15 minutes** and becomes invalid after the
   password changes, making it single-use.
7. All existing refresh tokens are revoked after a successful reset.

---

## 3. Existing folder structure

```text
FinSathi/
├── .gitignore
├── README.md
├── DEVELOPMENT_PROGRESS.md
└── backend/
    ├── .env                         # local secrets, ignored by Git
    ├── .env.example                 # safe template, committed
    ├── db.sqlite3                   # local database, ignored by Git
    ├── manage.py
    ├── requirements.txt
    ├── myenv/                       # virtual environment, ignored by Git
    ├── accounts/
    │   ├── __init__.py
    │   ├── admin.py
    │   ├── apps.py
    │   ├── cookies.py
    │   ├── csrf.py
    │   ├── emails.py
    │   ├── migrations/
    │   │   ├── __init__.py
    │   │   └── 0001_initial.py
    │   ├── models.py
    │   ├── pagination.py
    │   ├── serializers.py
    │   ├── tests.py
    │   ├── tokens.py
    │   ├── urls.py
    │   └── views.py
    └── config/
        ├── __init__.py
        ├── asgi.py
        ├── settings.py
        ├── urls.py
        └── wsgi.py
└── frontend/
    ├── .env.example                 # VITE_API_BASE_URL template, committed
    ├── .env.local                   # local copy, ignored by Git (optional)
    ├── .gitignore
    ├── .oxlintrc.json               # lint rules
    ├── index.html
    ├── package.json / package-lock.json
    ├── vite.config.js               # port 5173 (strict) + Vitest config
    ├── public/favicon.svg
    └── src/
        ├── main.jsx                 # BrowserRouter + AuthProvider + CSS
        ├── App.jsx                  # all routes
        ├── App.test.jsx             # page/route integration tests
        ├── config.js                # API_BASE_URL
        ├── api/
        │   ├── client.js            # tokens, CSRF, refresh, errors
        │   ├── client.test.js
        │   └── auth.js              # one function per endpoint + restoreSession
        ├── auth/
        │   ├── context.js
        │   ├── AuthProvider.jsx     # user, status, flash, login/logout/endSession
        │   ├── useAuth.js
        │   ├── ProtectedRoute.jsx
        │   └── PublicOnlyRoute.jsx
        ├── components/              # Alert, Badge, Button, FormField, FullPageLoader,
        │                            # Icon, Logo, PageHeader, Spinner, StatCard
        ├── hooks/                   # useForm, useDocumentTitle
        ├── layouts/                 # AuthLayout, AppLayout (sidebar / drawer)
        ├── pages/                   # Login, Register, ForgotPassword, ResetPassword,
        │                            # ChangePassword, Dashboard, Profile, NotFound
        ├── styles/                  # base.css (tokens), components, layouts, pages
        ├── test/                    # setup.js, helpers.js
        └── utils/                   # validation.js (+ tests), format.js
```

`node_modules/`, `frontend/dist/` and `frontend/.env.local` are ignored by Git.

---

## 4. Technology stack

| Layer | Technology |
|---|---|
| Backend language | Python 3.14.7 |
| Backend framework | Django 6.1.4 |
| API framework | Django REST Framework 3.18.3 |
| Authentication | SimpleJWT 5.5.1 with token blacklist app |
| JWT library | PyJWT 2.15.1 |
| Database | SQLite locally; PostgreSQL planned for production |
| Email locally | Django console email backend |
| CORS | django-cors-headers 4.9.0 |
| Environment loading | python-dotenv 1.2.4 |
| Frontend | React 19.3 + Vite 8.4 + React Router 7.18 (JavaScript) |
| Frontend tests | Vitest 5 + Testing Library + jsdom |
| Frontend lint | oxlint |
| Node.js | 24.15 (npm 11.12) |
| Styling | Plain CSS |
| API style | REST + JSON, versioned under `/api/v1/` |
| Pagination | `LimitOffsetPagination`, default 20, maximum 100 |
| Version control | Git on `main` |

Pinned backend packages in `backend/requirements.txt`:

```text
asgiref==3.13.0
Django==6.1.4
django-cors-headers==4.9.0
djangorestframework==3.18.3
djangorestframework_simplejwt==5.5.1
PyJWT==2.15.1
python-dotenv==1.2.4
sqlparse==0.6.1
```

---

## 5. Completed development steps 0–5

| Step | Status | What was completed |
|---|---|---|
| Step 0 | Complete | Git repository, root `.gitignore`, `README.md`, `backend/.env.example` |
| Step 1 | Complete | Backend dependencies installed in `backend/myenv`; `requirements.txt` pinned |
| Step 2 | Complete | Django project `config` and app `accounts` created inside the existing `backend/` folder |
| Step 3 | Complete | Custom email-based `User` model and manager, admin registration, `.env`, migrations, local superuser |
| Step 4 | Complete | Register, login, refresh, logout, me, change-password APIs; JWT cookies; CSRF; throttling; pagination; 30 tests |
| Step 5 | Complete | Forgot/reset password, protected dashboard, expiring single-use reset tokens, refresh-token revocation, 21 new tests |
| Step 6 | Complete | React + Vite frontend: all auth pages, protected dashboard, profile, 404, session restore, auto refresh, responsive UI, 28 frontend tests |

### Step 4 details

- Email-based login with a custom user model (`USERNAME_FIELD = "email"`).
- Access token returned in JSON; refresh token stored in an HttpOnly cookie.
- Refresh rotation enabled with blacklist-after-rotation.
- Logout blacklists the refresh token.
- Explicit CSRF checks for login, refresh, and logout.
- Scoped rate limiting.
- `LimitOffsetPagination` configured globally.
- 30 automated tests.

### Step 5 details

- Forgot-password API with generic responses and console email.
- Reset-password API with signed, expiring, single-use tokens.
- Protected dashboard API with placeholder finance totals.
- Password change and reset revoke all outstanding refresh tokens.
- Separate throttles for forgot and reset requests.
- 21 new tests, bringing the total to 51.

### Step 6 details

- React + Vite frontend in `frontend/`, served on `http://localhost:5173`
  (`strictPort`, because Django only allows that origin).
- `src/api/client.js` owns all token handling:
  - access token in a module variable only (never `localStorage` /
    `sessionStorage`);
  - `credentials: "include"` on every request;
  - CSRF token fetched from `/auth/csrf/`, kept in memory, sent as
    `X-CSRFToken` on login/refresh/logout; on a CSRF 403 it fetches a fresh
    token and retries once;
  - on a 401 from a private request it refreshes **once** (a single shared
    promise for parallel requests, because refresh rotates the cookie) and
    retries **once**; if the token was already renewed by another request it
    retries without refreshing again;
  - if refresh fails with 401/403 the session is expired locally and the user
    is sent to `/login` with a message; network errors do not log users out;
  - DRF errors become `ApiError` with `fieldErrors` for forms; 429 shows the
    wait time; 5xx never shows raw server details.
- `AuthProvider` restores the session on load (`POST /auth/refresh/` then
  `GET /auth/me/`), exposes `user`, `status`, `login`, `logout`,
  `endSession`, `refreshUser`, and a one-time `flash` message for the login
  page.
- After a deliberate logout or password change the next login starts on the
  dashboard; after a session expiry the user returns to the page they were on.
- Password change and reset clear the in-memory token and end the session,
  matching the backend's refresh-token revocation.
- Reset page reads `uid` + `token` once, then removes them from the address
  bar so the token is not kept in browser history.
- Routes: `/login`, `/register`, `/forgot-password` (public only),
  `/reset-password` (public), `/dashboard`, `/profile`, `/change-password`
  (protected), `/` → `/dashboard`, `*` → 404.
- Dashboard shows the API's placeholder totals with a "Preview data" warning
  and a "Placeholder" badge on every amount, plus a "Coming next" list
  (not implemented, clearly marked "Not available yet").
- No income, expense, budget or savings modules were implemented.
- Backend: one approved fix only. `accounts/emails.py` sends the reset email
  as plain 8-bit text (`ReadableTextEmail`) instead of Django 6's default
  quoted-printable, so the console shows a copyable link. Lines over 998
  characters would fall back to the default encoding. Two tests were added:
  `test_reset_email_link_is_not_encoded_or_wrapped` and
  `test_reset_email_supports_non_ascii_names` (in `ForgotPasswordTests`).
  The API contract, settings and `.env` are unchanged.

---

## 6. All implemented API endpoints

All endpoints are under `/api/v1/`.

| Method | Endpoint | Permission | CSRF | Throttle | Purpose |
|---|---|---|---|---|---|
| GET | `/auth/csrf/` | Public | No | 60/min | Return CSRF token and set CSRF cookie |
| POST | `/auth/register/` | Public | No | 5/hour | Create an account |
| POST | `/auth/login/` | Public | Yes | 5/min | Return access token and set refresh cookie |
| POST | `/auth/refresh/` | Refresh cookie | Yes | 60/min | Rotate refresh token and return new access token |
| POST | `/auth/logout/` | Refresh cookie | Yes | 30/min | Blacklist refresh token and clear cookie |
| GET | `/auth/me/` | Access token | No | Global | Return the current user profile |
| POST | `/auth/change-password/` | Access token | No | 5/hour | Change password using old + new password |
| POST | `/auth/forgot-password/` | Public | No | 5/hour | Send a reset link with a generic response |
| POST | `/auth/reset-password/` | Reset token | No | 10/hour | Set a new password from `uid` + `token` |
| GET | `/dashboard/` | Access token | No | Global | Return profile and placeholder finance totals |

Global default permission is `IsAuthenticated`. Public endpoints explicitly use
`AllowAny`.

### 6.1 Endpoint contracts

#### `GET /api/v1/auth/csrf/`

Response:

```json
{"csrfToken": "<masked-csrf-token>"}
```

Also sets the `csrftoken` cookie. React should use the JSON `csrfToken` value,
because JavaScript at the frontend origin cannot read cookies belonging to the
API origin.

#### `POST /api/v1/auth/register/`

Request:

```json
{
  "email": "user@example.com",
  "first_name": "Optional",
  "last_name": "Optional",
  "password": "<strong-password>",
  "password_confirm": "<strong-password>"
}
```

Response: `201 Created` with `id`, `email`, `first_name`, `last_name`, and
`date_joined`. Passwords are never returned. Registration does not auto-login.

#### `POST /api/v1/auth/login/`

Request:

```json
{"email": "user@example.com", "password": "<password>"}
```

Response:

```json
{
  "access": "<access-token>",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "first_name": "",
    "last_name": "",
    "date_joined": "..."
  }
}
```

The refresh token is **not** in the body. It is set in the
`finsathi_refresh` HttpOnly cookie. Login requires `X-CSRFToken`.

#### `POST /api/v1/auth/refresh/`

No request body. Uses the refresh cookie and requires `X-CSRFToken`.

Response:

```json
{"access": "<new-access-token>"}
```

A new refresh cookie is also set because rotation is enabled. The old refresh
token is blacklisted.

#### `POST /api/v1/auth/logout/`

No request body. Uses the refresh cookie and requires `X-CSRFToken`.

Response:

```json
{"detail": "Logged out successfully."}
```

The refresh token is blacklisted and the cookie is cleared. Logout is idempotent
even if the cookie is missing.

#### `GET /api/v1/auth/me/`

Header:

```http
Authorization: Bearer <access-token>
```

Response: the same user object returned by registration/login. Passwords are
never included.

#### `POST /api/v1/auth/change-password/`

Header: `Authorization: Bearer <access-token>`

Request:

```json
{
  "old_password": "<current-password>",
  "new_password": "<new-password>",
  "new_password_confirm": "<new-password>"
}
```

Response: `{"detail": "Password changed successfully."}`

All refresh tokens are revoked and the current refresh cookie is cleared.

#### `POST /api/v1/auth/forgot-password/`

Request:

```json
{"email": "user@example.com"}
```

Response is always HTTP 200:

```json
{"detail": "If an account with that email exists, a password reset link has been sent."}
```

Unknown and inactive accounts receive the same response but no email.

#### `POST /api/v1/auth/reset-password/`

Request:

```json
{
  "uid": "<uid-from-reset-email>",
  "token": "<token-from-reset-email>",
  "new_password": "<new-password>",
  "new_password_confirm": "<new-password>"
}
```

Response: `{"detail": "Password has been reset successfully."}`

All refresh tokens are revoked and the current refresh cookie is cleared.

#### `GET /api/v1/dashboard/`

Header: `Authorization: Bearer <access-token>`

Response:

```json
{
  "user": {
    "id": 1,
    "email": "user@example.com",
    "first_name": "",
    "last_name": "",
    "date_joined": "..."
  },
  "currency": "NPR",
  "summary": {
    "total_income": 0,
    "total_expenses": 0,
    "balance": 0,
    "monthly_budget": 0,
    "savings_goal": 0
  },
  "note": "Income, expense, budget and savings modules will fill these totals in future phases."
}
```

---

## 7. Authentication and security architecture

### 7.1 Custom user model

- `accounts.User` extends `AbstractUser`.
- `username` is removed.
- `email` is unique and is the login identifier.
- `UserManager` lower-cases the entire email address and hashes passwords.
- The admin login form uses email and password.
- One local superuser exists. Its email and password are stored only in the
  local database and are not recorded here.

### 7.2 JWT configuration

```text
Access token lifetime  : 15 minutes
Refresh token lifetime : 7 days
Rotation               : enabled
Blacklist after rotate : enabled
Auth header type       : Bearer
```

- Access tokens are kept in React memory only.
- Refresh tokens are never returned in JSON.
- Refresh tokens are stored in an HttpOnly cookie.
- Logout and rotation blacklist refresh tokens through SimpleJWT's token
  blacklist app.

### 7.3 Refresh cookie

```text
Name       : finsathi_refresh
HttpOnly   : true
SameSite   : Lax
Path       : /api/v1/auth/
Secure     : true when DEBUG=False, false for local http://
Max-Age    : matches the 7-day refresh lifetime
```

The path restriction means the refresh cookie is sent only to auth endpoints,
not to every API request.

### 7.4 CSRF

- `GET /api/v1/auth/csrf/` returns a masked token and sets `csrftoken`.
- Login, refresh, and logout explicitly enforce CSRF.
- A missing or invalid `X-CSRFToken` header produces HTTP 403.
- The CSRF cookie is readable by JavaScript by design, but React should use the
  JSON `csrfToken` response because the frontend and API run on different ports.
- CSRF is not required for register, forgot-password, or reset-password because
  they do not rely on the refresh cookie. Reset-password is protected by the
  signed reset token instead.

### 7.5 CORS

- Allowed origin: [`http://localhost:5173](http://localhost:5173)` by default, from
  `DJANGO_FRONTEND_URL`.
- Credentials are allowed.
- `X-CSRFToken` is allowed.
- A wildcard origin is not used because credentials are enabled.

### 7.6 Permissions

- Global default: `IsAuthenticated`.
- Public: CSRF, register, login, refresh, logout, forgot-password,
  reset-password.
- Private: me, change-password, dashboard.
- Future endpoints are private by default unless explicitly made public.

### 7.7 Rate limits

```text
Anonymous global : 60/min
Authenticated    : 1000/day
CSRF             : 60/min
Register         : 5/hour
Login            : 5/min
Refresh          : 60/min
Logout           : 30/min
Change password  : 5/hour
Forgot password  : 5/hour
Reset password   : 10/hour
```

### 7.8 Password and reset security

- Django's four password validators run on registration, password change, and
  password reset.
- Forgot-password returns a generic message to prevent email enumeration.
- Reset tokens are signed by Django and expire after 15 minutes.
- A reset token becomes invalid after the password changes, making it
  single-use.
- Tampered, expired, reused, and inactive-user tokens are rejected.
- Password change and reset blacklist every outstanding refresh token.

### 7.9 Pagination

`StandardLimitOffsetPagination` is configured as the global DRF pagination
class:

```text
Default limit : 20
Maximum limit : 100
Query style   : ?limit=20&offset=40
Response shape:
{
  "count": 137,
  "next": "...?limit=20&offset=60",
  "previous": "...?limit=20&offset=20",
  "results": []
}
```

No current endpoint returns a list, so pagination is not visible yet, but every
future income/expense/budget list endpoint inherits it automatically.

### 7.10 Secrets and local data

- `backend/.env` contains local secrets and is ignored by Git.
- `backend/db.sqlite3` is ignored by Git.
- `backend/myenv/` is ignored by Git.
- Only `backend/.env.example` is committed.
- No passwords, secret keys, access tokens, or refresh tokens are stored in this
  document.

---

## 8. Database and migration status

| Item | Status |
|---|---|
| Engine | SQLite |
| File | `backend/db.sqlite3` |
| Git tracking | Untracked/ignored |
| Total users | 1 |
| Superusers | 1 |
| Staff users | 1 |
| Active users | 1 |
| Passwords | Hidden; stored only as Django hashes |
| Admin account | Preserved |
| Database records | Preserved |

Migrations:

```text
accounts
 [X] 0001_initial

token_blacklist
 [X] 0001_initial
 [X] 0002_outstandingtoken_jti_hex
 [X] 0003_auto_20171017_2007
 [X] 0004_auto_20171017_2013
 [X] 0005_remove_outstandingtoken_jti
 [X] 0006_auto_20171017_2113
 [X] 0007_auto_20171017_2214
 [X] 0008_migrate_to_bigautofield
 [X] 0010_fix_migrate_to_bigautofield
 [X] 0011_linearizes_history
 [X] 0012_alter_outstandingtoken_user
 [X] 0013_alter_blacklistedtoken_options_and_more
```

- Django built-in app migrations are applied.
- `python manage.py makemigrations --check --dry-run` reports **no changes**.
- Step 5 did not require a new migration.
- Tests use a separate in-memory database and do not modify the real database.
- Do not delete migrations, flush the database, or change the admin account.

Safe read-only inspection command:

```bash
cd ~/Desktop/FinSathi/backend
source myenv/bin/activate
python manage.py showmigrations accounts token_blacklist
```

SQLite-only count check without printing emails or passwords:

```bash
sqlite3 -readonly ~/Desktop/FinSathi/backend/db.sqlite3 \
  "SELECT COUNT(*), SUM(is_superuser), SUM(is_staff), SUM(is_active) FROM accounts_user;"
```

Expected shape:

```text
1|1|1|1
```

---

## 9. Final automated test results

Command:

```bash
cd ~/Desktop/FinSathi/backend
source myenv/bin/activate
python manage.py test accounts -v 2
```

Result at the end of Step 5 (Step 6 added two email tests, bringing the
total to **53**, all passing):

```text
Found 51 test(s).
Ran 51 tests in 126.935s

OK
System check identified no issues (0 silenced).
```

| Test class | Tests | Result | Area |
|---|---:|---|---|
| `RegistrationTests` | 4 | PASS | Registration, duplicate email, password validation |
| `LoginTests` | 5 | PASS | Login, case-insensitive email, inactive user, throttle |
| `MeTests` | 3 | PASS | Protected profile endpoint |
| `RefreshTests` | 4 | PASS | Missing cookie, rotation, old-token blacklist, tampering |
| `LogoutTests` | 3 | PASS | Blacklisting, idempotent logout, access-token lifetime |
| `ChangePasswordTests` | 7 | PASS | Change password, validators, refresh-token revocation |
| `ForgotPasswordTests` | 7 | PASS | Email delivery, generic response, inactive user, throttle, readable link, non-ASCII names |
| `ResetPasswordTests` | 10 | PASS | Success, expiry, single-use, tampering, inactive user, revocation, throttle |
| `DashboardTests` | 3 | PASS | Authentication and placeholder totals |
| `CsrfProtectionTests` | 3 | PASS | CSRF token, login CSRF, refresh/logout CSRF |
| `CorsTests` | 1 | PASS | React origin preflight |
| `PaginationAndJwtConfigTests` | 3 | PASS | Pagination, JWT settings, password-reset config |
| **Total** | **53** | **ALL PASS** | |

Additional checks:

```text
python manage.py check                      -> no issues
python manage.py makemigrations --check     -> no changes detected
```

The test suite covers JWT rotation, token blacklisting, HttpOnly cookies, CSRF,
CORS, rate limiting, password validators, reset-token expiry, single-use reset
tokens, and refresh-token revocation.

---

### 9.1 Frontend results (Step 6)

```text
npm run lint   -> oxlint: 0 warnings, 0 errors
npm test       -> Test Files 3 passed (3), Tests 28 passed (28)
npm run build  -> built successfully (JS ~297 kB, ~93 kB gzip; CSS ~21 kB)
```

| Test file | Tests | Area |
|---|---:|---|
| `src/api/client.test.js` | 15 | CSRF header, credentials, memory-only token, refresh + retry, single shared refresh, session expiry, CSRF retry, network errors, session restore, error mapping, throttle messages |
| `src/utils/validation.test.js` | 4 | Email, password, confirmation, change-password rules |
| `src/App.test.jsx` | 9 | Route protection, session restore, validation, login/logout, register errors, invalid reset link, 404 |

### 9.2 End-to-end browser verification (Step 6)

(Results below are from the automated browser run; manual results are in
Section 9.3.)

Headless Chrome (Playwright, kept outside the repo) against the real Django
API and the production build. The API server for this check used a **copy**
of `db.sqlite3` and an 8-second access-token lifetime so automatic refresh
could be observed. The real database's SHA-256 hash was identical before and
after (`1|1|1|1` users unchanged).

| Check | Result |
|---|---|
| Anonymous visit to `/dashboard` redirects to `/login` | PASS |
| Registration, then redirect to login with email prefilled | PASS |
| Duplicate email shows field error | PASS |
| Wrong password shows "Invalid email or password." | PASS |
| Login opens dashboard; 5 placeholder amounts labelled | PASS |
| No tokens in `localStorage`/`sessionStorage`; refresh cookie HttpOnly, SameSite=Lax, path `/api/v1/auth/` | PASS |
| Page reload restores the session | PASS |
| Expired access token → 401 → one refresh → request retried → 200 | PASS |
| Change password logs out all sessions; old password rejected; new works | PASS |
| Logout blacklists refresh token; protected routes redirect again | PASS |
| Forgot password shows generic message; console email sent | PASS |
| Reset link: token removed from address bar; reset succeeds | PASS |
| Reset link is single-use | PASS |
| Login with reset password | PASS |
| 404 page | PASS |
| Tablet 820×1180: no horizontal overflow, drawer menu works | PASS |
| Mobile 390×844: dashboard, drawer menu, profile, auth pages fit | PASS |
| Desktop 1440×900: no horizontal overflow | PASS |
| Browser console errors (other than expected 401/400 responses) | 0 |

### 9.3 Manual verification by the developer (13 December 2026)

Both servers were run locally (`runserver` on port 8000 with the real
database, `npm run dev` on port 5173) and the developer tested the app by hand
in the browser. Result reported by the developer: **all successful**.

| Feature tested manually | Result |
|---|---|
| Login | PASS |
| Logout | PASS |
| Profile page | PASS |
| Change password | PASS |
| Forgot password (reset email printed by the console backend) | PASS |
| Reset password using the link copied from the console | PASS |

The reset link was copied directly from the console output (plain one-line
link), confirming the reset-email encoding fix.

---

## 10. Git commit history and working tree status

```text
4ea47fa fix(auth): send password-reset email as readable plain text
2e53a76 docs: record Step 6 frontend completion and verification
92a81c5 feat(frontend): add React authentication and dashboard UI
8bf3860 docs: add complete Claude Code handover report
695a03b docs: record Step 5 completion and commit hash
75fbdb3 feat(auth): add password reset and protected dashboard API
e5efa8f feat(auth): add JWT authentication API with secure cookies
3047080 feat(accounts): add config project and custom email-based user model
ac2eff3 chore(backend): add Django, DRF, JWT, CORS and dotenv dependencies
5d3ec74 chore: initialize repository with gitignore, README and env template
```

- Branch: `main`
- Working tree after the handover commit: **clean**
- No GitHub remote is configured yet.
- No history rewrite, rebase, or force-push has been used.
- The handover documentation commit is the latest commit after this file is
  updated. Confirm with:

```bash
cd ~/Desktop/FinSathi
git status --short
git log --oneline -7
```

---

### 10.1 Submission-readiness audit (13 December 2026)

Checked before preparing the GitHub submission:

| Check | Result |
|---|---|
| Paths ever committed (all history) matching `.env`, `*.sqlite3`, logs, `myenv/`, `venv/`, `node_modules/`, `dist/`, `__pycache__`, keys | Only `backend/.env.example` and `frontend/.env.example` (safe templates) |
| Real `DJANGO_SECRET_KEY` from `backend/.env` anywhere in history | Not found |
| Other `.env` values in history | Only non-secret defaults that are identical to `.env.example` |
| JWT access/refresh tokens, reset tokens, API keys in history | None found |
| Superuser email in history | Not found |
| Passwords in history | Only obvious test fixtures in `accounts/tests.py` and frontend tests |
| `git check-ignore` for `backend/.env`, `backend/db.sqlite3`, `backend/myenv/`, `frontend/node_modules/`, `frontend/dist/`, `frontend/.env.local`, `*.log`, `__pycache__/`, `.DS_Store` | All ignored |
| Server logs | Kept outside the repository; none tracked |
| Git remote | **None configured** (`git remote -v` is empty) |
| Branch | `main` only; history linear, never rewritten |

Note: commits are authored with the developer's personal email address,
which becomes visible on GitHub once pushed. This is normal for Git; GitHub
also offers a private "noreply" address for future commits if preferred.

## 11. Known limitations and pending security improvements

### Known limitations

1. **Access-token grace period:** after a password change or reset, all refresh
   tokens are revoked, but an already-issued access token remains valid until
   its 15-minute expiry.
2. **Local email only:** the console email backend prints reset links in the
   terminal. It does not send real email.
3. **SQLite locally:** SQLite is suitable for development but not the intended
   production database.
4. **Per-process throttling:** Django's default local-memory cache stores
   throttle counters. Counters reset when the server restarts and are not shared
   across multiple server processes. Production should use a shared cache such
   as Redis.
5. **No email verification:** registration does not verify that the user owns
   the email address.
6. **No MFA:** there is no multi-factor authentication.
7. **No immediate access-token revocation:** there is no token-version field or
   per-request revocation check.
8. **No reset-link inventory:** requesting multiple reset emails can create
   multiple valid links until one is used or each expires after 15 minutes.
9. **Fixed in Step 6 (approved):** reset emails used to be quoted-printable
   encoded by Django 6, which broke the link printed in the console
   (`=3D`, wrapped token). `accounts/emails.py` now sends them as plain 8-bit
   text (`ReadableTextEmail`), so the console shows a copyable one-line link.
10. **No API documentation:** OpenAPI/Swagger documentation is deferred.
11. **No production hardening yet:** HTTPS, HSTS, SSL redirect, secure cookies,
    SMTP, and deployment settings still need configuration.
12. **No GitHub remote:** the repository currently exists only locally. A
    remote will be added and pushed only after the developer approves.
13. **Minor note:** `UPDATE_LAST_LOGIN` is set, but the custom login view does
    not use SimpleJWT's token-obtain serializer, so API login does not update
    `last_login`. Authorization does not depend on this field.
14. **Multi-tab refresh race:** the single-flight refresh protects requests
    inside one tab. Two tabs refreshing at the same instant can race on the
    rotated cookie; the losing tab is signed out and must log in again.
15. **Session check on every load:** a first-time visitor's browser shows one
    expected `401` for `/auth/refresh/` in the network tab.
16. **Profile is read-only:** there is no backend endpoint to edit profile
    details yet.
17. **No cross-browser matrix yet:** automated E2E ran in Chrome only; Safari
    and Firefox should be checked manually.

### Recommended future security improvements

- Add a token version or `last_password_change` check so access tokens can be
  invalidated immediately after a password change/reset.
- Use Redis or another shared cache for throttling in production.
- Add email verification during registration.
- Add optional MFA.
- Use a production SMTP provider.
- Enable HTTPS, HSTS, SSL redirect, and secure cookies in production.
- Add API documentation.
- Add refresh-token/session management so users can view and revoke devices.
- Consider a password-breach check.

---

## 12. Teacher/course requirements and current status

| Requirement | Status |
|---|---|
| Separate `backend/` and `frontend/` directories | Complete |
| Django + Django REST Framework backend | Complete |
| React + Vite frontend | Complete (Step 6) |
| SQLite locally | Complete |
| PostgreSQL for future production | Pending future phase |
| Custom User model with email login | Complete |
| JWT authentication with SimpleJWT | Complete |
| Short-lived access token | Complete (15 minutes) |
| Long-lived refresh token | Complete (7 days) |
| Refresh token in HttpOnly cookie | Complete |
| Access token in React memory, never `localStorage` | Complete (verified in browser) |
| Logout blacklists refresh token | Complete |
| Refresh-token rotation | Complete |
| Token blacklisting | Complete |
| CSRF protection | Complete |
| Secure cookies in production | Configured through `not DEBUG` |
| CORS for React origin | Complete |
| Django password validators | Complete |
| Rate limiting | Complete |
| Forgot/reset password | Complete |
| Protected dashboard | Complete |
| **LimitOffsetPagination** | **Complete: default 20, maximum 100** |
| Automated tests | Complete: 53 backend + 28 frontend passing; 19/19 E2E |
| Beginner-friendly explanations | Maintained in code and docs |
| Do not modify other projects | Preserved |
| Approval before next development step | Required |

### LimitOffsetPagination details

The teacher requires `LimitOffsetPagination` as the project pagination style.

```python
# backend/accounts/pagination.py
class StandardLimitOffsetPagination(LimitOffsetPagination):
    default_limit = 20
    max_limit = 100
```

```python
# backend/config/settings.py
REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "accounts.pagination.StandardLimitOffsetPagination",
    "PAGE_SIZE": 20,
    # ...
}
```

Example:

```text
GET /api/v1/transactions/?limit=20&offset=40
```

Do not replace this with `PageNumberPagination` or remove the global setting.

---

## 13. Exact commands to run the backend and tests

### Activate the virtual environment

```bash
cd ~/Desktop/FinSathi/backend
source myenv/bin/activate
```

The prompt should show `(myenv)`.

### Run Django checks

```bash
python manage.py check
```

Expected:

```text
System check identified no issues (0 silenced).
```

### Confirm no missing migrations

```bash
python manage.py makemigrations --check --dry-run
```

Expected:

```text
No changes detected
```

### Run all automated tests

```bash
python manage.py test accounts -v 2
```

Expected (after Step 6):

```text
Ran 53 tests
OK
```

### Show migration status

```bash
python manage.py showmigrations accounts token_blacklist
```

### Run the development server

```bash
python manage.py runserver
```

- API: `//127.0.0.1:8000http:/`
- Admin: `http://127.0.0.1:8000/admin/`
- For React cookie compatibility, the frontend can also use
  `http://localhost:8000/api/v1`.

If port 8000 is already in use, stop the old server first.

### Stop the development server

If started in a terminal, press `Ctrl+C`.

If it was started in the background:

```bash
pkill -f "manage.py runserver 127.0.0.1:8000"
```

### Test the forgot-password email locally

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/forgot-password/ \
  -H "Content-Type: application/json" \
  -d '{"email":"your-registered-email@example.com"}'
```

The reset link is printed in the server terminal by the console email backend.
Do not commit or share real reset links.

### Inspect the superuser safely

This prints the email but never the password:

```bash
python manage.py shell -c \
  "from accounts.models import User; print(list(User.objects.filter(is_superuser=True).values_list('email', flat=True)))"
```

Do not create a duplicate superuser unless the user explicitly asks.

### Deactivate the virtual environment

```bash
deactivate
```

---

## 14. React + Vite frontend (Step 6 — completed)

**Status: implemented.** The plan below was followed; Section 5 "Step 6
details" records what was actually built, including additions (Profile page,
404 page, `PublicOnlyRoute`, token stripped from the reset URL).

### Run the frontend

```bash
cd ~/Desktop/FinSathi/frontend
npm install                      # first time only
cp .env.example .env.local       # first time only
npm run dev                      # http://localhost:5173
```

Run the backend in a second terminal (`python manage.py runserver`) and open
`http://localhost:5173` (not `127.0.0.1`).

Frontend checks:

```bash
npm run lint
npm test
npm run build
```

The original plan is kept below for reference.

### 14.1 Scaffold the frontend

From the project root:

```bash
cd ~/Desktop/FinSathi
npm create vite@latest frontend -- --template react
cd frontend
npm install
npm install react-router-dom
```

Use JavaScript and plain CSS unless the user requests otherwise.

### 14.2 Configure the API base URL

Create `frontend/.env.example`:

```text
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

Create a local `frontend/.env.local` with the same value. It is ignored by the
root `.env.*` rule.

**Important cookie/origin rule:** open the frontend at
`http://localhost:5173` and use the API at `http://localhost:8000/api/v1` so the
refresh cookie is treated as same-site under `SameSite=Lax`. Do not mix
`localhost` and `127.0.0.1` for the frontend and API.

### 14.3 Recommended frontend structure

```text
frontend/
├── .env.example
├── index.html
├── package.json
├── vite.config.js
└── src/
    ├── main.jsx
    ├── App.jsx
    ├── api/
    │   └── client.js
    ├── auth/
    │   ├── AuthContext.jsx
    │   └── ProtectedRoute.jsx
    ├── components/
    │   ├── FormField.jsx
    │   └── FormError.jsx
    ├── pages/
    │   ├── LoginPage.jsx
    │   ├── RegisterPage.jsx
    │   ├── ForgotPasswordPage.jsx
    │   ├── ResetPasswordPage.jsx
    │   ├── ChangePasswordPage.jsx
    │   └── DashboardPage.jsx
    └── styles.css
```

### 14.4 API client requirements

Create one API module that owns all authentication behavior.

- Keep `accessToken` in a module-level variable or React memory.
- Never use `localStorage` or `sessionStorage` for access or refresh tokens.
- Always send `credentials: "include"` to the API.
- Send `Authorization: Bearer <access-token>` on private calls.
- Fetch a CSRF token from `/auth/csrf/` and store the returned JSON
  `csrfToken` in memory.
- Send that value in the `X-CSRFToken` header for login, refresh, and logout.
- Do not try to read the `finsathi_refresh` cookie; it is HttpOnly.
- Do not send the refresh token in a JSON body.

Suggested functions:

```text
getCsrfToken()
login(email, password)
register(payload)
refreshAccessToken()
logout()
getMe()
getDashboard()
changePassword(payload)
forgotPassword(email)
resetPassword(payload)
```

### 14.5 Token refresh behavior

- On app start, try `POST /auth/refresh/` once to restore the session.
- If it succeeds, load the current user and dashboard.
- If it returns 401, treat the visitor as logged out.
- On a protected request returning 401, try refresh **once**, then retry the
  original request.
- Use a single shared refresh promise so multiple simultaneous 401 responses do
  not trigger multiple refresh requests.
- If refresh fails, clear the access token and redirect to `/login`.

### 14.6 Auth context

Create an `AuthProvider` that exposes:

```text
user
accessToken
isLoading
login()
logout()
register()
refreshUser()
```

Use a `useAuth()` hook in pages. Keep the access token in React state/memory
only.

### 14.7 Routes

Use React Router:

```text
/login              Public login page
/register           Public registration page
/forgot-password    Public forgot-password page
/reset-password     Public reset page; read uid + token from the query string
/change-password    Protected change-password page
/dashboard          Protected dashboard page
```

Use a `ProtectedRoute` component that redirects unauthenticated users to
`/login`.

### 14.8 Pages and forms

- **Login:** email and password; show the generic 401 message; link to register
  and forgot password.
- **Register:** email, optional first/last name, password, password confirm;
  map DRF field errors to the matching form fields.
- **Forgot password:** email field; always show the generic success message;
  display 429 rate-limit errors clearly.
- **Reset password:** read `uid` and `token` with `URLSearchParams`; new password
  and confirmation; on success redirect to login.
- **Change password:** old password, new password, confirmation; on success
  explain that all devices were logged out and redirect to login.
- **Dashboard:** call `/dashboard/` with the access token; show the user profile
  and placeholder totals; provide logout and change-password links.

### 14.9 Error handling

- Map DRF validation errors (`field: ["message"]`) to form fields.
- Handle 401, 403 (CSRF), 429, and network errors separately.
- On a 403 CSRF error, fetch a fresh CSRF token and retry once.
- Show a friendly message for 429 rate limits.
- Do not expose raw server errors to users.

### 14.10 Styling

Use plain CSS as planned:

- A small design system with CSS variables.
- Responsive card-based forms.
- Clear focus states and accessible labels.
- No heavy UI framework unless the user approves one.

### 14.11 Manual frontend test checklist

1. Register a new account.
2. Log in and confirm the dashboard loads.
3. Reload the page and confirm the session is restored through the refresh
   cookie.
4. Confirm the access token is not in `localStorage` or `sessionStorage`.
5. Log out and confirm refresh fails afterward.
6. Request a password reset and copy the console link.
7. Reset the password and log in with the new password.
8. Confirm the old password fails.
9. Change the password and confirm other sessions can no longer refresh.
10. Confirm protected routes redirect to login when logged out.
11. Confirm the API remains at `/api/v1/` and pagination remains limit/offset.

### 14.12 Build and commit

```bash
cd ~/Desktop/FinSathi/frontend
npm run build
```

Commit the frontend separately:

```text
feat(frontend): add React authentication and dashboard UI
```

Do not commit `node_modules/`, `frontend/dist/`, or `frontend/.env.local`.

---

## 15. Important instructions for Claude Code

Read these before changing anything.

1. **Read this file and `README.md` first.**
2. **Inspect before editing:** run `git status`, `git log`, and the backend
   checks. Do not assume files are missing.
3. **Do not rebuild the backend.** Phase 1 authentication is complete. Reuse the
   existing models, serializers, views, URLs, cookies, CSRF helper, throttles,
   pagination, and tests.
4. **Do not duplicate endpoints or auth logic.** The API contract in Section 6
   is final unless the user explicitly requests a change.
5. **Only add frontend code under `frontend/` for Step 6.** Do not move or
   restructure the backend.
6. **Preserve the security architecture:**
   - Access token in React memory only.
   - Refresh token only in the HttpOnly cookie.
   - `X-CSRFToken` on login, refresh, and logout.
   - `credentials: "include"`.
   - No secrets in Git or documentation.
7. **Preserve the API contract:**
   - `/api/v1/` version prefix.
   - Cookie name `finsathi_refresh`.
   - Cookie path `/api/v1/auth/`.
   - `LimitOffsetPagination` with default 20 and maximum 100.
   - Existing JWT lifetimes and throttle rates.
8. **Do not modify** `backend/.env`, `backend/db.sqlite3`, `backend/myenv/`, the
   superuser, or the admin password.
9. **Do not run** `flush`, `migrate --fake`, destructive database commands, or
   delete migrations.
10. **If you change any backend code**, run the full 51-test suite and report
    PASS/FAIL. Do not change working backend behavior without tests.
11. **Use plain CSS** and beginner-friendly code. Avoid unnecessary
    dependencies.
12. **Do not touch FIRE Nepal, `mydjango`, `myproject`, or any project outside
    FinSathi.**
13. **Step 6 is complete. Do not start Step 7 until the user has manually
    verified Step 6 and explicitly approves Step 7.**
14. **Stop any development server you start** when finished, or leave only one
    clearly documented server running.
15. **Commit logical changes** with clear messages. Do not rewrite Git history.
16. **Keep this document updated** when a major milestone is completed.

---

## 16. Handover checklist

- [x] Backend Phase 1 authentication complete
- [x] 51 automated tests passing at the end of Step 5 (53 after Step 6)
- [x] Forgot/reset password implemented
- [x] Protected dashboard implemented
- [x] Refresh-token revocation implemented
- [x] JWT rotation and blacklisting preserved
- [x] HttpOnly cookie preserved
- [x] CSRF protection preserved
- [x] CORS preserved
- [x] LimitOffsetPagination preserved
- [x] Superuser and database records preserved
- [x] Virtual environment preserved
- [x] Git history preserved
- [x] Handover documentation written
- [x] Development server stopped safely
- [x] Final Git status verified clean
- [x] Step 6 React frontend — complete (lint clean, 28 tests, build, 19/19 E2E)
- [x] Backend passes all 53 tests after Step 6 (51 original + 2 for the reset-email fix)
- [x] Real database unchanged during Step 6 verification
- [x] Manual verification of Step 6 by the developer — passed
- [x] Repository audited for secrets and ignored files (Section 10.1)
- [x] README contains setup instructions and full API documentation
- [ ] Push to GitHub — **waiting for approval** (no remote configured)
- [ ] Step 7 — **not started; waiting for approval**
- [x] Figma → React implementation — **implemented and verified 15 Dec 2026, awaiting developer review (see Section 17)**

---

## 17. Figma design → React implementation (VERIFIED 15 Dec 2026 — awaiting developer review)

**Status: implemented (14 Dec) and verified (15 Dec). All changes are still
uncommitted in the working tree on `main` (HEAD `eb5e64e`). Nothing committed,
pushed or deployed. Waiting for the developer's manual review and approval.**

Approved by the developer on 14 Dec 2026: implement the finalized Figma design
("FinSathi — Product Design System",
https://www.figma.com/design/SSvPPqeb8INj4xNYTflTh4) in the existing React app.
Backend, database, auth security and API contracts are unchanged. Step 7 is
**not** started.

### 17.1 Completed work

Figma (before implementation, approved by the developer):
- One "Color" variable collection with Light + Dark modes; all 7 design-review
  items fixed; contrast audit 0 failures (1,260 text layers); 10 review PNGs in
  `~/Desktop/FinSathi-Design-Review/` (outside Git).
- New tokens: `sidebar/text-brand`, `sidebar/badge-text`, `sidebar/glow`, `text/accent`.

React (frontend only):
- **Design tokens** — `src/styles/base.css` rewritten: every Figma colour token
  for Light and Dark (`:root[data-theme='dark']`), Figma text styles as
  `.t-*` classes, Dimension tokens, Elevation/Focus effects.
- **Fonts** — self-hosted npm packages `@fontsource-variable/inter`,
  `@fontsource-variable/fraunces`, `@fontsource/jetbrains-mono` (added to
  `package.json`; `npm install` reported 0 vulnerabilities). No third-party
  font requests.
- **Light/Dark mode** — `src/theme/theme.js` (`useTheme`) +
  `src/components/ThemeToggle.jsx`; inline script in `index.html` applies the
  theme before first paint. Follows the OS setting; only an explicit toggle is
  saved (`localStorage` key `finsathi-theme` — a display preference, no
  account data or tokens).
- **Components restyled/added** — Button, icon button, Badge (7 tones + dot +
  sidebar tone), Alert, FormField (+ `showStrength`), new
  `PasswordStrength.jsx` + `utils/passwordStrength.js` (visual guide only;
  Django validators stay authoritative), StatCard, Logo, PageHeader (theme
  toggle on every app page), new `Ridge.jsx` motif, new icons (bell, moon, sun).
- **Layouts** — `AuthLayout` (ink brand panel, glow, ridge, demo-labelled
  teaser; tablet/mobile: logo, card, ridge, footer). `AppLayout` (264px ink
  sidebar ≥1024px with marigold active indicator and undimmed "Soon" badges;
  tablet/mobile 64px app bar + 296px drawer, 56% scrim, dark close button,
  Escape closes, focus moves to close button and back).
- **Pages** — Login, Register, Forgot password (+ "Check your inbox" with a
  working Resend), Reset password (+ invalid-link state), Dashboard, Profile,
  Change password (+ Cancel, tips card), 404 — all rebuilt to the Figma layouts.
- **Real vs demo data** — Dashboard totals (balance, income, expenses, budget,
  savings goal) come only from `GET /dashboard/` and are badged
  "Placeholder". Cash-flow chart, transactions, spending donut and budgets
  have no API yet, so they show the Figma sample values from
  `src/pages/dashboardSamples.js`, each card badged **"Demo data"** with
  "sample data" subtitles. Unavailable features (Income, Expenses, Budgets,
  Savings goals, Notifications) are labelled "Soon"/"coming soon" and are not links.
- **Copy kept truthful to the backend** — reset links "expire in 15 minutes"
  (`PASSWORD_RESET_TIMEOUT`), password rules = 8+ chars (Figma said "1 hour"
  and "12+"; the backend values were used).
- **Tests updated** (`src/App.test.jsx`) to the Figma copy: button "Sign in"
  (was "Log in"), heading "Welcome back, Asha" (was "Welcome, Asha"), 404
  link "Go to sign in". **3 new tests**: real totals + all samples labelled
  "Demo data"; theme toggle switches `data-theme` and saves the choice;
  mobile menu opens and closes with Escape.
- Lint: the 3 oxlint warnings found were fixed (donut offsets precomputed,
  strength scoring moved to a util, route-change effect removed).

### 17.2 Verification results (15 Dec 2026)

**iCloud blocker resolved.** 9,951 files were "dataless" (offloaded).
`brctl download` did not start the download, so files were materialised by
reading them: project source first (102 files, 47 s), `backend/myenv` in place
(not recreated, per the do-not-modify rule), and `frontend/node_modules` was
reinstalled from the existing lock file with `npm ci` (10 s, 0 vulnerabilities).
`db.sqlite3` and `.env` were only downloaded, never modified.

Automated checks (final run, after all fixes):

| Check | Result |
|---|---|
| `npm run lint` (oxlint) | exit 0, no warnings |
| `npm test` (Vitest) | **31 / 31 passed** (3 files), stable across 3 consecutive runs |
| `npm run build` | exit 0 — JS 316.2 kB (97.8 kB gzip), CSS 58.9 kB (21.5 kB gzip) |
| `python manage.py check` | no issues |
| `python manage.py test accounts` | **53 / 53 passed** (OK, 122 s) — backend code unchanged |
| `makemigrations --check --dry-run` | No changes detected |
| axe-core accessibility audit (WCAG 2.0/2.1 A + AA + best practice), 8 pages × Light/Dark × 1440/390 px | **0 violations** |

End-to-end browser checks against the **real** local backend (Playwright driving
the installed Chrome, scripts kept outside the repo), using throwaway accounts
`qa-e2e-…@example.com` — the admin account was never used:

| Flow | Result |
|---|---|
| Protected routes `/dashboard`, `/profile`, `/change-password` while signed out → `/login` | PASS |
| Register (strength meter shown) → redirected to sign in with "Please sign in" | PASS |
| Register with an existing email → field error, stays on page | PASS |
| Login → dashboard "Welcome back, QA" | PASS |
| Dashboard API: `GET /dashboard/ 200`; 4 stat values + hero from API (NPR 0); 5 "Placeholder" + 4 "Demo data" badges | PASS |
| Session restore on reload: `POST /auth/refresh/ 200` → `GET /auth/me/ 200` | PASS |
| Expired access token: forced `401` → `POST /auth/refresh/ 200` → retried `GET /dashboard/ 200`, user stays signed in | PASS |
| Profile shows the real name/email from `GET /auth/me/` | PASS |
| Light/Dark toggle switches `data-theme` and survives reload | PASS |
| Mobile (390 px) drawer: opens, Escape closes, focus returns to "Open menu", navigating closes it | PASS |
| Change password: wrong current password rejected; success signs out everywhere → `/login`; old password fails; new password works | PASS |
| Logout → `/login`; after reload `/dashboard` still redirects (refresh cookie revoked) | PASS |
| Forgot password: "Check your inbox"; same neutral message for an unknown email; link printed in Django console | PASS |
| Reset link: token removed from the address bar; new password accepted → sign in with success message | PASS |
| Reusing the same reset link → "Reset link not valid" | PASS |
| Sign in with the reset password, then log out | PASS |
| 404 page; no JavaScript errors during any run | PASS |

Visual comparison with the Figma review exports (desktop 1440, tablet 834,
mobile 390; Light + Dark) — fixes made on 15 Dec:

1. **Buttons with icons wrapped** the icon onto a second line (Sign in, Create
   account, Send reset link, Update password, Refresh). `.btn > span` is now an
   inline flex row (`components.css`).
2. **Mobile dashboard scrolled sideways by 438 px** — the `.page` grid column
   grew to the stat-card scroller's width. Fixed with
   `grid-template-columns: minmax(0, 1fr)` (`pages.css`).
3. Mobile stat-card scroller snapped to the screen edge instead of the page
   margin — added `scroll-padding-inline`.
4. Mobile spending donut: "NPR 92,340" overflowed the ring — smaller centre text
   on mobile, as in the Figma mobile frame.
5. Cash-flow month label showed "Sept" (en-GB); now 3 letters like Figma ("Sep")
   (`utils/format.js`).
6. Auth brand-panel glow and dashboard hero glow repositioned/enlarged to match
   the Figma glow (top-centre, broad).
7. Mobile/tablet auth ridge motif was nearly invisible (opacity 0.22 → 0.6).
8. Account-security card: "Change password" now sits under the checklist
   (Figma) instead of being pushed to the card bottom.
9. Accessibility: the mobile stat-card scroller is now keyboard-focusable
   (`role="region"`, `aria-label="Summary cards"`, `tabIndex=0`, focus ring).
10. Test fix: "restores the session" asserted the 5 "Placeholder" badges as
    soon as the first one appeared (race with loading skeletons). It now waits
    for the same assertion (`waitFor`) — the expectation itself is unchanged.

All 7 corrected Figma review items are present in the build (sidebar "Soon"
badges undimmed with marigold text, accent-badge and teaser contrast tokens,
hero glow pinned to `sidebar/glow` in dark mode, "Last 7 entries" subtitle,
56% drawer scrim, hero figures spacing).

Intentional differences from Figma (kept on purpose):
- Real API values (NPR 0, "Placeholder") instead of Figma's sample totals;
  Figma's alert text is replaced by the truthful "Preview data" alert.
- Copy follows the backend: reset links expire in 15 minutes, passwords need
  8+ characters (Figma said 1 hour / 12+).
- Mobile page header keeps the theme toggle, notifications and Refresh
  buttons (the Figma mobile frame omits them) so theme and refresh stay usable.

### 17.3 Remaining issues

1. **iCloud keeps evicting files — caused a blank screen on 15 Dec.**
   Confirmed root cause: iCloud "Optimise Mac Storage" is on
   (`defaults read com.apple.bird` → `optimize-storage = 1`). It offloaded
   unchanged source files (e.g. `src/components/Spinner.jsx`); Vite's watcher
   treated the eviction as an edit, re-read the file while it was still
   offloaded, and served it as an **empty module**. `Button` imports `Spinner`,
   so the app crashed before React rendered (`Spinner.jsx doesn't provide an
   export named 'default'`) → blank page. Fixed by re-downloading all files,
   `npm ci`, and restarting Vite; then verified in Chrome and Firefox (6/6
   reloads of `/login` and `/dashboard` each, no errors). It will recur until
   the folder is kept downloaded (Finder → right-click `FinSathi` → "Keep
   Downloaded", or turn off Optimise Mac Storage) — developer's choice.
   Earlier note: minutes after verification, ~300
   `node_modules` files were offloaded again. It did not break the final runs,
   but it can make servers/tests hang later. Check with
   `find backend frontend -flags +dataless | wc -l`; fix by reading the files or
   `npm ci`. A permanent fix (moving the project out of the iCloud-synced
   Desktop, or excluding the dependency folders) needs the developer's approval.
2. Mobile stat-card page-indicator dots from Figma are not implemented.
3. The auth brand-panel teaser ("NPR 56,160 ▲ 12.4%") is Figma demo content,
   labelled "Demo data" — confirm the developer wants to keep it.
4. Two throwaway test accounts were created in the local database
   (`qa-e2e-1797334767681@example.com`, `qa-e2e-1797335260391@example.com`).
   Admin account untouched (1 superuser, 4 users total). They can be deleted on
   request.

### 17.4 Next steps

1. Developer reviews http://localhost:5173 (both servers left running).
2. On approval: commit the frontend changes (no push without approval).
3. Optional, on request: page dots, delete the QA accounts, fix iCloud syncing.
4. Do not start Step 7 until the developer approves.

---

## 18. Premium UI/UX refinement (15 Dec 2026 — awaiting developer review)

Approved by the developer after manual review: refine the existing React
frontend directly (no new Figma file, no rebuild). Fonts (Fraunces / Inter /
JetBrains Mono), logo, teal palette, navy sidebar and both themes are
unchanged. Backend, database, API contracts and auth security untouched.
Nothing committed, pushed or deployed. Step 7 not started.

### 18.1 Changes

Dashboard (`DashboardPage.jsx`, `StatCard.jsx`, `pages.css`, `components.css`):
- Page ~16% shorter at 1440px (1828 → 1534px). Section gaps 24 → 20px, card
  padding 20/24px, tighter card headers and footers.
- The large "Preview data" alert is now a one-line notice (`role="note"`,
  marigold edge). It still says all amounts are placeholders and that
  “Demo data” cards are samples.
- Net balance card: no fixed 352px height; 40px amount; Income / Expenses /
  Saved in an even 3-column row.
- Summary cards: icon + label on one line, 26px amount, caption and the
  "Placeholder" badge on one row — all four cards the same height.
- One amount hierarchy everywhere: hero 40px → summary 26px → list 14px
  semibold → captions 12px.
- Cash flow: latest month's sample income/expenses shown as the legend,
  unit in the subtitle ("NPR (L = lakh)"), axis ticks aligned to gridlines.
- Recent transactions: compact 44px rows, row hover, quieter column headers.
- Spending: smaller donut, legend shows sample amount + share (amounts hidden
  on half-width cards). "Budgets" → "Budget overview" with amount and % on
  one line. Coming soon is now a 2×2 tile grid.
- Mobile: summary cards keep the swipe row and now have **page dots**
  (24px targets, `aria-current`, tap to jump, follow the scroll position).

Header (`PageHeader.jsx`): title uses the existing H1 style (30px) instead of
36px; greeting, date, theme switch, notifications and Refresh vertically
centred. The name still comes from the API.

Sidebar (`AppLayout.jsx`, `layouts.css`): 264 → 248px; 40px items (44px in
the mobile drawer); subtle hover; active item = tinted background, teal icon
and marigold bar; "Soon" items unchanged; account card now holds the user
and the Log out button together.

Profile (`ProfilePage.jsx`): identity card with Status / Member since /
Account ID; "Personal information" (read only) and "Security" cards side by
side; Change password and Log out unchanged in behaviour. No profile editing.

Sign-in screens (`AuthLayout.jsx`): the sample "NPR 56,160" card is removed.
The brand panel now shows three true benefits (secure by design, made for
Nepal, planning features coming soon) and three short points (free to use,
no bank details needed, never asks for your bank PIN). Forms and validation
unchanged.

Tests (`App.test.jsx`): 2 new tests — page dots mark the selected card;
sign-in shows the benefits and no sample balance.

### 18.2 Verification (final runs)

| Check | Result |
|---|---|
| `npm run lint` | exit 0 |
| `npm test` | **33 / 33 passed** (31 existing + 2 new) |
| `npm run build` | exit 0 — JS 318.5 kB (98.3 kB gzip), CSS 64.0 kB (22.2 kB gzip) |
| Django `manage.py test accounts` | **53 / 53 passed**; `makemigrations --check`: no changes |
| End-to-end, real backend (register, login, dashboard API, session restore, token refresh, profile, theme, mobile drawer, change password, logout, forgot/reset, 404) | **23 / 23 PASS**, no JS errors |
| Page dots in a real browser (swipe, tap, arrow keys) | follow the visible card; no page overflow |
| axe-core (8 pages × Light/Dark × 1440/390) | **0 violations** |
| Overflow check (1440 / 834 / 390, both themes) | none |

### 18.3 Remaining issues

1. iCloud "Optimise Mac Storage" still offloads files (232 library files
   again during this session; source files were not affected). Permanent fix
   needs the developer: Finder → right-click `FinSathi` → "Keep Downloaded",
   or turn off Optimise Mac Storage.
2. Test accounts in the local DB: `qa-e2e-1797334767681@example.com`,
   `qa-e2e-1797335260391@example.com`, `qa-e2e-1797339771094@example.com`
   (not deleted, as instructed).
3. Back-to-back browser runs can hit the backend's 60/min rate limit on
   `/auth/csrf/` and `/auth/refresh/` (HTTP 429). This is the throttle working
   as designed, not a UI fault.

---

## 19. Step 7 — Django Custom Management Commands & Backend Automation (19 Dec 2026 — awaiting developer review)

Six custom `manage.py` commands, built with the standard Django pattern:
a `Command(BaseCommand)` class with `help`, `add_arguments()` and `handle()`.
Output uses `self.stdout` / `self.style`, and failures raise `CommandError`
(exit code 1). Business logic lives in small modules so tests can call it
directly. No new packages were installed.

### 19.1 Files

New:

| File | Purpose |
|---|---|
| `backend/core/apps.py`, `core/safety.py`, `core/files.py`, `core/backup.py` | New `core` app (no models): development-only guard, private-file helpers + ownership detection, SQLite backup service |
| `backend/core/management/commands/check_system.py`, `backup_database.py` | Health report and backups |
| `backend/core/tests.py` | Backup, guard, ownership-detection and check_system tests |
| `backend/labs/apps.py`, `labs/models.py`, `labs/migrations/0001_initial.py` | New `labs` app with the isolated `RaceDemoWallet` model |
| `backend/labs/services.py`, `labs/management/commands/race_demo.py`, `labs/tests.py` | Race condition demo and tests |
| `backend/accounts/demo.py` | How demo accounts are identified |
| `backend/accounts/management/commands/seed_demo_data.py`, `user_report.py`, `cleanup_tokens.py` | Account commands |
| `backend/accounts/test_commands.py` | Account command tests (existing `tests.py` untouched) |

Modified: `backend/config/settings.py` (added `core` and `labs` to
`INSTALLED_APPS`, plus `FINSATHI_ENABLE_DEV_COMMANDS`), `backend/.env.example`
(`DJANGO_ENABLE_DEV_COMMANDS=False`), `.gitignore` (`backend/backups/`,
`backend/reports/`), `README.md`, this file.

### 19.2 Commands

| Command | Arguments | Notes |
|---|---|---|
| `check_system` | `--deploy`, `--fail-level {warning,error}`, `--database` | Read-only. Runs Django's checks via `checks.run_checks()`, DB connection, `PRAGMA quick_check`, pending migrations, secret strength (value never printed), JWT rotation/blacklist, CORS, email backend, dev-command flag. |
| `backup_database` | `--output-dir`, `--keep N`, `--database` | SQLite online backup API (safe while `runserver` runs). Source opened read-only. Unique timestamped name (project `TIME_ZONE`, Asia/Kathmandu), created with `O_EXCL` so nothing is ever overwritten. `PRAGMA integrity_check` runs on the copy; a failed copy is deleted. `--keep` prunes only `finsathi-YYYYmmdd-HHMMSS.sqlite3` files and is off by default. Refuses PostgreSQL (use `pg_dump`) and in-memory DBs. |
| `user_report` | `--days`, `--format {table,json,csv}`, `--limit`, `--show-emails`, `--output` | Read-only aggregates. Emails masked by default (`r***@example.com`). Never reads password hashes or token values. Counts *unexpired, non-blacklisted refresh tokens*, labelled as an upper bound rather than active sessions. CSV cells starting with `= + - @ TAB CR` are prefixed with `'`. `--output` writes a new `0600` file and refuses to overwrite. |
| `cleanup_tokens` | `--dry-run`, `--noinput` | Same rows as SimpleJWT's `flushexpiredtokens` (`expires_at <= now`), plus counts, dry run and a `yes` confirmation. Expired tokens are useless, so nobody is logged out; revoked-but-unexpired tokens stay blacklisted. |
| `seed_demo_data` | `--count 1-50`, `--reset`, `--noinput` | **Development only.** Creates `demo-user-NN@demo.finsathi.test` (reserved `.test` TLD). Idempotent. The password comes from a hidden `getpass` prompt (or `FINSATHI_DEMO_PASSWORD` with `--noinput`), is validated by Django's password validators, and is never printed or passed as an argument. `--reset` deletes only pattern-matching accounts that are neither staff nor superuser, and their tokens, after confirmation. Refuses if a staff account owns a demo address. |
| `race_demo` | `--mode {unsafe,atomic,lock}`, `--workers 2-20`, `--rounds 1-100`, `--amount`, `--barrier-timeout`, `--join-timeout`, `--keep` | **Development only.** Real threads, each with its own DB connection, deposit into one `RaceDemoWallet` row tagged by a fresh `run_id`, deleted afterwards. Never touches users or financial data. |

**Development-only guard (`core/safety.py`).** `DEBUG` alone is not trusted.
These commands need `DEBUG=True` **and** `DJANGO_ENABLE_DEV_COMMANDS=true`
**and** a local database (a SQLite file, or PostgreSQL on localhost). The flag
is off by default and is not set in `backend/.env`, so to use these commands
add `DJANGO_ENABLE_DEV_COMMANDS=true` to your own `.env`.

### 19.3 Learning notes: the race condition

- **Lost update:** two workers read balance 100, both add 10, both write 110.
  One deposit vanishes. The demo uses a `threading.Barrier` so every worker
  reads before anyone writes. The bug then happens on every run (4 workers × 3
  rounds × 10 always ends at 30 instead of 120), which is why the tests can
  assert exact numbers.
- **Fix 1, `atomic` mode:** `filter(pk=…).update(balance=F("balance") + amount)`
  becomes a single `UPDATE … SET balance = balance + 10`. The database reads
  and writes in one step. This works on SQLite and PostgreSQL.
- **Fix 2, `lock` mode:** `select_for_update()` inside `transaction.atomic()`
  issues `SELECT … FOR UPDATE`. On **PostgreSQL** this takes a row-level lock;
  other transactions block until the holder commits, then read the new value.
  `nowait=True` fails instead of waiting; `skip_locked=True` skips locked rows.
  PostgreSQL's default READ COMMITTED isolation does *not* prevent the lost
  update on its own.
- **SQLite limits:** SQLite locks the whole database file for writing. One
  writer at a time, no row locks, and Django silently ignores
  `select_for_update()`. A blocked writer waits for the busy timeout (5 s),
  then raises `OperationalError: database is locked`. The demo retries those
  errors explicitly (bounded, with backoff, and counted as "lock retries").
  `lock` mode is skipped on SQLite with an explanation.
- **No hangs:** barrier waits have a timeout. A failing worker calls
  `barrier.abort()` so the others are released, thread joins share one overall
  deadline, threads are daemons, and every thread closes its DB connection.
  Errors or timeouts exit with code 1.

### 19.4 Verification (19 Dec 2026)

| Check | Result |
|---|---|
| Baseline before changes | backend 53/53 OK, frontend 33/33 passed |
| New command tests (`core`, `labs`, `accounts.test_commands`) | **74 tests OK** (1 skipped: the PostgreSQL-only row-lock test) |
| Full backend suite `manage.py test` | **127 tests OK** (53 existing + 74 new), 1 skipped |
| `manage.py check` | no issues |
| `makemigrations --check --dry-run` | no changes |
| `migrate --check` (after migrating) | no pending migrations |
| Frontend `npm test` / `npm run build` / `npm run lint` | 33/33 passed / built / clean |
| Backup of `db.sqlite3` before migrating | `backend/backups/finsathi-20261219-191550.sqlite3`, 188,416 bytes, `integrity_check: ok`, all auth tables identical to the source |
| Migration applied to the dev DB | only `labs.0001_initial` (creates the empty `labs_racedemowallet` table) |
| Existing data after migrating | users (6), groups, permissions, outstanding tokens (100), blacklist (95) and sessions (5): **identical fingerprints**. Only change: +1 `django_migrations` row (plus the content type and permissions Django adds for the new model) |
| Smoke tests on the dev DB (read-only paths only) | `check_system` 14 OK; `user_report` summary; `cleanup_tokens --dry-run` (6 expired, nothing deleted); `seed_demo_data` and `race_demo` correctly refused. DB unchanged afterwards. |

All seeding, token deletion, reset and race tests ran in Django's throwaway
test database or in temporary SQLite files, never in `db.sqlite3`.

### 19.5 Limitations and risks

1. **File permissions are not enforced on this SSD.** `/Volumes/RAJ-SOFTWARE`
   is mounted with `noowners` (Finder: "Ignore ownership on this volume"), so
   `chmod 600` on backups and reports does not stop other local accounts from
   reading them. The commands detect this and print a warning. Keep backups
   on an encrypted volume, or delete them when done.
2. `backup_database` supports SQLite only; PostgreSQL will need `pg_dump`.
3. The `lock` race demo can only be verified on PostgreSQL (its test is
   skipped on SQLite).
4. The financial modules don't exist yet, so `seed_demo_data` creates users
   only.
5. ~~`last_login` never updated by the custom `LoginView`~~ — fixed in 19.6.
6. The new account tests are slow (~75 s) because Django 6.1's password
   hasher is deliberately expensive. A faster test-only hasher could be added
   later.

### 19.6 Final review: `last_login` fix (19 Dec 2026)

**Bug.** 5 of the 6 dev users had `last_login = NULL` although they had signed
in. `LoginView` issues tokens itself with `RefreshToken.for_user()`, and
SimpleJWT only applies `SIMPLE_JWT["UPDATE_LAST_LOGIN"]` inside its own
`TokenObtainPairSerializer`, so the setting never took effect.

**Fix (`accounts/views.py`).** After the credentials are accepted and the
tokens are created, `LoginView` calls Django's
`update_last_login(None, user)` when `UPDATE_LAST_LOGIN` is true, the same
thing SimpleJWT does. CSRF enforcement, throttling, the error message, the
response body and the HttpOnly refresh cookie are unchanged. Refresh does not
touch `last_login`.

**Regression tests (`accounts/tests.py`, `LastLoginTests`, 9 tests).**
A successful login sets `last_login` and advances an old value. A wrong
password, an inactive user, an unknown email or a CSRF-rejected request leaves
it unchanged. With the setting disabled it is not updated, and a token refresh
does not update it. When the fix was disabled with a temporary mock, exactly
the 2 "successful login" tests failed, so the tests detect the bug.

Existing dev users will show a real `last_login` from their next sign-in. No
data was back-filled.

**Final verification.**

| Check | Result |
|---|---|
| Backend `manage.py test` | **136 tests OK** (62 API incl. 9 new + 74 command tests), 1 skipped (PostgreSQL-only row-lock demo) |
| `manage.py check` / `check_system` | no issues / 14 ok, 0 warnings, 0 failures |
| `check --deploy` | only the expected local-development warnings (W004, W008, W012, W016, W018: HSTS, SSL redirect, secure cookies, DEBUG); unchanged from before |
| `makemigrations --check` / `migrate --check` | no changes / nothing pending |
| Frontend `npm run lint` / `npm test` / `npm run build` | exit 0 / 33 passed / built (JS 318.5 kB, CSS 64.0 kB) |
| Git hygiene | `backend/.env`, `db.sqlite3` (+ journal), `backend/backups/`, `backend/reports/`, `myenv/`, `__pycache__/`, `node_modules/`, `dist/`, `frontend/.env.local` are all ignored; none is tracked |
