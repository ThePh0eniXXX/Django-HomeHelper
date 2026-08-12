# HomeHelper MRP

Family household inventory tracker — see [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) for the
full product and architecture spec, and [`docs/DOMAIN_MODEL.md`](docs/DOMAIN_MODEL.md) for how the
data model maps onto [Grocy](https://github.com/grocy/grocy)'s (MIT-licensed) domain model.

Backend: FastAPI + SQLAlchemy 2 (async) + PostgreSQL + Alembic, authenticated via Firebase Auth.

## Status

Stage 1 (backend foundation) is implemented: project structure, config, PostgreSQL, Firebase Auth
integration, `User` / `Household` / `HouseholdMembership` / `HouseholdInvitation`, Docker Compose,
and access-control tests. Inventory (Stage 2), shopping automation (Stage 3), catalog/retailer
integrations (Stage 4), and the Flutter client (Stage 5) are not implemented yet.

## Running with Docker Compose

```bash
cp .env.example .env   # fill in real values — never commit .env
docker compose up
```

This starts PostgreSQL and the backend (migrations run automatically on container start). The API
is then available at `http://localhost:8000`, with interactive docs at `http://localhost:8000/docs`.

## Running the backend locally (without Docker)

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

export DATABASE_URL=postgresql+asyncpg://homehelper:homehelper@localhost:5432/homehelper
alembic upgrade head
uvicorn app.main:app --reload
```

## Migrations

```bash
cd backend
alembic upgrade head                              # apply all migrations
alembic revision --autogenerate -m "description"   # generate a new migration from model changes
alembic downgrade -1                               # roll back the last migration
```

## Tests

Tests run against a real PostgreSQL database (not SQLite) so dialect-specific behavior — UUID
columns, enums — is exercised the same way it runs in production. Point `DATABASE_URL` at a
scratch database before running; its schema is dropped and recreated for every test.

```bash
cd backend
export DATABASE_URL=postgresql+asyncpg://homehelper:homehelper@localhost:5432/homehelper_test
python -m pytest
```

External services (Firebase token verification, and later Open Food Facts / retailer APIs) are
mocked in tests — no real network calls.

## Linting

```bash
cd backend
ruff check .
ruff format .
```

## Configuration

All configuration is via environment variables (`pydantic-settings`, see
`backend/app/core/config.py`). See `.env.example` for the full list. Firebase Admin SDK
credentials should come from Application Default Credentials or
`GOOGLE_APPLICATION_CREDENTIALS` in any real deployment — `FIREBASE_CREDENTIALS_PATH` pointing at
a local key file is for local development only, and that path must never be committed.

## Windows development

Use Docker Compose (above) — the backend, database, and migrations all run inside Linux
containers, so there are no Windows-specific build steps.
