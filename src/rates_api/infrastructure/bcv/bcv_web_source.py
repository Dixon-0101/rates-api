import ssl
from pathlib import Path

import httpx

from rates_api.application.ports.rate_source import RateSource
from rates_api.domain.rate_publication import RatePublication
from rates_api.infrastructure.bcv.bcv_page_parser import PROVIDER, BcvPageParser

BCV_URL = "https://www.bcv.org.ve/"
# El servidor del BCV no envía el certificado intermedio: se verifica el TLS con la cadena pública guardada.
CHAIN_PEM = Path(__file__).resolve().parent / "certs" / "bcv-org-ve-chain.pem"
USER_AGENT = "Mozilla/5.0 (rates_api; tasa BCV)"


class BcvWebSource(RateSource):
    """Lee la tasa publicada en la portada del BCV, con el TLS verificado."""

    def __init__(self, parser: BcvPageParser, timeout_s: float) -> None:
        self._parser = parser
        self._timeout_s = timeout_s

    @property
    def provider(self) -> str:
        return PROVIDER

    async def fetch_latest(self) -> RatePublication:
        tls = ssl.create_default_context(cafile=str(CHAIN_PEM))
        # trust_env=False: no pasar por proxies del entorno (el TLS se verifica contra el BCV mismo).
        async with httpx.AsyncClient(verify=tls, timeout=self._timeout_s, trust_env=False) as client:
            response = await client.get(BCV_URL, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
        return self._parser.parse(response.text)
