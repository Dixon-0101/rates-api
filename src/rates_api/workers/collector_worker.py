import asyncio
import logging
from collections.abc import Awaitable, Callable

from rates_api.application.collect_rates import CollectRates

logger = logging.getLogger(__name__)


class CollectorWorker:
    """Lee el BCV cada ``interval_s``. Un fallo (BCV caído, página cambiada) se registra y se reintenta luego."""

    def __init__(
        self,
        collect: CollectRates,
        interval_s: float,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._collect = collect
        self._interval_s = interval_s
        self._sleep = sleep

    async def run_forever(self) -> None:
        while True:
            await self.run_once()
            await self._sleep(self._interval_s)

    async def run_once(self) -> None:
        try:
            await self._collect.run()
        # El BCV caído no debe tumbar el servicio: se avisa en el log y se intenta en la próxima vuelta.
        except Exception as error:  # noqa: BLE001
            logger.warning("Could not collect BCV rates: %s: %s", type(error).__name__, error)
