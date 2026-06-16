from fastapi.testclient import TestClient

PAYLOAD = {
    "name": "checkout-api",
    "team": "payments",
    "description": "Checkout and order placement",
    "tier": "critical",
    "repository": "https://github.com/example/checkout-api",
    "slo_availability": 99.95,
}


def register(client: TestClient, **overrides: object) -> dict:
    resp = client.post("/api/v1/services", json={**PAYLOAD, **overrides})
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_register_and_fetch_service(client: TestClient) -> None:
    created = register(client)
    assert created["environments"] == ["dev", "staging", "prod"]

    resp = client.get("/api/v1/services/checkout-api")
    assert resp.status_code == 200
    assert resp.json()["tier"] == "critical"


def test_duplicate_registration_conflicts(client: TestClient) -> None:
    register(client)
    resp = client.post("/api/v1/services", json=PAYLOAD)
    assert resp.status_code == 409


def test_rejects_non_dns_safe_names(client: TestClient) -> None:
    resp = client.post("/api/v1/services", json={**PAYLOAD, "name": "Checkout_API"})
    assert resp.status_code == 422


def test_rejects_out_of_range_slo(client: TestClient) -> None:
    resp = client.post("/api/v1/services", json={**PAYLOAD, "slo_availability": 100})
    assert resp.status_code == 422


def test_list_filters_by_team_and_paginates(client: TestClient) -> None:
    register(client, name="a-svc")
    register(client, name="b-svc")
    register(client, name="c-svc", team="search")

    resp = client.get("/api/v1/services", params={"team": "payments", "limit": 1})
    body = resp.json()
    assert body["total"] == 2
    assert [s["name"] for s in body["items"]] == ["a-svc"]

    resp = client.get("/api/v1/services", params={"team": "payments", "limit": 1, "offset": 1})
    assert [s["name"] for s in resp.json()["items"]] == ["b-svc"]


def test_partial_update_only_changes_given_fields(client: TestClient) -> None:
    created = register(client)
    resp = client.patch("/api/v1/services/checkout-api", json={"tier": "high"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["tier"] == "high"
    assert body["team"] == "payments"
    assert body["updated_at"] > created["updated_at"]


def test_update_rejects_unknown_fields(client: TestClient) -> None:
    register(client)
    resp = client.patch("/api/v1/services/checkout-api", json={"name": "renamed"})
    assert resp.status_code == 422


def test_deregister_service(client: TestClient) -> None:
    register(client)
    assert client.delete("/api/v1/services/checkout-api").status_code == 204
    assert client.get("/api/v1/services/checkout-api").status_code == 404
    assert client.delete("/api/v1/services/checkout-api").status_code == 404
