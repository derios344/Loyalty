from app.config import settings
from app.routers import auth


class FakeDB:
    """Reemplaza a la sesión: devuelve siempre la cantidad de comercios indicada."""

    def __init__(self, merchants: int):
        self.merchants = merchants

    def scalar(self, _query):
        return self.merchants


def test_open_when_there_are_no_merchants(monkeypatch):
    monkeypatch.setattr(settings, "allow_registration", False)
    assert auth.registration_open(FakeDB(0)) is True


def test_closed_once_a_merchant_exists(monkeypatch):
    monkeypatch.setattr(settings, "allow_registration", False)
    assert auth.registration_open(FakeDB(1)) is False


def test_flag_reopens_registration(monkeypatch):
    monkeypatch.setattr(settings, "allow_registration", True)
    assert auth.registration_open(FakeDB(5)) is True