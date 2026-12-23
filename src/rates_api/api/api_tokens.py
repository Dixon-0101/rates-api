import hmac

MIN_TOKEN_LENGTH = 24


class ApiTokens:
    """
    Un token por cliente (client_a, client_b…): se puede revocar uno sin afectar a los demás.
    La comparación es en tiempo constante.
    """

    def __init__(self, tokens_by_client: dict[str, str]) -> None:
        if not tokens_by_client:
            raise ValueError("At least one API token is required")
        short = [client for client, token in tokens_by_client.items() if len(token) < MIN_TOKEN_LENGTH]
        if short:
            raise ValueError(f"API tokens shorter than {MIN_TOKEN_LENGTH} chars for: {', '.join(short)}")
        self._tokens = {client: token.encode() for client, token in tokens_by_client.items()}

    def client_for(self, authorization: str) -> str | None:
        """Nombre del cliente dueño del token del encabezado ``Authorization: Bearer …``; None si no es válido."""
        given = authorization.removeprefix("Bearer ").strip().encode()
        if not given:
            return None
        matches = [client for client, token in self._tokens.items() if hmac.compare_digest(given, token)]
        return matches[0] if matches else None
