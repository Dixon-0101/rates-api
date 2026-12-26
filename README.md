# rates_api — API de tasas oficiales del BCV

**Español** · [English](README.en.md)

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)
![PostgreSQL 17](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![License MIT](https://img.shields.io/badge/license-MIT-green)

Servicio autoalojado que recolecta la **tasa oficial del BCV** desde su sitio público, la guarda en PostgreSQL con su **fecha valor** y la expone mediante una API HTTP con autenticación por cliente.

Incluye recolector automático, historial incremental, conversión entre monedas, regla de fecha valor (una tasa rige desde su fecha valor; las anunciadas para el día siguiente quedan separadas hasta que rigen) e importación de archivos históricos del BCV.

> **Caso completo en el portafolio:** [me.deprecadoporia.com/proyectos/rates-api](https://me.deprecadoporia.com/proyectos/rates-api)

## Por qué importa

- El BCV publica sus tasas en una página web, no como API, y una tasa anunciada para el día siguiente **no rige hasta su fecha valor**.
- `rates_api` la recolecta cada 15 minutos, separa la tasa vigente de la anunciada y la sirve como JSON con historial incremental y conversión, para que un bot, una tienda o un sistema contable no calcule con la tasa equivocada.
- Se autoaloja con Docker, aplica migraciones al iniciar y protege cada cliente con su propio token.

## Demo

![Demo de rates_api: health, tasa vigente y anunciada, conversión](docs/assets/demo.gif)

Salida real del 25-dic-2026 con la instancia local:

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

La regla de fecha valor en la práctica: el 25-dic-2026 la tasa vigente era la del 23-dic (`948.9664` Bs/USD) y la anunciada para el 28-dic (`949.2226`) viajaba separada en `announced`.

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

## Arquitectura

```mermaid
flowchart LR
    BCV["Sitio público del BCV"] -->|cada BCV_INTERVAL_S| COL["Recolector (worker)"]
    XLS["Archivos .xls históricos"] --> IMP["Importador import-xls"]
    COL --> DB[("PostgreSQL")]
    IMP --> DB
    DB --> API["API FastAPI con auth por cliente"]
    API -->|Bearer token| CLI["Bots, tiendas, sistemas contables"]
```

## Características

- **Recolector automático:** lee la página pública del BCV cada `BCV_INTERVAL_S` segundos.
- **Regla de Fecha Valor:** distingue la tasa vigente hoy de la anunciada que aún no entra en vigor.
- **Historial incremental:** consultas por `since_id` y `limit`.
- **Conversión:** entre USD, VES y EUR con la tasa vigente (o la de una fecha dada).
- **Tokens por cliente:** varios clientes con tokens independientes (`Authorization: Bearer <token>`), comparación en tiempo constante.
- **Importación histórica:** carga archivos `.xls` publicados por el BCV con `import-xls`.
- **FastAPI + PostgreSQL + Docker**, con migraciones automáticas al iniciar.
- **API silenciosa:** sin `/docs` ni `/openapi.json` públicos.

## Endpoints

| método | ruta | token | descripción |
|---|---|---|---|
| GET | `/health` | no | estado del servicio (`{"status":"ok"}`) |
| GET | `/v1/rates/current` | sí | tasa vigente y tasas anunciadas |
| GET | `/v1/rates/history?since_id=0&limit=100` | sí | historial incremental |
| GET | `/v1/convert?amount=8&from=USD&to=VES` | sí | conversión (opcional `&date=YYYY-MM-DD`) |
| GET | `/bcv/current` | sí | alias compatible con versiones anteriores |
| GET | `/bcv/history` | sí | alias compatible con versiones anteriores |

Los tokens se envían en el encabezado:

```bash
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8010/v1/rates/current
```

## Inicio rápido

Requisitos: Docker + Docker Compose.

```bash
cp .env.example .env
# Edita .env: POSTGRES_PASSWORD y API_TOKENS (cliente:token, mínimo 24 caracteres)
docker compose up -d --build
curl http://127.0.0.1:8010/health
```

La base de datos, el recolector y la API arrancan juntos. Las migraciones se aplican automáticamente.

Para importar el historial de archivos `.xls` del BCV (opcional):

```bash
mkdir -p bcv_xls   # copia aquí los archivos .xls descargados del BCV
./scripts/import-xls.sh
```

## Configuración

| variable | default | descripción |
|---|---|---|
| `POSTGRES_PASSWORD` | — (obligatoria en Docker) | contraseña de PostgreSQL |
| `DATABASE_URL` | — | URL de PostgreSQL (en Docker la arma `compose.yaml`) |
| `API_TOKENS` | — (obligatoria para `serve`) | `cliente:token,cliente2:token2` (tokens de ≥24 caracteres) |
| `BCV_INTERVAL_S` | `900` | intervalo de lectura de la página del BCV |
| `BCV_TIMEOUT_S` | `30` | timeout HTTP contra el BCV |
| `TIMEZONE` | `America/Caracas` | zona horaria para fechas |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING` o `ERROR` |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | dirección de la API dentro del contenedor |

## Scripts

- `./scripts/restart-rates.sh` — reconstruye y levanta el stack
- `./scripts/logs-rates.sh` — logs en vivo de collector y API
- `./scripts/stop-rates.sh` — detiene el stack (conserva el volumen `rates_data`)
- `./scripts/import-xls.sh` — importa `.xls` históricos desde `bcv_xls/`
- `./scripts/test-integration.sh` — pruebas de integración con PostgreSQL desechable

## Pruebas

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
```

Las pruebas marcadas como `integration` requieren PostgreSQL desechable (`./scripts/test-integration.sh`).

## Estructura del proyecto

```
src/rates_api/
  api/             FastAPI: rutas, tokens, serialización
  application/     Casos de uso: recolectar, importar, tasas actuales, historial, convertir
  config/          Settings desde entorno
  domain/          Monedas, tasa, conversión, regla de fecha valor
  infrastructure/  Lectura BCV (web y XLS), Postgres, migraciones
  workers/         Worker del recolector
migrations/        Migración SQL inicial
tests/             Pruebas unitarias, de API e integración
scripts/           Scripts operativos y de pruebas
```

## Notas

- Este proyecto consulta la página pública del BCV para obtener la tasa oficial; no está afiliado al BCV.
- No se incluyen archivos `.xls` del BCV en el repositorio: se importan localmente si se desea cargar historial.
- La documentación automática de FastAPI (Swagger/OpenAPI, el estándar para describir APIs REST) está desactivada; la API expone `GET /health` y requiere tokens para el resto.

## Licencia

MIT — ver [LICENSE](LICENSE).
