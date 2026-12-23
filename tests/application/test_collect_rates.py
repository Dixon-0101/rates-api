import logging
from datetime import date

from rates_api.application.collect_rates import CollectRates
from rates_api.workers.collector_worker import CollectorWorker
from tests.fakes.fake_rate_source import FakeRateSource
from tests.fakes.in_memory_rate_repository import InMemoryRateRepository
from tests.support import publication

FRIDAY = date(2026, 11, 20)


async def test_stores_both_directions_and_ignores_repeats():
    repository = InMemoryRateRepository()
    collect = CollectRates(FakeRateSource(publication(FRIDAY, "918.7662")), repository)

    assert await collect.run() == 2
    assert await collect.run() == 0
    assert len(repository.rates) == 2


async def test_worker_logs_failures_and_keeps_going(caplog):
    collect = CollectRates(FakeRateSource(ConnectionError("BCV down")), InMemoryRateRepository())
    worker = CollectorWorker(collect, interval_s=1)

    with caplog.at_level(logging.WARNING):
        await worker.run_once()

    assert "Could not collect BCV rates: ConnectionError: BCV down" in caplog.text
