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
├── backend/            # Django + DRF API
│   ├── myenv/          # Python virtual environment (not committed)
│   ├── .env.example    # environment template
│   └── ...
└── frontend/           # React + Vite app (coming in Phase 1)
```

The frontend and backend are deliberately kept in separate directories so they
can be developed, tested, and deployed independently.

## Phase 1 scope

- [ ] User registration
- [ ] User login
- [ ] User logout
- [ ] Change password
- [ ] Forgot password (email reset link)
- [ ] Reset password
- [ ] Protected user dashboard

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

The frontend is created in a later step:

```bash
cd frontend
npm install
npm run dev
```

## Status

Completed:

- Step 0: Git repository, root files, environment template.
- Step 1: Backend dependencies installed in `backend/myenv`.
- Step 2: Django project `config` and app `accounts`.
- Step 3: Custom email-based `User` model, manager, admin, settings,
  migrations, and superuser verification.

Next: authentication API endpoints (register, login, logout, change password,
forgot/reset password) and the protected dashboard.
