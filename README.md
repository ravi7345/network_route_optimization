# Network Route Optimization API

FastAPI and PostgreSQL/pgRouting service for directed, latency-weighted network graphs.

## Project layout

`app/routes` registers route groups, `app/controllers` handles HTTP requests, `app/services` contains network operations, `app/schemas` validates API input, `app/models` defines database tables, `app/db` owns SQLAlchemy setup, and `app/config` contains settings.

## Start

```sh
docker compose up --build
```

API docs: http://localhost:8000/docs. The migration service enables pgRouting and creates the schema before the API starts. Configure `DATABASE_URL` for a different PostgreSQL instance.

Configuration can be loaded from AWS Secrets Manager or local `api.json`. Precedence is `DATABASE_URL` environment variable, then AWS secret, then local `api.json`, then the development default. Set `AWS_SECRET_ID` and optionally `AWS_REGION` to load a JSON object from Secrets Manager; AWS credentials use the standard AWS SDK credential chain (use an IAM role in AWS). The secret JSON uses the `database_url` key. For local development, copy `api.example.json` to `api.json` and edit it. `api.json` is excluded from Git.

## Endpoints

- `POST /nodes` `{ "name": "ServerA" }`
- `POST /edges` `{ "source": "ServerA", "destination": "ServerB", "latency": 12.5 }`
- `POST /routes/shortest` `{ "source": "ServerA", "destination": "ServerB" }`
- `GET /routes/history?source=ServerA&destination=ServerB&limit=100&date_from=2026-01-01T00:00:00Z`
- `GET /nodes`, `GET /edges`, `DELETE /nodes/{id}`, `DELETE /edges/{id}`
- `GET /health/live`, `GET /health/ready`

History includes valid no-path queries with `status: no_path` and null result fields. History records are snapshots and survive topology deletion. Node names are trimmed and case-sensitive. A node routed to itself has a zero-cost one-node path.

## Development

Install with `pip install -e '.[dev]'`; set `DATABASE_URL`, then run `alembic upgrade head` and `uvicorn app.main:app --reload`. Ruff and mypy checks run in CI. Use a pgRouting-enabled PostgreSQL instance for local operation.

Run API integration tests with `python -m pytest`. By default, tests connect to a separate disposable database, `routing_test_db`; override `TEST_DATABASE_URL` if needed. Tests clear their tables and should never target the application's `routing_db`.
