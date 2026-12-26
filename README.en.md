# rates_api — Official BCV exchange-rate API

[Español](README.md) · **English**

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)
![PostgreSQL 17](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![License MIT](https://img.shields.io/badge/license-MIT-green)

Self-hosted service that collects the **official BCV rate** from its public website, stores it in PostgreSQL with its **value date**, and exposes it through an HTTP API with per-client authentication.

It includes an automatic collector, incremental history, currency conversion, the value-date rule (a rate applies from its value date onward; next-day announced rates stay separate until they take effect), and historical file import.

> **Full case study on my portfolio:** [me.deprecadoporia.com/proyectos/rates-api](https://me.deprecadoporia.com/proyectos/rates-api)

## Why it matters

- BCV publishes rates on a web page, not as an API, and a rate announced for the next day **does not apply until its value date**.
- `rates_api` collects it every 15 minutes, separates the current rate from the announced one, and serves it as JSON with incremental history and conversion, so a bot, store or accounting system never settles with the wrong rate.
- It is self-hosted with Docker, runs migrations on startup, and protects every client with its own token.

## Demo

![rates_api demo: health, current and announced rates, conversion](docs/assets/demo.gif)

Real output from 2026-12-25 against the local instance:

```bash
curl -s -H "Authorization: Bearer $TOKEN" \
  http://127.0.0.1:8010/v1/rates/current \
  | jq '{today,
         current_usd: (.current[] | select(.from=="USD") | {rate: (.rate|tonumber), effective_date}),
         announced_usd: (.announced[] | select(.from=="USD") | {rate: (.rate|tonumber), effective_date})}'
```

```json
{
  "today": "2026-12-25",
  "current_usd": {
    "rate": 948.9664,
    "effective_date": "2026-12-23"
  },
  "announced_usd": {
    "rate": 949.2226,
    "effective_date": "2026-12-28"
  }
}
```

The value-date rule in practice: on 2026-12-25 the current rate was the one effective on 2026-12-23 (`948.9664` VES/USD), while the one announced for 2026-12-28 (`949.2226`) traveled separately in `announced`.

```bash
curl -s -H "Authorization: Bearer $TOKEN" \
  "http://127.0.0.1:8010/v1/convert?amount=8&from=USD&to=VES" | jq .
```

```json
{
  "amount": "8",
  "from": "USD",
  "to": "VES",
  "rate": "948.9664000000000000",
  "converted": "7591.73",
  "effective_date": "2026-12-23",
  "via_intermediate_currency": false,
  "provider": "bcv"
}
```

## Architecture

```mermaid
flowchart LR
    BCV["Public BCV website"] -->|every BCV_INTERVAL_S| COL["Collector (worker)"]
    XLS["Historical .xls files"] --> IMP["import-xls importer"]
    COL --> DB[("PostgreSQL")]
    IMP --> DB
    DB --> API["FastAPI service with per-client auth"]
    API -->|Bearer token| CLI["Bots, stores, accounting systems"]
```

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
