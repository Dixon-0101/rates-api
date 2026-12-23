from rates_api.domain.domain_error import DomainError


class RateNotAvailable(DomainError):
    """No hay tasa vigente para el par pedido (moneda desconocida o sin publicaciones)."""

    def __init__(self, from_code: str, to_code: str) -> None:
        super().__init__(f"No current rate for {from_code} -> {to_code}")
        self.from_code = from_code
        self.to_code = to_code
