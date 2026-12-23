from abc import ABC, abstractmethod

from rates_api.domain.rate_publication import RatePublication


class RateSource(ABC):
    """Fuente de tasas (el BCV). Interfaz para poder probar sin red con una fuente falsa."""

    @property
    @abstractmethod
    def provider(self) -> str:
        """Nombre estable del proveedor ("bcv"): se guarda con cada tasa."""

    @abstractmethod
    async def fetch_latest(self) -> RatePublication:
        """Lee la publicación más reciente. Lanza un error si la fuente no responde o cambió de formato."""
