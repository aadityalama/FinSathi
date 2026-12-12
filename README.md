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

Setup instructions will be added as the backend and frontend are built.

Planned commands:

```bash
# Backend
cd backend
source myenv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

## Status

Step 0 (repository and root files) and Step 1 (backend dependencies) completed.
The Django project itself is created in the next step.
