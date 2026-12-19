from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_customers_requires_token():
    assert client.get("/customers").status_code == 401


def test_me_rejects_bad_token():
    response = client.get("/auth/me", headers={"Authorization": "Bearer basura"})
    assert response.status_code == 401