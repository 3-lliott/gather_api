# Gather API

[![CI](https://github.com/3-lliott/gather_api/actions/workflows/ci.yml/badge.svg)](https://github.com/3-lliott/gather_api/actions/workflows/ci.yml)

A REST API for church administrators and ministry leaders to manage volunteer records, ministries, memberships, ministry polls, and named poll results.

**Live API:** https://gather-api-e9lc.onrender.com  
**Interactive documentation:** https://gather-api-e9lc.onrender.com/docs  
**API design:** [API_DESIGN.md](API_DESIGN.md)  
**Entity relationship diagram:** [docs/ER_DIAGRAM.md](docs/ER_DIAGRAM.md)

## Features

- JWT authentication with admin and ministry-leader roles.
- Separate login users and volunteer people records.
- Nigerian phone-number normalization and duplicate prevention.
- People search, status filtering, and pagination.
- Ministry management and many-to-many volunteer membership.
- Polls with 2–5 options and a recipient snapshot at creation time.
- Poll answers can be changed without counting a person twice.
- Results show vote counts, names of voters, and people still awaiting.
- SQLAlchemy persistence and Alembic migrations.
- PostgreSQL deployment, Docker, Docker Compose, and GitHub Actions CI.

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Docker Desktop (optional, for the local PostgreSQL Compose setup)

## Local setup

1. Clone the repository and enter the project directory:

   ```powershell
   git clone https://github.com/3-lliott/gather_api.git
   cd gather_api
   ```

2. Install dependencies:

   ```powershell
   uv sync
   ```

3. Create your local environment file from the example:

   ```powershell
   Copy-Item .env.example .env
   ```

4. Set `SECRET_KEY` in `.env`. For local SQLite development, the default database URL can be `sqlite:///./gather.db`. Never commit `.env` or share its secrets.

5. Apply migrations and start the API:

   ```powershell
   uv run alembic upgrade head
   uv run uvicorn gather_api.main:app --reload
   ```

The API is available at http://127.0.0.1:8000 and Swagger UI at http://127.0.0.1:8000/docs.

## PostgreSQL with Docker Compose

Start the API and PostgreSQL:

```powershell
docker compose up --build
```

Compose configures a local development database. Its credentials are for local development only. Do not reuse them in production.

## Seed data

The CLI command loads demo data into the configured database:

```powershell
uv run gather seed
```

The seed command is designed to refuse a second run against a database that already contains the seed data.

## Tests and code quality

Run the test suite:

```powershell
uv run pytest --cov=gather_api --cov-report=term-missing
uv run ruff check .
```

Tests use an isolated in-memory SQLite database and do not use your production database.

## Authentication

Log in through `POST /auth/login` with an email and password. Copy the returned JWT and use it as a bearer token in Swagger's Authorize dialog or in the `Authorization: Bearer <token>` header.

Only admins can create users and manage people. Ministry leaders can manage only ministries they lead.

## Deployment

The production service is hosted on Render and uses a managed PostgreSQL database. Render environment variables provide `DATABASE_URL` and `SECRET_KEY`; secrets are not stored in the repository. The Docker container runs Alembic migrations before starting Uvicorn.

## Project structure

```text
src/gather_api/   Application, configuration, models, schemas and CLI
alembic/          Database migrations
tests/            Automated tests
docs/             Database ER diagram
API_DESIGN.md     Endpoint reference and permissions
```

## License

This project was created as a backend engineering capstone.
