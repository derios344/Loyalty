from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_customers_requires_token():
    assert client.get("/api/customers").status_code == 401


def test_me_rejects_bad_token():
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer basura"})
    assert response.status_code == 401