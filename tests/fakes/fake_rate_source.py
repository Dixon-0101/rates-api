from rates_api.application.ports.rate_source import RateSource
from rates_api.domain.rate_publication import RatePublication


class FakeRateSource(RateSource):
    """Fuente falsa: devuelve la publicación indicada o lanza el error indicado."""

    def __init__(self, result: RatePublication | Exception) -> None:
        self._result = result

    @property
    def provider(self) -> str:
        return "bcv"

    async def fetch_latest(self) -> RatePublication:
        if isinstance(self._result, Exception):
            raise self._result
        return self._result
