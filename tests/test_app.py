from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_shop():
    assert client.get("/shop").json() == {"name": "Shop"}


def test_openapi(snapshot):
    assert client.get("/openapi.json").json()["paths"].keys() == snapshot
