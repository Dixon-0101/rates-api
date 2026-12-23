# rates_api — Official BCV exchange-rate API

[Español](README.md) · **English**

Self-hosted service that collects the **official BCV rate** from its public website, stores it in PostgreSQL with its **value date**, and exposes it through an HTTP API with per-client authentication.

It includes an automatic collector, incremental history, currency conversion, the value-date rule (a rate applies from its value date onward; next-day announced rates stay separate until they take effect), and historical file import.

## Features

- **Automatic collector:** reads the public BCV page every `BCV_INTERVAL_S` seconds.
- **Value-date rule:** distinguishes the rate in force today from the announced one not yet effective.
- **Incremental history:** queries by `since_id` and `limit`.
- **Conversion:** between USD, VES and EUR using the current rate (or a given date).
- **Per-client tokens:** multiple clients with independent tokens (`Authorization: Bearer <token>`), constant-time comparison.
- **Historical import:** loads BCV `.xls` files with `import-xls`.
- **FastAPI + PostgreSQL + Docker**, with automatic migrations on startup.
- **Quiet API:** public `/docs` and `/openapi.json` are disabled.

## Endpoints

| method | path | token | description |
|---|---|---|---|
| GET | `/health` | no | service status (`{"status":"ok"}`) |
| GET | `/v1/rates/current` | yes | current rate and announced rates |
| GET | `/v1/rates/history?since_id=0&limit=100` | yes | incremental history |
| GET | `/v1/convert?amount=8&from=USD&to=VES` | yes | conversion (optional `&date=YYYY-MM-DD`) |
| GET | `/bcv/current` | yes | backward-compatible alias |
| GET | `/bcv/history` | yes | backward-compatible alias |

Tokens are sent in the header:

```bash
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8010/v1/rates/current
```

## Quick start

Requirements: Docker + Docker Compose.

```bash
cp .env.example .env
# Edit .env: POSTGRES_PASSWORD and API_TOKENS (client:token, minimum 24 characters)
docker compose up -d --build
curl http://127.0.0.1:8010/health
```

Database, collector and API start together. Migrations run automatically.

To import historical BCV `.xls` files (optional):

```bash
mkdir -p bcv_xls   # copy the .xls files downloaded from BCV here
./scripts/import-xls.sh
```

## Configuration

| variable | default | description |
|---|---|---|
| `POSTGRES_PASSWORD` | — (required in Docker) | PostgreSQL password |
| `DATABASE_URL` | — | PostgreSQL URL (built by `compose.yaml` in Docker) |
| `API_TOKENS` | — (required for `serve`) | `client:token,client2:token2` (tokens ≥24 chars) |
| `BCV_INTERVAL_S` | `900` | BCV page polling interval |
| `BCV_TIMEOUT_S` | `30` | HTTP timeout to BCV |
| `TIMEZONE` | `America/Caracas` | timezone for dates |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING` or `ERROR` |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | API address inside the container |

## Scripts

- `./scripts/restart-rates.sh` — rebuild and start the stack
- `./scripts/logs-rates.sh` — live logs for collector and API
- `./scripts/stop-rates.sh` — stop the stack (keeps `rates_data` volume)
- `./scripts/import-xls.sh` — import historical `.xls` from `bcv_xls/`
- `./scripts/test-integration.sh` — integration tests with a disposable PostgreSQL

## Tests

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
```

Tests marked `integration` need a disposable PostgreSQL (`./scripts/test-integration.sh`).

## Project structure

```
src/rates_api/
  api/             FastAPI: routes, tokens, serialization
  application/     Use cases: collect, import, current rates, history, convert
  config/          Settings from environment
  domain/          Currency, rate, conversion, value-date rule
  infrastructure/  BCV readers (web and XLS), Postgres, migrations
  workers/         Collector worker
migrations/        Initial SQL migration
tests/             Unit, API and integration tests
scripts/           Operations and test scripts
```

## Notes

- This project reads the public BCV website to obtain the official rate; it is not affiliated with BCV.
- BCV `.xls` files are not included in the repository: import them locally if you want historical data.
- FastAPI's automatic documentation (Swagger/OpenAPI, the standard for describing REST APIs) is disabled; the service exposes `GET /health` and requires tokens for everything else.

## License

MIT — see [LICENSE](LICENSE).
