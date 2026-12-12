# FinSathi

FinSathi is a full-stack personal finance management application built as a
learning project. Phase 1 focuses on secure user accounts: registration, login,
logout, password change, password reset, and a protected dashboard.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React.js + Vite |
| Backend | Python Django + Django REST Framework |
| Database | SQLite (local development), PostgreSQL (future production) |
| API style | REST with JSON |
| Auth | JWT access + refresh tokens |
| Version control | Git + GitHub |

## Project structure

```text
FinSathi/
├── .gitignore
├── README.md
├── DEVELOPMENT_PROGRESS.md
├── backend/            # Django + DRF API
│   ├── myenv/          # Python virtual environment (not committed)
│   ├── .env.example    # environment template
│   └── ...
└── frontend/           # React + Vite app
    ├── .env.example    # VITE_API_BASE_URL template
    └── src/
        ├── api/        # client.js (tokens, CSRF, refresh) + auth.js (endpoints)
        ├── auth/       # AuthProvider, useAuth, ProtectedRoute, PublicOnlyRoute
        ├── components/ # Button, FormField, Alert, StatCard, Icon, ...
        ├── layouts/    # AuthLayout (login pages), AppLayout (sidebar shell)
        ├── pages/      # one file per screen
        ├── hooks/      # useForm, useDocumentTitle
        ├── utils/      # validation + formatting helpers
        └── styles/     # plain CSS with design tokens
```

The frontend and backend are deliberately kept in separate directories so they
can be developed, tested, and deployed independently.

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
and financial reports.

## Architecture notes

- The API is versioned under `/api/v1/` so future mobile applications and
  external integrations can rely on stable endpoints.
- Authentication uses JWTs. The access token is short-lived; the refresh token
  is long-lived. In the browser, the refresh token will be stored in an
  `HttpOnly` cookie, never in `localStorage`.
- Secrets live in `backend/.env` (ignored by Git). Only `.env.example` is
  committed.

## API endpoints

All routes live under `/api/v1/`.

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | `/api/v1/auth/csrf/` | Public | Returns a CSRF token and sets the readable `csrftoken` cookie |
| POST | `/api/v1/auth/register/` | Public | Creates an account |
| POST | `/api/v1/auth/login/` | Public + CSRF | Returns an access token and sets the refresh HttpOnly cookie |
| POST | `/api/v1/auth/refresh/` | Refresh cookie + CSRF | Rotates the refresh token and returns a new access token |
| POST | `/api/v1/auth/logout/` | Refresh cookie + CSRF | Blacklists the refresh token and clears the cookie |
| GET | `/api/v1/auth/me/` | Bearer access token | Current user profile |
| POST | `/api/v1/auth/change-password/` | Bearer access token | Change password with old + new password |
| POST | `/api/v1/auth/forgot-password/` | Public | Emails a reset link; always returns the same message |
| POST | `/api/v1/auth/reset-password/` | Public reset token | Sets a new password from `uid` + `token` |
| GET | `/api/v1/dashboard/` | Bearer access token | User profile plus placeholder finance totals |

### Password reset flow

1. `POST /api/v1/auth/forgot-password/` with `{"email": "..."}`.
   The response is always **"If an account with that email exists, a password
   reset link has been sent."**, whether or not the address is registered.
2. Locally, Django's **console email backend** prints the reset link in the
   terminal. No real email is sent.
3. The link contains a `uid` and a signed token. It expires after **15 minutes**
   and stops working as soon as the password changes, so each link is
   single-use.
4. `POST /api/v1/auth/reset-password/` with `uid`, `token`, `new_password`, and
   `new_password_confirm`.
5. A successful password change or reset **revokes every refresh token** for
   that user, logging out all devices. Existing access tokens still expire
   naturally after 15 minutes.

### Token flow

1. `GET /api/v1/auth/csrf/` to obtain a CSRF token.
2. `POST /api/v1/auth/login/` (send `X-CSRFToken`); keep `access` in memory.
3. Send `Authorization: Bearer <access>` on private requests.
4. When it expires, `POST /api/v1/auth/refresh/` with `X-CSRFToken`.
5. `POST /api/v1/auth/logout/` with `X-CSRFToken` to revoke the refresh token.

The refresh token is never returned in JSON and never stored in
`localStorage`. It is an HttpOnly cookie limited to `/api/v1/auth/`. Logout
blacklists the refresh token immediately; an already-issued access token stays
valid until it expires (15 minutes), which is why its lifetime is short.

Private endpoints are `IsAuthenticated` by default. List endpoints use
`LimitOffsetPagination` (`?limit=20&offset=0`, maximum 100). Authentication
endpoints have scoped rate limits: login 5/min, register and change password
5/hour, forgot password 5/hour, and reset password 10/hour.

## Local development

### Backend (Django)

```bash
cd backend
source myenv/bin/activate
python -m pip install -r requirements.txt

# First time only: create your local environment file and set a secret key
cp .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# paste the generated key into DJANGO_SECRET_KEY inside .env

python manage.py migrate
python manage.py createsuperuser   # email + password, no username
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000/` and the admin at
`http://127.0.0.1:8000/admin/`.

### Frontend (React)

Requires Node.js 20+ (tested with Node 24).

```bash
cd frontend
npm install
cp .env.example .env.local   # first time only
npm run dev                  # http://localhost:5173
```

Run the backend at the same time (in a second terminal) with
`python manage.py runserver`, then open **http://localhost:5173**.

> Use `localhost` for both the app and the API. Do not open the app at
> `127.0.0.1:5173`: the browser would treat it as a different site and the
> refresh cookie would not be sent. Vite is pinned to port 5173 because that is
> the only origin Django allows (CORS/CSRF).

Other frontend commands:

| Command | What it does |
|---|---|
| `npm run lint` | Lint with oxlint |
| `npm test` | Run the Vitest + Testing Library test suite |
| `npm run build` | Production build into `frontend/dist/` |
| `npm run preview` | Serve the production build on port 5173 |

#### How the frontend handles authentication

- The access token is kept **only in memory** (`src/api/client.js`). It is
  never written to `localStorage` or `sessionStorage`.
- The refresh token stays in the `HttpOnly` cookie; JavaScript never sees it.
- Login, refresh and logout send the `X-CSRFToken` header.
- On page load the app calls `/auth/refresh/` once to restore the session.
- If a private request returns 401, the app refreshes **once** (shared by all
  parallel requests) and retries the request **once**. If refresh fails, the
  user is signed out and sent to the login page.

#### Testing password reset locally

1. Run the backend and frontend, then use **Forgot password?** on the login
   page.
2. The console email backend prints the email in the Django terminal. The
   reset link is on one line, for example
   `http://localhost:5173/reset-password?uid=...&token=...`.
3. Copy that link into the browser where FinSathi is open. It works once and
   expires after 15 minutes.

## Status

Completed:

- Step 0: Git repository, root files, environment template.
- Step 1: Backend dependencies installed in `backend/myenv`.
- Step 2: Django project `config` and app `accounts`.
- Step 3: Custom email-based `User` model, manager, admin, settings,
  migrations, and superuser verification.
- Step 4: JWT authentication API (register, login, refresh, logout, me,
  change password), CSRF-protected cookies, pagination, throttling, and 30
  automated tests.
- Step 5: Forgot/reset password with expiring single-use tokens and console
  email, protected dashboard endpoint, refresh-token revocation on password
  change/reset, and 51 automated tests (all passing).
- Step 6 fix: reset emails are sent as plain 8-bit text, so the link printed
  by the console backend is readable and copyable (53 backend tests).

- Step 6: React + Vite frontend with in-memory access tokens, cookie-based
  refresh with single-flight retry, CSRF handling, session restore, protected
  routes, responsive sidebar layout, profile and 404 pages, 28 frontend tests.

Phase 1 (authentication) is complete on both backend and frontend. The
dashboard totals are clearly labelled placeholders until the finance modules
are built.
