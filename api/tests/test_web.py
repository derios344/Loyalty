from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.web import mount_web


def make_client(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>panel</html>")
    (dist / "assets" / "app.js").write_text("console.log('ok')")
    (dist / "favicon.svg").write_text("<svg/>")

    app = FastAPI()

    @app.get("/api/ping")
    def ping():
        return {"pong": True}

    assert mount_web(app, dist)
    return TestClient(app)


def test_root_serves_panel(tmp_path):
    assert "panel" in make_client(tmp_path).get("/").text


def test_client_side_routes_fall_back_to_index(tmp_path):
    response = make_client(tmp_path).get("/customers/5")
    assert response.status_code == 200
    assert "panel" in response.text


def test_assets_are_served(tmp_path):
    assert "console.log" in make_client(tmp_path).get("/assets/app.js").text


def test_root_level_files_are_served(tmp_path):
    assert make_client(tmp_path).get("/favicon.svg").text == "<svg/>"


def test_api_routes_take_precedence(tmp_path):
    assert make_client(tmp_path).get("/api/ping").json() == {"pong": True}


def test_unknown_api_path_is_404_not_the_panel(tmp_path):
    response = make_client(tmp_path).get("/api/missing")
    assert response.status_code == 404
    assert "panel" not in response.text


def test_returns_false_when_panel_is_not_built(tmp_path):
    assert mount_web(FastAPI(), tmp_path / "missing") is False