from datetime import date

from rates_api.domain.exchange_rate import ExchangeRate


class ValueDateRule:
    """
    Regla de la «Fecha Valor» del BCV : cada tasa rige desde su fecha
    valor. Hacia las 4 PM el BCV anuncia la del siguiente día hábil (el viernes, la del lunes), que todavía
    NO se aplica; sábado y domingo rige la del viernes.

    vigente(hoy) = la publicación con la mayor fecha valor ≤ hoy; si hay dos para la misma fecha
    (corrección), la leída más tarde.
    """

    def current(self, rates: list[ExchangeRate], today: date) -> ExchangeRate | None:
        applicable = [rate for rate in rates if rate.effective_date <= today]
        return max(applicable, key=self._recency, default=None)

    def announced(self, rates: list[ExchangeRate], today: date) -> ExchangeRate | None:
        """La anunciada que todavía no rige (fecha valor futura), si hay."""
        future = [rate for rate in rates if rate.effective_date > today]
        return max(future, key=self._recency, default=None)

    @staticmethod
    def _recency(rate: ExchangeRate) -> tuple[date, object, int]:
        return (rate.effective_date, rate.fetched_at, rate.id)
