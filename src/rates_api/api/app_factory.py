"""
API de solo lectura de la tasa BCV.

- ``GET /health``: sin token; solo dice que el servicio está vivo.
- ``GET /v1/rates/current``: tasa vigente por par (+ las anunciadas que aún no rigen).
- ``GET /v1/rates/history?since_id=N&limit=M``: historial incremental.
- ``GET /v1/convert?amount=8&from=USD&to=VES[&date=2026-11-20]``: convierte con la tasa vigente (hoy o ese día).
- ``GET /bcv/current`` y ``/bcv/history``: compatibles con la API de legacy API, para migrar a Client B
  cambiando solo la URL.
"""

from collections.abc import Callable
from datetime import date
from contextlib import AbstractAsyncContextManager
from decimal import Decimal, InvalidOperation
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from rates_api.api.api_deps import ApiDeps
from rates_api.api.rate_serializer import conversion_to_json, current_to_json, rate_to_json
from rates_api.application.get_rate_history import MAX_LIMIT
from rates_api.domain.currency_code import CurrencyCode
from rates_api.domain.domain_error import DomainError
from rates_api.domain.rate_not_available import RateNotAvailable

DEFAULT_HISTORY_LIMIT = 1000
MAX_AMOUNT_TEXT_LENGTH = 32

Lifespan = Callable[[FastAPI], AbstractAsyncContextManager[None]]


def create_app(deps: ApiDeps, lifespan: Lifespan | None = None) -> FastAPI:
    # Sin documentación pública: la API no se anuncia.
    app = FastAPI(title="rates_api", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

    def authorized_client(authorization: str = Header(default="")) -> str:
        client = deps.tokens.client_for(authorization)
        if client is None:
            raise HTTPException(status_code=401, detail="Unauthorized")
        return client

    @app.exception_handler(RateNotAvailable)
    async def rate_not_available(_: Request, error: RateNotAvailable) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(DomainError)
    async def invalid_input(_: Request, error: DomainError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    async def current() -> dict[str, Any]:
        return current_to_json(await deps.current_rates.run(deps.provider))

    async def history(since_id: int = Query(0, ge=0),
                      limit: int = Query(DEFAULT_HISTORY_LIMIT, ge=1, le=MAX_LIMIT)) -> dict[str, Any]:
        rows = await deps.history.run(since_id, limit)
        return {"since_id": since_id, "rows": [rate_to_json(rate) for rate in rows], "has_more": len(rows) == limit}

    @app.get("/v1/convert", dependencies=[Depends(authorized_client)])
    async def convert(amount: str = Query(..., max_length=MAX_AMOUNT_TEXT_LENGTH),
                      from_code: str = Query(..., alias="from", min_length=3, max_length=3),
                      to_code: str = Query(..., alias="to", min_length=3, max_length=3),
                      on: date | None = Query(None, alias="date")) -> dict[str, Any]:
        conversion = await deps.convert.run(_decimal(amount), CurrencyCode(from_code), CurrencyCode(to_code),
                                            deps.provider, on)
        return conversion_to_json(conversion)

    for path in ("/v1/rates/current", "/bcv/current"):
        app.add_api_route(path, current, methods=["GET"], dependencies=[Depends(authorized_client)])
    for path in ("/v1/rates/history", "/bcv/history"):
        app.add_api_route(path, history, methods=["GET"], dependencies=[Depends(authorized_client)])
    return app


def _decimal(text: str) -> Decimal:
    try:
        return Decimal(text.strip().replace(",", "."))
    except InvalidOperation as error:
        raise HTTPException(status_code=422, detail="amount must be a number, e.g. 8.50") from error
