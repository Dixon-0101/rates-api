"""Composition root: el único lugar que elige y arma las implementaciones concretas."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date, datetime

from fastapi import FastAPI
from psycopg_pool import AsyncConnectionPool

from rates_api.api.api_deps import ApiDeps
from rates_api.api.api_tokens import ApiTokens
from rates_api.api.app_factory import create_app
from rates_api.application.collect_rates import CollectRates
from rates_api.application.convert_amount import ConvertAmount
from rates_api.application.get_current_rates import GetCurrentRates
from rates_api.application.get_rate_history import GetRateHistory
from rates_api.application.import_publications import ImportPublications
from rates_api.config.settings import Settings
from rates_api.domain.value_date_rule import ValueDateRule
from rates_api.infrastructure.bcv.bcv_page_parser import PROVIDER, BcvPageParser
from rates_api.infrastructure.bcv.bcv_web_source import BcvWebSource
from rates_api.infrastructure.postgres.migration_runner import MigrationRunner
from rates_api.infrastructure.postgres.postgres_rate_repository import PostgresRateRepository
from rates_api.workers.collector_worker import CollectorWorker


@dataclass(frozen=True)
class Container:
    pool: AsyncConnectionPool
    migrations: MigrationRunner
    current_rates: GetCurrentRates
    history: GetRateHistory
    convert: ConvertAmount
    collector: CollectorWorker
    importer: ImportPublications


def build_container(settings: Settings) -> Container:
    # open=False: el pool se abre al arrancar (dentro del loop de asyncio), no al importar.
    pool = AsyncConnectionPool(settings.database_url, min_size=1, max_size=settings.database_pool_size, open=False)
    repository = PostgresRateRepository(pool)

    def today() -> date:
        # "Hoy" en Caracas: la fecha valor del BCV es una fecha venezolana.
        return datetime.now(settings.timezone).date()

    current_rates = GetCurrentRates(repository, ValueDateRule(), today)
    source = BcvWebSource(BcvPageParser(), settings.bcv_timeout_s)
    return Container(
        pool=pool,
        migrations=MigrationRunner(pool, settings.migrations_dir),
        current_rates=current_rates,
        history=GetRateHistory(repository),
        convert=ConvertAmount(current_rates),
        collector=CollectorWorker(CollectRates(source, repository), settings.bcv_interval_s),
        importer=ImportPublications(repository),
    )


def build_api(settings: Settings, container: Container) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        await container.pool.open()
        await container.migrations.run()
        try:
            yield
        finally:
            await container.pool.close()

    deps = ApiDeps(
        tokens=ApiTokens(settings.api_tokens),
        current_rates=container.current_rates,
        history=container.history,
        convert=container.convert,
        provider=PROVIDER,
    )
    return create_app(deps, lifespan)
