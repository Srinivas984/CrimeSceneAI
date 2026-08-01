from fastapi.testclient import TestClient


def test_authentication_refresh_and_protected_case_api(client):
    from backend.app import app

    with TestClient(app) as anonymous:
        assert anonymous.get("/api/cases").status_code == 401
        login = anonymous.post("/api/auth/login", json={"username": "admin", "password": "test-admin-password"})
        assert login.status_code == 200
        tokens = login.json()
        refreshed = anonymous.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
        assert refreshed.status_code == 200
        assert refreshed.json()["access_token"]


def test_protected_asset_route_requires_authentication(client):
    from backend.app import app

    with TestClient(app) as anonymous:
        assert anonymous.get("/api/assets/processed/not-found.png").status_code == 401
    assert client.get("/api/assets/processed/not-found.png").status_code == 404
