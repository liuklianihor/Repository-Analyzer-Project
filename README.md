# Repository Analyzer

[![English](https://img.shields.io/badge/lang-English-blue.svg)](README.md)
[![Українська](https://img.shields.io/badge/lang-Українська-yellow.svg)](README.ua.md)

A web application for analysing Git repositories (GitHub) and developer team activity.
Data is loaded through the GitHub API in **read-only** mode, cached in the database and presented as statistics and interactive charts.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

## Features

- **Repository connection** by URL (public) or via a Personal Access Token (private); tokens are stored encrypted.
- **Background GitHub sync**: commits, contributors, branches, pull requests; proper handling of the API rate limit.
- **Statistics**: summary, contributor breakdown, activity over time, heatmap, pull request metrics, detection of inactivity and uneven contribution.
- **Filters** by period, branch and contributor.
- **Comparison** of two contributors or two periods.
- **Report export** to PDF and CSV.
- **Users and roles**: administrator, manager/supervisor, member.
- **Account security**: reCAPTCHA on sign-up, e-mail activation, brute-force protection, password recovery.

## Tech stack

| Layer | Technologies |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Pydantic v2, JWT, bcrypt, httpx, reportlab |
| Frontend | React, TypeScript, Vite, TanStack Query, React Router, Recharts |
| Storage | PostgreSQL |
| Infrastructure | Docker, Docker Compose, nginx |

## Quick start

**Requirements:** Docker Desktop. To run the frontend without Docker you also need Node.js 20+.

1. Create the settings file and fill it in (see [Configuration](#configuration)):

   ```bash
   cp .env.example .env
   ```

2. Start the application:

   ```bash
   docker compose up --build
   ```

| Service | URL |
|---|---|
| Application | http://localhost:8080 |
| API / Swagger | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |

The user who registers with the e-mail from `FIRST_ADMIN_EMAIL` gets the **ADMIN** role.

## Configuration

All parameters are set in the `.env` file (defaults are described in `app/config.py`).

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | JWT signing key |
| `ENCRYPTION_KEY` | encryption key for GitHub tokens (Fernet) |
| `FIRST_ADMIN_EMAIL` | e-mail that receives the ADMIN role on registration |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | mail server for activation and password recovery e-mails (Gmail requires an "app password") |
| `SMTP_FROM` | sender address; if empty, `SMTP_USER` is used |
| `FRONTEND_URL` | base URL for links in e-mails (`http://localhost:5173` for `npm run dev`) |
| `ACTIVATION_TOKEN_MINUTES`, `PASSWORD_RESET_TOKEN_MINUTES` | lifetime of the links sent by e-mail |
| `LOGIN_MAX_ATTEMPTS`, `LOGIN_LOCKOUT_MINUTES` | failed sign-in limit and lockout duration |
| `RECAPTCHA_SITE_KEY`, `RECAPTCHA_SECRET_KEY` | Google reCAPTCHA v2 keys; CAPTCHA is disabled without the secret key |

If `SMTP_HOST` is empty, e-mails are not sent; they are written to the backend log together with the link (handy for development).

## Roles

| Capability | Member | Manager / supervisor | Administrator |
|---|:---:|:---:|:---:|
| Connect repositories, dashboard, analysis history | ✓ | ✓ | ✓ |
| Compare contributors and periods | | ✓ | ✓ |
| Export reports (PDF / CSV) | | ✓ | ✓ |
| Manage users and roles | | | ✓ |

## Tests

```bash
# backend (SQLite and a fake GitHub gateway: no database or network needed)
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest

# frontend
cd frontend && npm test
```

## Architecture

A modular monolith with **Clean Architecture** inside the backend: dependencies point only towards the centre (Domain), and external technologies are plugged in as adapters.

```
app/
  domain/           entities, pure metrics, ports (no framework dependencies)
  application/      use cases: one scenario — one class with execute()
  infrastructure/   db (ORM + stores), github, security, reports, mail, captcha
  presentation/     FastAPI routers, schemas, dependencies, error handling
  container.py      composition root: wires ports to adapters
frontend/
  src/api/          REST API client and hooks
  src/pages/        pages (dashboard, comparison, history, users, sign-in)
  src/components/   charts and shared components
```

## API

The full description is available in Swagger at `/docs`. Main endpoint groups:

| Group | Examples |
|---|---|
| Authentication | `POST /auth/register`, `/auth/login`, `/auth/activate`, `/auth/forgot-password`, `/auth/reset-password` |
| Repositories | `POST /repositories`, `POST /repositories/{id}/sync`, `GET /repositories/{id}/sync-status` |
| Statistics | `GET /repositories/{id}/stats/{summary,contributors,activity,heatmap,pull-requests,alerts}` |
| Reports | `GET /repositories/{id}/compare`, `GET /repositories/{id}/export?format=pdf\|csv` |
| Administration | `GET /users`, `PATCH /users/{id}/role`, `PATCH /users/{id}/status` |

## Scope

The system only analyses data: it does not modify repositories, does not assess code quality and does not replace code review.