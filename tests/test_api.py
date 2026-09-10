from fastapi.testclient import TestClient

from traceguard.api import app


def test_health():
    client = TestClient(app)
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"ok": True}
