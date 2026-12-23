import logging

from rates_api.application.ports.rate_repository import RateRepository
from rates_api.application.ports.rate_source import RateSource

logger = logging.getLogger(__name__)


class CollectRates:
    """Caso de uso: lee la publicación más reciente de una fuente y guarda lo nuevo."""

    def __init__(self, source: RateSource, repository: RateRepository) -> None:
        self._source = source
        self._repository = repository

    async def run(self) -> int:
        publication = await self._source.fetch_latest()
        new_rows = await self._repository.save(publication)
        if new_rows:
            logger.info(
                "New %s publication: value date %s, %d rows",
                self._source.provider, publication.effective_date, new_rows,
            )
        return new_rows
