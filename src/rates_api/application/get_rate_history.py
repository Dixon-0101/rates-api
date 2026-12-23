from rates_api.application.ports.rate_repository import RateRepository
from rates_api.domain.exchange_rate import ExchangeRate

MAX_LIMIT = 5000


class GetRateHistory:
    """Caso de uso: historial incremental (id > since_id), para que otros sistemas guarden su copia."""

    def __init__(self, repository: RateRepository) -> None:
        self._repository = repository

    async def run(self, since_id: int, limit: int) -> list[ExchangeRate]:
        return await self._repository.history(max(since_id, 0), min(max(limit, 1), MAX_LIMIT))
