from collections.abc import Iterable

from rates_api.application.ports.rate_repository import RateRepository
from rates_api.domain.rate_publication import RatePublication


class ImportPublications:
    """Caso de uso: carga publicaciones históricas (p. ej. los .xls del BCV). Lo repetido se ignora."""

    def __init__(self, repository: RateRepository) -> None:
        self._repository = repository

    async def run(self, publications: Iterable[RatePublication]) -> int:
        new_rows = 0
        for publication in publications:
            new_rows += await self._repository.save(publication)
        return new_rows
