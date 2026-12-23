from datetime import date
from decimal import Decimal

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from rates_api.application.ports.rate_repository import RateRepository
from rates_api.domain.currency_code import CurrencyCode
from rates_api.domain.exchange_rate import ExchangeRate
from rates_api.domain.rate_publication import RatePublication

INVERSE_PLACES = Decimal("1e-16")
COLUMNS = "id, provider, from_currency, to_currency, rate, effective_date, source, published_at, fetched_at"
INSERT = (
    "INSERT INTO exchange_rates (provider, from_currency, to_currency, rate, effective_date, published_at, source) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s) "
    "ON CONFLICT ON CONSTRAINT uq_exchange_rates_publication DO NOTHING"
)


class PostgresRateRepository(RateRepository):
    """Tasas en PostgreSQL. Guardar es idempotente: la misma publicación leída dos veces no se duplica."""

    def __init__(self, pool: AsyncConnectionPool) -> None:
        self._pool = pool

    async def save(self, publication: RatePublication) -> int:
        new_rows = 0
        async with self._pool.connection() as connection, connection.transaction():
            for code, rate in publication.rates_to_base.items():
                for from_code, to_code, value in _both_directions(code, publication.base, rate):
                    cursor = await connection.execute(INSERT, (
                        publication.provider, from_code.value, to_code.value, value,
                        publication.effective_date, publication.published_at, publication.source,
                    ))
                    new_rows += cursor.rowcount
        return new_rows

    async def rates_since(self, provider: str, since: date) -> list[ExchangeRate]:
        return await self._select(
            f"SELECT {COLUMNS} FROM exchange_rates WHERE provider = %s AND effective_date >= %s", (provider, since),
        )

    async def history(self, since_id: int, limit: int) -> list[ExchangeRate]:
        return await self._select(
            f"SELECT {COLUMNS} FROM exchange_rates WHERE id > %s ORDER BY id LIMIT %s", (since_id, limit),
        )

    async def _select(self, query: str, params: tuple) -> list[ExchangeRate]:
        async with self._pool.connection() as connection:
            cursor = connection.cursor(row_factory=dict_row)
            await cursor.execute(query, params)
            return [_to_rate(row) for row in await cursor.fetchall()]


def _both_directions(code: CurrencyCode, base: CurrencyCode, rate: Decimal):
    yield code, base, rate
    yield base, code, (Decimal(1) / rate).quantize(INVERSE_PLACES)


def _to_rate(row: dict) -> ExchangeRate:
    return ExchangeRate(
        id=row["id"],
        provider=row["provider"],
        from_code=CurrencyCode(row["from_currency"]),
        to_code=CurrencyCode(row["to_currency"]),
        rate=row["rate"],
        effective_date=row["effective_date"],
        source=row["source"],
        published_at=row["published_at"],
        fetched_at=row["fetched_at"],
    )
