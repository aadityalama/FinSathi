# FinSathi — Development Handover

**Prepared for:** Claude Code
**Prepared by:** OpenCode
**Date:** 12 December 2026
**Project path:** `~/Desktop/FinSathi`
**Branch:** `main`
**Current phase:** Phase 1 — Authentication
**Backend status:** Complete
**Frontend status:** Not started
**Development server at handover:** Stopped (port 8000 free)
**Working tree at handover:** Clean
**Next gate:** Wait for explicit approval before starting Step 6

This document is the complete hand-off report for continuing FinSathi in Claude
Code. It contains **no passwords, secret keys, authentication tokens, or reset
tokens**.

---

## 1. Executive summary

FinSathi is a full-stack personal finance application. Phase 1 is the secure
authentication system, and the Django backend for that phase is complete.

- **51 automated tests pass.**
- All requested authentication endpoints are implemented.
- JWT rotation, refresh-token blacklisting, HttpOnly cookies, CSRF protection,
  CORS, throttling, and `LimitOffsetPagination` are working.
- The local superuser, admin account, database records, virtual environment, and
  Git history have been preserved.
- **No React frontend has been created or started.**
- The next phase is the React + Vite frontend, but it must not begin without the
  user's explicit approval.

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
        └── planned, not created yet
```

- `backend/` is a Django 6.1 + Django REST Framework project.
- `frontend/` will be a separate React + Vite project.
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

The frontend directory does not exist yet.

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
```

`frontend/` will be added in Step 6 and kept separate from the backend.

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
| Frontend | React + Vite (planned, not started) |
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

- Allowed origin: `http://localhost:5173` by default, from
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

Final result:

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
| `ForgotPasswordTests` | 5 | PASS | Email delivery, generic response, inactive user, throttle |
| `ResetPasswordTests` | 10 | PASS | Success, expiry, single-use, tampering, inactive user, revocation, throttle |
| `DashboardTests` | 3 | PASS | Authentication and placeholder totals |
| `CsrfProtectionTests` | 3 | PASS | CSRF token, login CSRF, refresh/logout CSRF |
| `CorsTests` | 1 | PASS | React origin preflight |
| `PaginationAndJwtConfigTests` | 3 | PASS | Pagination, JWT settings, password-reset config |
| **Total** | **51** | **ALL PASS** | |

Additional checks:

```text
python manage.py check                      -> no issues
python manage.py makemigrations --check     -> no changes detected
```

The test suite covers JWT rotation, token blacklisting, HttpOnly cookies, CSRF,
CORS, rate limiting, password validators, reset-token expiry, single-use reset
tokens, and refresh-token revocation.

---

## 10. Git commit history and working tree status

```text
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
9. **No frontend yet:** React + Vite has not been created.
10. **No API documentation:** OpenAPI/Swagger documentation is deferred.
11. **No production hardening yet:** HTTPS, HSTS, SSL redirect, secure cookies,
    SMTP, and deployment settings still need configuration.
12. **No GitHub remote:** the repository currently exists only locally.
13. **Minor note:** `UPDATE_LAST_LOGIN` is set, but the custom login view does
    not use SimpleJWT's token-obtain serializer, so API login does not update
    `last_login`. Authorization does not depend on this field.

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
| Separate `backend/` and `frontend/` directories | Backend exists; frontend pending |
| Django + Django REST Framework backend | Complete |
| React + Vite frontend | Pending Step 6 |
| SQLite locally | Complete |
| PostgreSQL for future production | Pending future phase |
| Custom User model with email login | Complete |
| JWT authentication with SimpleJWT | Complete |
| Short-lived access token | Complete (15 minutes) |
| Long-lived refresh token | Complete (7 days) |
| Refresh token in HttpOnly cookie | Complete |
| Access token in React memory, never `localStorage` | Backend ready; frontend pending |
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
| Automated tests | Complete: 51 passing |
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

Expected:

```text
Ran 51 tests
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

- API: `http://127.0.0.1:8000/`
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

## 14. Detailed next steps for the React + Vite frontend

**Do not start this until the user explicitly approves Step 6.**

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
13. **Do not start Step 6 until the user explicitly approves it.**
14. **Stop any development server you start** when finished, or leave only one
    clearly documented server running.
15. **Commit logical changes** with clear messages. Do not rewrite Git history.
16. **Keep this document updated** when a major milestone is completed.

---

## 16. Handover checklist

- [x] Backend Phase 1 authentication complete
- [x] 51 automated tests passing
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
- [ ] Step 6 React frontend — **not started; waiting for approval**
