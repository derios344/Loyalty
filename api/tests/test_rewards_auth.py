from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_rewards_require_token():
    assert client.get("/rewards").status_code == 401
    assert client.post("/customers/1/rewards/1/redeem").status_code == 401