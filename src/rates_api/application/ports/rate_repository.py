from abc import ABC, abstractmethod
from datetime import date

from rates_api.domain.exchange_rate import ExchangeRate
from rates_api.domain.rate_publication import RatePublication


class RateRepository(ABC):
    """Historial de tasas publicadas (nunca se editan: una corrección es otra publicación)."""

    @abstractmethod
    async def save(self, publication: RatePublication) -> int:
        """Guarda la publicación en ambos sentidos. Devuelve cuántas filas NUEVAS entraron (idempotente)."""

    @abstractmethod
    async def rates_since(self, provider: str, since: date) -> list[ExchangeRate]:
        """Tasas del proveedor con fecha valor ≥ ``since`` (incluye las anunciadas a futuro)."""

    @abstractmethod
    async def history(self, since_id: int, limit: int) -> list[ExchangeRate]:
        """Tasas con id > ``since_id``, en orden de id, para que otros sistemas copien el historial."""
