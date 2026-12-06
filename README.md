# Repository-Analyzer-Project

Аналіз Git-репозиторіїв та активності команди (GitHub, лише читання).
Стек: Python 3.12 · FastAPI · SQLAlchemy 2 · PostgreSQL · Docker.

## Запуск
```bash
cp .env.example .env        # задайте SECRET_KEY, ENCRYPTION_KEY, FIRST_ADMIN_EMAIL
python -m .venv/venv && source .venv/bin/activate
cd frontend && npm install && npm run dev
docker compose up --build
```
- API: http://localhost:8080 · Swagger: http://localhost:8000/docs · Health: `/health`
- Користувач, який зареєструється з `FIRST_ADMIN_EMAIL`, отримує роль ADMIN.

## Тести
```bash
pytest
```
Тести використовують SQLite і підроблений GitHub-шлюз — ні БД, ні мережа не потрібні.

## Структура (Clean Architecture)
```
app/
  domain/          сутності, чисті метрики, порти (без залежностей від фреймворків)
  application/     use cases: один сценарій — один клас з execute()
  infrastructure/  db (ORM + stores), github (httpx-клієнт), security, reports (PDF/CSV)
  presentation/    FastAPI-роутери, схеми, залежності, обробка помилок
  container.py     composition root: зв'язує порти з адаптерами
```
