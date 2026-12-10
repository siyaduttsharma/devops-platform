from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_not_found_uses_problem_json(client: TestClient) -> None:
    resp = client.get("/api/v1/services/missing", headers={"X-Request-ID": "req-42"})
    assert resp.status_code == 404
    assert resp.headers["content-type"] == "application/problem+json"
    body = resp.json()
    assert body["title"] == "Not Found"
    assert body["detail"] == "service 'missing' not found"
    assert body["instance"] == "/api/v1/services/missing"
    assert body["request_id"] == "req-42"


def test_validation_errors_list_offending_fields(client: TestClient) -> None:
    resp = client.post("/api/v1/services", json={"name": "x"})
    assert resp.status_code == 422
    body = resp.json()
    assert body["detail"] == "request validation failed"
    locs = {tuple(e["loc"]) for e in body["errors"]}
    assert ("body", "team") in locs
    assert ("body", "repository") in locs


def test_unhandled_errors_do_not_leak_internals(app: FastAPI) -> None:
    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("secret connection string")

    with TestClient(app, raise_server_exceptions=False) as c:
        resp = c.get("/boom")
    assert resp.status_code == 500
    assert "secret" not in resp.text
    assert resp.json()["detail"] == "internal server error"


def test_unknown_routes_also_use_problem_json(client: TestClient) -> None:
    resp = client.get("/no/such/route")
    assert resp.status_code == 404
    assert resp.headers["content-type"] == "application/problem+json"
