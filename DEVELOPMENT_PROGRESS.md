# FinSathi — Development Progress

**Last updated:** 12 December 2026
**Current phase:** Phase 1 — Authentication
**Backend status:** Complete for Phase 1
**Frontend status:** Not started
**Approval gate:** Waiting for approval before Step 6 (React frontend)

This file is the hand-off document for continuing FinSathi in a new OpenCode
session. It intentionally contains **no passwords, secret keys, API tokens, or
reset tokens**.

---

## 1. Project architecture

FinSathi keeps the frontend and backend in separate directories so each can be
developed, tested, and deployed independently.

```text
FinSathi/
├── .gitignore
├── README.md
├── DEVELOPMENT_PROGRESS.md
├── backend/                    # Django + Django REST Framework
│   ├── config/                 # Project settings and root URL configuration
│   ├── accounts/               # Custom user model and authentication API
│   │   ├── models.py           # Email-based User + case-normalizing manager
│   │   ├── serializers.py      # Register/login/change/reset validation
│   │   ├── views.py            # API endpoints
│   │   ├── urls.py             # Auth and dashboard routes
│   │   ├── tokens.py           # Reset tokens + refresh-token revocation
│   │   ├── emails.py           # Console password-reset email
│   │   ├── cookies.py          # HttpOnly refresh cookie helpers
│   │   ├── csrf.py             # Explicit CSRF checks for cookie endpoints
│   │   ├── pagination.py       # LimitOffsetPagination (20 default, 100 max)
│   │   └── tests.py            # 51 automated tests
│   ├── myenv/                  # Virtual environment (not committed)
│   ├── db.sqlite3              # Local database (not committed)
│   ├── .env                    # Local secrets (not committed)
│   ├── .env.example            # Safe environment template
│   ├── requirements.txt
│   └── manage.py
└── frontend/                   # React + Vite (created in Step 6)
```

### Request flow

1. React asks for a CSRF token at `GET /api/v1/auth/csrf/`.
2. Login sends the email, password, and `X-CSRFToken` header.
3. The API returns a short-lived **access token** in JSON and sets a long-lived
   **refresh token** in an `HttpOnly` cookie.
4. React keeps the access token in memory and sends it as
   `Authorization: Bearer <access>` on private requests.
5. When the access token expires, React calls `/refresh/`; the server rotates
   the refresh token and blacklists the old one.
6. Logout blacklists the current refresh token and clears the cookie.
7. A password change or password reset revokes **all** outstanding refresh
   tokens for that user.

### Password-reset flow

1. `POST /api/v1/auth/forgot-password/` accepts an email address.
2. The response is always the same generic message, so attackers cannot learn
   whether an account exists.
3. If the account exists and is active, Django generates a signed, expiring
   token and emails a link. Locally, the **console email backend** prints the
   link in the terminal instead of sending real email.
4. `POST /api/v1/auth/reset-password/` accepts `uid`, `token`, and the new
   password.
5. The token expires after 15 minutes and stops working as soon as the password
   changes, making it single-use.
6. All existing refresh tokens are revoked after a successful reset.

---

## 2. Technology stack

| Layer | Technology |
|---|---|
| Frontend | React.js + Vite (planned, not started) |
| Backend | Python 3.14.7, Django 6.1.4, Django REST Framework 3.18.3 |
| Authentication | SimpleJWT 5.5.1 (access + refresh tokens) |
| Database | SQLite locally; PostgreSQL planned for production |
| Email (local) | Django console email backend |
| CORS | django-cors-headers 4.9.0 |
| Environment loading | python-dotenv 1.2.4 |
| API style | REST + JSON, versioned under `/api/v1/` |
| Pagination | `LimitOffsetPagination`, 20 per page, maximum 100 |
| Version control | Git on branch `main` |

---

## 3. Completed development steps

| Step | Status | Summary |
|---|---|---|
| Step 0 | Complete | Git repository, `.gitignore`, `README.md`, `backend/.env.example` |
| Step 1 | Complete | Backend dependencies installed in `backend/myenv`; `requirements.txt` pinned |
| Step 2 | Complete | Django project `config` and app `accounts` created |
| Step 3 | Complete | Custom email-based `User` model, manager, admin, migrations, local superuser |
| Step 4 | Complete | JWT auth API, CSRF-protected cookies, pagination, throttling, 30 tests |
| Step 5 | Complete | Forgot/reset password, protected dashboard, token revocation, 21 new tests |

### Step 4 details

- Register, login, refresh, logout, current-user, and change-password endpoints.
- Refresh token stored only in an HttpOnly cookie; access token only in JSON.
- Refresh rotation with blacklist-after-rotation enabled.
- Explicit CSRF checks for login, refresh, and logout.
- Scoped rate limiting and `LimitOffsetPagination`.
- 30 automated tests.

### Step 5 details

- `POST /api/v1/auth/forgot-password/`
  - Validates the email format.
  - Returns a generic message for known, unknown, and inactive accounts.
  - Sends a console email only for active accounts.
  - Rate-limited to 5 requests per hour.
- `POST /api/v1/auth/reset-password/`
  - Validates `uid` and the signed reset token.
  - Enforces Django password validators and password confirmation.
  - Rejects expired, tampered, reused, or inactive-user tokens.
  - Rate-limited to 10 requests per hour.
- `GET /api/v1/dashboard/`
  - Requires a valid access token.
  - Returns the user profile, currency (NPR), and zero-valued placeholder
    totals for income, expenses, balance, monthly budget, and savings goal.
- Password change and password reset now revoke every outstanding refresh
  token for the user.
- Added `accounts/tokens.py` and `accounts/emails.py`.
- Added 21 tests, bringing the suite to 51 tests.

---

## 4. Existing API endpoints

All paths are under `/api/v1/`.

| Method | Endpoint | Permission | CSRF | Throttle | Purpose |
|---|---|---|---|---|---|
| GET | `/auth/csrf/` | Public | No | 60/min | Return CSRF token and set readable cookie |
| POST | `/auth/register/` | Public | No | 5/hour | Create an account |
| POST | `/auth/login/` | Public | Yes | 5/min | Return access token, set refresh cookie |
| POST | `/auth/refresh/` | Refresh cookie | Yes | 60/min | Rotate refresh token, return new access token |
| POST | `/auth/logout/` | Refresh cookie | Yes | 30/min | Blacklist refresh token, clear cookie |
| GET | `/auth/me/` | Access token | No | global | Current user profile |
| POST | `/auth/change-password/` | Access token | No | 5/hour | Change password with old + new password |
| POST | `/auth/forgot-password/` | Public | No | 5/hour | Email a reset link with a generic response |
| POST | `/auth/reset-password/` | Reset token | No | 10/hour | Set a new password from `uid` + `token` |
| GET | `/dashboard/` | Access token | No | global | Profile + placeholder finance totals |

Global default permission is `IsAuthenticated`, so new endpoints are private
unless they explicitly use `AllowAny`.

---

## 5. Security configuration

### JWT and cookies

- Access token lifetime: **15 minutes**, kept in React memory only.
- Refresh token lifetime: **7 days**, stored in an `HttpOnly` cookie named
  `finsathi_refresh`.
- Cookie flags: `HttpOnly`, `SameSite=Lax`, path `/api/v1/auth/`, and `Secure`
  whenever `DEBUG=False`.
- Refresh rotation is enabled; the previous refresh token is blacklisted.
- Logout blacklists the refresh token.
- Password change and reset blacklist every outstanding refresh token.
- Already-issued access tokens remain valid until their 15-minute expiry. This
  is a normal JWT trade-off and is documented in the tests.

### CSRF and CORS

- `GET /api/v1/auth/csrf/` provides a masked token and a readable `csrftoken`
  cookie.
- Login, refresh, and logout require `X-CSRFToken` and return **403** without
  it.
- CORS allows only the React origin configured by `DJANGO_FRONTEND_URL`
  (default `http://localhost:5173`) and allows credentials.
- `CSRF_TRUSTED_ORIGINS` uses the same origin.

### Password and reset security

- Django's four password validators are enforced on registration, password
  change, and password reset.
- Forgot-password responses do not reveal whether an email is registered.
- Reset tokens are signed by Django, expire after 15 minutes, and become
  invalid after a password change (single-use).
- Forgot and reset endpoints have separate scoped rate limits.
- The local email backend is the console backend. Production will use SMTP.

### Secrets and data

- `backend/.env` and `backend/db.sqlite3` are ignored by Git.
- Only `backend/.env.example` is committed.
- The local superuser and admin password are stored only in the local database.
  They are not recorded in this file or in Git.
- Public permissions are limited to registration, login, refresh, logout, CSRF,
  forgot-password, and reset-password.

### Pagination

```text
Default page size : 20
Maximum limit     : 100
Query style       : ?limit=20&offset=40
```

Every future list endpoint inherits this pagination automatically.

---

## 6. Test results

Command:

```bash
cd ~/Desktop/FinSathi/backend
source myenv/bin/activate
python manage.py test accounts -v 2
```

Latest result:

```text
Ran 51 tests

OK
System check identified no issues (0 silenced).
```

| Test class | Tests | Covers |
|---|---:|---|
| `RegistrationTests` | 4 | Registration, duplicates, validators |
| `LoginTests` | 5 | Login, case-insensitive email, inactive user, throttle |
| `MeTests` | 3 | Protected profile endpoint |
| `RefreshTests` | 4 | Cookie requirement, rotation, blacklist, tampering |
| `LogoutTests` | 3 | Revocation, idempotency, access-token lifetime |
| `ChangePasswordTests` | 7 | Change password, validators, session revocation |
| `ForgotPasswordTests` | 5 | Email delivery, generic responses, throttle |
| `ResetPasswordTests` | 10 | Success, expiry, single-use, tampering, revocation, throttle |
| `DashboardTests` | 3 | Authentication and placeholder totals |
| `CsrfProtectionTests` | 3 | CSRF token, login, refresh/logout |
| `CorsTests` | 1 | React origin preflight |
| `PaginationAndJwtConfigTests` | 3 | Pagination, JWT settings, reset config |
| **Total** | **51** | **All passing** |

Additional checks:

```text
python manage.py check                      -> no issues
python manage.py makemigrations --check     -> no changes detected
```

The test runner uses an isolated in-memory database. Tests never modify the
real `db.sqlite3`, the superuser, or the admin password.

---

## 7. Git commit history

```text
5d3ec74 chore: initialize repository with gitignore, README and env template
ac2eff3 chore(backend): add Django, DRF, JWT, CORS and dotenv dependencies
3047080 feat(accounts): add config project and custom email-based user model
e5efa8f feat(auth): add JWT authentication API with secure cookies
75fbdb3 feat(auth): add password reset and protected dashboard API
```

Step 5 is committed as **75fbdb3**. Run `git log --oneline -5` to confirm the
latest history. The working tree should be clean after the documentation
update.

---

## 8. Pending features

- **Step 6 — React frontend** (next step, not started):
  - Vite + React project in `frontend/`.
  - Registration, login, logout, forgot password, and reset password pages.
  - Access token stored in React memory only.
  - Refresh via the HttpOnly cookie.
  - CSRF header handling.
  - Protected dashboard route.
- Income tracking.
- Expense tracking.
- Budgets and savings goals.
- Reports and charts.
- PostgreSQL for production.
- Production SMTP email and deployment hardening.
- Optional API documentation.
- Optional stronger session control (for example, a token version on the user
  model to invalidate access tokens immediately after a password change).

---

## 9. Next development step

**Step 6 — React frontend.** Do not start it without explicit approval.

The backend Phase 1 authentication work is complete and verified. The next
session should scaffold the React app, connect it to the existing API, and
preserve the security rules above.

---

## 10. Instructions for continuing in a new OpenCode session

1. Open the project:

   ```bash
   cd ~/Desktop/FinSathi
   git status
   ```

   The working tree should be clean. Read `README.md` and this file before
   changing anything.

2. Work only inside `FinSathi`. Do not modify FIRE Nepal, `mydjango`,
   `myproject`, or any other project.

3. Activate the backend environment:

   ```bash
   cd ~/Desktop/FinSathi/backend
   source myenv/bin/activate
   ```

4. Run the checks and tests:

   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   python manage.py test accounts -v 2
   ```

   Expect **51 tests passing** and no migration changes.

5. Start the development server:

   ```bash
   python manage.py runserver
   ```

   API: `http://127.0.0.1:8000/`
   Admin: `http://127.0.0.1:8000/admin/`

   If port 8000 is already in use, stop the old server first. Do not run two
   servers on the same port.

6. To see a local password-reset email, register or use an existing active
   account, then call:

   ```bash
   curl -X POST http://127.0.0.1:8000/api/v1/auth/forgot-password/ \
     -H "Content-Type: application/json" \
     -d '{"email":"your-registered-email@example.com"}'
   ```

   The reset link is printed in the server terminal by the console email
   backend. Do not paste real reset links or tokens into Git or chat logs.

7. Never commit:

   - `backend/.env`
   - `backend/db.sqlite3`
   - `backend/myenv/`
   - passwords, secret keys, access tokens, refresh tokens, or reset links

8. Keep the existing superuser, admin password, and database records intact.
   Tests use a separate in-memory database, so they are safe to run.

9. Ask for approval before starting Step 6 or any new development phase.
