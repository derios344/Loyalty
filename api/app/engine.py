import httpx

from app.config import settings


class EngineUnavailable(Exception):
    """El motor no responde o falló internamente."""


class EngineRejected(Exception):
    """El motor entendió el pedido y lo rechazó."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def _error_message(response: httpx.Response) -> str:
    try:
        return response.json()["error"]
    except (ValueError, KeyError, TypeError):
        return response.text or "request rejected by points engine"


def _post(path: str, payload: dict) -> dict:
    try:
        response = httpx.post(
            f"{settings.engine_url}{path}",
            json=payload,
            timeout=settings.engine_timeout_seconds,
        )
    except httpx.HTTPError as exc:
        raise EngineUnavailable(str(exc)) from exc

    if response.status_code >= 500:
        raise EngineUnavailable(f"engine returned {response.status_code}")
    if response.status_code >= 400:
        raise EngineRejected(response.status_code, _error_message(response))
    return response.json()


def calculate_points(amount_cents: int, cents_per_point: int) -> int:
    data = _post(
        "/calculate",
        {"amount_cents": amount_cents, "rule": {"cents_per_point": cents_per_point}},
    )
    return int(data["points"])


def validate_redeem(balance: int, cost: int) -> int:
    """Devuelve el saldo resultante, o lanza EngineRejected si no alcanza."""
    data = _post("/redeem/validate", {"balance": balance, "cost": cost})
    return int(data["new_balance"])