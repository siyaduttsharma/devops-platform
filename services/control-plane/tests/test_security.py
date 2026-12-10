from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

SERVICE = {"name": "billing", "team": "payments", "repository": "https://github.com/o/billing"}


def test_reads_do_not_require_auth(anon_client: TestClient) -> None:
    assert anon_client.get("/api/v1/services").status_code == 200


def test_mutations_require_bearer_token(anon_client: TestClient) -> None:
    resp = anon_client.post("/api/v1/services", json=SERVICE)
    assert resp.status_code == 401
    assert resp.headers["WWW-Authenticate"] == "Bearer"


def test_invalid_token_is_rejected(app: FastAPI) -> None:
    with TestClient(app, headers={"Authorization": "Bearer wrong"}) as c:
        assert c.post("/api/v1/services", json=SERVICE).status_code == 401


def test_principal_is_recorded_on_deployment(client: TestClient) -> None:
    client.post("/api/v1/services", json=SERVICE)
    dep = client.post(
        "/api/v1/services/billing/deployments", json={"environment": "dev", "image_tag": "1.0"}
    ).json()
    assert dep["requested_by"] == "alice"


def test_auth_can_be_disabled_for_local_development() -> None:
    app = create_app(Settings(auth_enabled=False, log_level="WARNING"))
    with TestClient(app) as c:
        assert c.post("/api/v1/services", json=SERVICE).status_code == 201
