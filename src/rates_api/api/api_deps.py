from dataclasses import dataclass

from rates_api.api.api_tokens import ApiTokens
from rates_api.application.convert_amount import ConvertAmount
from rates_api.application.get_current_rates import GetCurrentRates
from rates_api.application.get_rate_history import GetRateHistory


@dataclass(frozen=True)
class ApiDeps:
    """Lo que necesita la API HTTP: los tokens y los casos de uso (nada de infraestructura)."""

    tokens: ApiTokens
    current_rates: GetCurrentRates
    history: GetRateHistory
    convert: ConvertAmount
    provider: str
