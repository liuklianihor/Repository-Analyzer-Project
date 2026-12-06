# Repository Analyzer

[![English](https://img.shields.io/badge/lang-English-yellow.svg)](README.md)
[![Українська](https://img.shields.io/badge/lang-Українська-blue.svg)](README.ua.md)

Веб-застосунок для аналізу Git-репозиторіїв (GitHub) та активності команди розробників.
Дані завантажуються через GitHub API **лише на читання**, кешуються в БД і подаються у вигляді статистики та інтерактивних графіків.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

## Можливості

- **Підключення репозиторіїв** за URL (публічні) або через Personal Access Token (приватні); токени зберігаються зашифрованими.
- **Синхронізація з GitHub** у фоні: коміти, учасники, гілки, Pull Request; коректна обробка rate limit.
- **Статистика**: підсумки, внесок учасників, активність у часі, теплова карта, метрики PR, виявлення неактивності та нерівномірності.
- **Фільтри** за періодом, гілкою та учасником.
- **Порівняння** двох учасників або двох періодів.
- **Експорт звітів** у PDF та CSV.
- **Користувачі та ролі**: адміністратор, керівник/куратор, учасник.
- **Безпека акаунтів**: reCAPTCHA при реєстрації, активація через e-mail, захист від brute force, відновлення пароля.

## Стек

| Шар | Технології |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Pydantic v2, JWT, bcrypt, httpx, reportlab |
| Frontend | React, TypeScript, Vite, TanStack Query, React Router, Recharts |
| Сховище | PostgreSQL |
| Інфраструктура | Docker, Docker Compose, nginx |

## Швидкий старт

**Потрібно:** Docker Desktop. Для запуску фронтенду без Docker ще Node.js 20+.

1. Створіть файл налаштувань і заповніть його (див. [Налаштування](#налаштування)):

   ```bash
   cp .env.example .env
   ```

2. Запустіть застосунок:

   ```bash
   docker compose up --build
   ```

| Сервіс | Адреса |
|---|---|
| Застосунок | http://localhost:8080 |
| API / Swagger | http://localhost:8000/docs |
| Перевірка стану | http://localhost:8000/health |

Користувач, який зареєструється з e-mail із `FIRST_ADMIN_EMAIL`, отримує роль **ADMIN**.

## Налаштування

Усі параметри задаються у файлі `.env` (значення за замовчуванням описані в `app/config.py`).

| Змінна | Призначення |
|---|---|
| `SECRET_KEY` | ключ підпису JWT |
| `ENCRYPTION_KEY` | ключ шифрування токенів GitHub (Fernet) |
| `FIRST_ADMIN_EMAIL` | e-mail, який отримає роль ADMIN при реєстрації |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | пошта для листів активації й відновлення пароля (для Gmail потрібен «пароль застосунку») |
| `SMTP_FROM` | адреса відправника; якщо порожня, береться `SMTP_USER` |
| `FRONTEND_URL` | база для посилань у листах (`http://localhost:5173` для `npm run dev`) |
| `ACTIVATION_TOKEN_MINUTES`, `PASSWORD_RESET_TOKEN_MINUTES` | термін дії посилань з листів |
| `LOGIN_MAX_ATTEMPTS`, `LOGIN_LOCKOUT_MINUTES` | ліміт невдалих входів і тривалість блокування |
| `RECAPTCHA_SITE_KEY`, `RECAPTCHA_SECRET_KEY` | ключі Google reCAPTCHA v2; без секретного ключа CAPTCHA вимкнена |

Якщо `SMTP_HOST` порожній, листи не надсилаються, а виводяться в лог бекенду разом із посиланням (підходить для розробки).

## Ролі

| Можливість | Учасник | Керівник / куратор | Адміністратор |
|---|:---:|:---:|:---:|
| Підключення репозиторіїв, дашборд, історія аналізів | ✓ | ✓ | ✓ |
| Порівняння учасників і періодів | | ✓ | ✓ |
| Експорт звітів (PDF / CSV) | | ✓ | ✓ |
| Керування користувачами та ролями | | | ✓ |

## Тести

```bash
# бекенд (SQLite та підроблений GitHub-шлюз: БД і мережа не потрібні)
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest

# фронтенд
cd frontend && npm test
```

## Архітектура

Модульний моноліт із **Clean Architecture** всередині бекенду: залежності спрямовані лише до центру (Domain), а зовнішні технології підключаються як адаптери.

```
app/
  domain/           сутності, чисті метрики, порти (без залежностей від фреймворків)
  application/      use cases: один сценарій — один клас з execute()
  infrastructure/   db (ORM + stores), github, security, reports, mail, captcha
  presentation/     FastAPI-роутери, схеми, залежності, обробка помилок
  container.py      composition root: зв'язує порти з адаптерами
frontend/
  src/api/          клієнт REST API та хуки
  src/pages/        сторінки (дашборд, порівняння, історія, користувачі, вхід)
  src/components/   графіки та спільні компоненти
```

## API

Повний опис доступний у Swagger: `/docs`. Основні групи ендпоінтів:

| Група | Приклади |
|---|---|
| Автентифікація | `POST /auth/register`, `/auth/login`, `/auth/activate`, `/auth/forgot-password`, `/auth/reset-password` |
| Репозиторії | `POST /repositories`, `POST /repositories/{id}/sync`, `GET /repositories/{id}/sync-status` |
| Статистика | `GET /repositories/{id}/stats/{summary,contributors,activity,heatmap,pull-requests,alerts}` |
| Звіти | `GET /repositories/{id}/compare`, `GET /repositories/{id}/export?format=pdf\|csv` |
| Адміністрування | `GET /users`, `PATCH /users/{id}/role`, `PATCH /users/{id}/status` |

## Межі системи

Система лише аналізує дані: не змінює репозиторії, не оцінює якість коду й не замінює код-рев'ю.
