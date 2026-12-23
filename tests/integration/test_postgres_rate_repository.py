"""Contra un PostgreSQL real (scripts/test-integration.sh)."""

import os
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from psycopg_pool import AsyncConnectionPool

from rates_api.application.get_current_rates import GetCurrentRates
from rates_api.domain.value_date_rule import ValueDateRule
from rates_api.infrastructure.postgres.migration_runner import MigrationRunner
from rates_api.infrastructure.postgres.postgres_rate_repository import PostgresRateRepository
from tests.support import publication

pytestmark = pytest.mark.integration
MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"
FRIDAY, MONDAY = date(2026, 11, 20), date(2026, 11, 23)


@pytest.fixture
async def pool():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("TEST_DATABASE_URL is required: run scripts/test-integration.sh")
    pool = AsyncConnectionPool(url, min_size=1, max_size=2, open=False)
    await pool.open()
    await MigrationRunner(pool, MIGRATIONS).run()
    async with pool.connection() as connection:
        await connection.execute("TRUNCATE exchange_rates RESTART IDENTITY")
    yield pool
    await pool.close()


async def test_migrations_run_only_once(pool):
    await MigrationRunner(pool, MIGRATIONS).run()
    async with pool.connection() as connection:
        cursor = await connection.execute("SELECT count(*) FROM schema_migrations")
        assert (await cursor.fetchone())[0] == 1


async def test_saves_both_directions_exactly_and_ignores_repeats(pool):
    repository = PostgresRateRepository(pool)

    assert await repository.save(publication(FRIDAY, "918.7662", "1009.07172979")) == 4
    assert await repository.save(publication(FRIDAY, "918.7662", "1009.07172979")) == 0

    rates = {rate.pair: rate.rate for rate in await repository.rates_since("bcv", FRIDAY)}
    assert rates[("USD", "VES")] == Decimal("918.7662")
    assert rates[("VES", "USD")] == (Decimal(1) / Decimal("918.7662")).quantize(Decimal("1e-16"))


async def test_a_correction_for_the_same_value_date_is_a_new_row(pool):
    repository = PostgresRateRepository(pool)
    await repository.save(publication(FRIDAY, "918.7662"))
    assert await repository.save(publication(FRIDAY, "918.80")) == 2


async def test_current_rates_follow_the_value_date_rule_on_real_data(pool):
    repository = PostgresRateRepository(pool)
    await repository.save(publication(FRIDAY, "918.7662"))
    await repository.save(publication(MONDAY, "925.10"))

    sunday = await GetCurrentRates(repository, ValueDateRule(), lambda: date(2026, 11, 22)).run("bcv")
    monday = await GetCurrentRates(repository, ValueDateRule(), lambda: MONDAY).run("bcv")

    usd = lambda snapshot: next(r for r in snapshot.current if r.pair == ("USD", "VES"))  # noqa: E731
    assert usd(sunday).rate == Decimal("918.7662")
    assert usd(monday).rate == Decimal("925.10")


async def test_history_is_ordered_and_incremental(pool):
    repository = PostgresRateRepository(pool)
    await repository.save(publication(FRIDAY, "918.7662", "1009.07172979"))

    first = await repository.history(0, 3)
    rest = await repository.history(first[-1].id, 10)

    assert [rate.id for rate in first] == [1, 2, 3]
    assert [rate.id for rate in rest] == [4]


async def test_database_rejects_non_positive_rates(pool):
    async with pool.connection() as connection:
        with pytest.raises(Exception, match="check constraint"):
            await connection.execute(
                "INSERT INTO exchange_rates (provider, from_currency, to_currency, rate, effective_date, source) "
                "VALUES ('bcv', 'USD', 'VES', 0, '2026-11-20', 'test')"
            )
