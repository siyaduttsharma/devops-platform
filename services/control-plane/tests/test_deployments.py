import pytest
from fastapi.testclient import TestClient

SERVICE = {
    "name": "checkout-api",
    "team": "payments",
    "tier": "critical",
    "repository": "https://github.com/example/checkout-api",
}


class ParkedWorker:
    """Accepts submissions but never processes them, so deployments stay pending."""

    def __init__(self) -> None:
        self.submitted: list[str] = []

    async def submit(self, deployment_id: str) -> None:
        self.submitted.append(deployment_id)

    def start(self) -> None: ...

    async def stop(self) -> None: ...


@pytest.fixture
def app(app):
    app.state.worker = ParkedWorker()
    return app


@pytest.fixture(autouse=True)
def registered(client: TestClient) -> None:
    assert client.post("/api/v1/services", json=SERVICE).status_code == 201


def deploy(client: TestClient, **body: object):
    payload = {"environment": "staging", "image_tag": "1.4.2", **body}
    return client.post(
        "/api/v1/services/checkout-api/deployments",
        json=payload,
        headers={"X-Requested-By": "alice"},
    )


def test_trigger_deployment_is_accepted(client: TestClient) -> None:
    resp = deploy(client, reason="bump payment SDK")
    assert resp.status_code == 202
    body = resp.json()
    assert body["status"] == "pending"
    assert body["strategy"] == "canary"
    assert body["requested_by"] == "alice"
    assert client.app.state.worker.submitted == [body["id"]]

    fetched = client.get(f"/api/v1/deployments/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["image_tag"] == "1.4.2"


def test_unknown_service_returns_404(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/services/nope/deployments", json={"environment": "dev", "image_tag": "1"}
    )
    assert resp.status_code == 404


@pytest.mark.parametrize("tag", ["", "-leading-dash", "has space", "a" * 129])
def test_rejects_invalid_image_tags(client: TestClient, tag: str) -> None:
    assert deploy(client, image_tag=tag).status_code == 422


def test_critical_service_requires_canary_in_prod(client: TestClient) -> None:
    resp = deploy(client, environment="prod", strategy="rolling")
    assert resp.status_code == 422
    assert "canary" in resp.json()["detail"]
    assert deploy(client, environment="prod", strategy="canary").status_code == 202


def test_rolling_allowed_outside_prod(client: TestClient) -> None:
    assert deploy(client, environment="dev", strategy="rolling").status_code == 202


def test_environment_must_be_enabled_for_service(client: TestClient) -> None:
    client.patch("/api/v1/services/checkout-api", json={"environments": ["dev"]})
    assert deploy(client, environment="staging").status_code == 422


def test_concurrent_deployment_to_same_env_conflicts(client: TestClient) -> None:
    assert deploy(client).status_code == 202
    resp = deploy(client, image_tag="1.4.3")
    assert resp.status_code == 409
    # A different environment is independent.
    assert deploy(client, environment="dev").status_code == 202


def test_cancel_pending_deployment_frees_environment(client: TestClient) -> None:
    dep_id = deploy(client).json()["id"]
    resp = client.post(f"/api/v1/deployments/{dep_id}/cancel")
    assert resp.status_code == 200
    assert resp.json()["status"] == "cancelled"
    assert client.post(f"/api/v1/deployments/{dep_id}/cancel").status_code == 409
    assert deploy(client, image_tag="1.4.3").status_code == 202


def test_list_deployments_newest_first(client: TestClient) -> None:
    first = deploy(client, environment="dev").json()["id"]
    second = deploy(client, environment="staging").json()["id"]
    resp = client.get("/api/v1/services/checkout-api/deployments")
    assert [d["id"] for d in resp.json()] == [second, first]
