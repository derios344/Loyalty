import httpx
import pytest

from app import engine


def _response(status: int, body: dict) -> httpx.Response:
    return httpx.Response(status, json=body)


def test_calculate_points_parses_response(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _response(200, {"points": 12}))
    assert engine.calculate_points(125_000, 10_000) == 12


def test_insufficient_balance_is_rejected_with_409(monkeypatch):
    body = {"error": "insufficient balance: have 10, need 50"}
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _response(409, body))
    with pytest.raises(engine.EngineRejected) as exc:
        engine.validate_redeem(10, 50)
    assert exc.value.status_code == 409


def test_network_failure_means_engine_unavailable(monkeypatch):
    def boom(*args, **kwargs):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(httpx, "post", boom)
    with pytest.raises(engine.EngineUnavailable):
        engine.calculate_points(1_000, 100)


def test_engine_5xx_means_engine_unavailable(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _response(500, {}))
    with pytest.raises(engine.EngineUnavailable):
        engine.validate_redeem(100, 50)