-- Historial de tasas publicadas (nunca se edita: una corrección es otra publicación).
-- Ambos sentidos (USD→VES = Bs por dólar; VES→USD = su inverso): convertir es siempre multiplicar.
CREATE TABLE exchange_rates (
    id             bigserial      PRIMARY KEY,
    provider       text           NOT NULL,
    from_currency  char(3)        NOT NULL CHECK (from_currency ~ '^[A-Z]{3}$'),
    to_currency    char(3)        NOT NULL CHECK (to_currency ~ '^[A-Z]{3}$'),
    rate           numeric(30,16) NOT NULL CHECK (rate > 0),
    -- «Fecha Valor»: desde cuándo rige.
    effective_date date           NOT NULL,
    published_at   timestamptz,
    fetched_at     timestamptz    NOT NULL DEFAULT now(),
    -- bcv_web | bcv_xls
    source         text           NOT NULL,
    CONSTRAINT uq_exchange_rates_publication UNIQUE (provider, from_currency, to_currency, effective_date, rate)
);

CREATE INDEX ix_exchange_rates_pair_date ON exchange_rates (provider, from_currency, to_currency, effective_date);
