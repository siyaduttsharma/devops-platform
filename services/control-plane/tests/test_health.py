import asyncio

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_liveness_is_always_ok(client: TestClient) -> None:
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_readiness_ok_when_dependencies_healthy(client: TestClient) -> None:
    resp = client.get("/readyz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert [c["name"] for c in body["checks"]] == ["repository"]


def failed(body: dict, name: str) -> dict:
    return next(c for c in body["checks"] if c["name"] == name)


def test_readiness_fails_when_a_check_raises(app: FastAPI, client: TestClient) -> None:
    async def broken() -> None:
        raise ConnectionError("db unreachable")

    app.state.health.register("database", broken)
    resp = client.get("/readyz")
    assert resp.status_code == 503
    body = resp.json()
    assert body["status"] == "unavailable"
    assert failed(body, "database")["error"] == "ConnectionError: db unreachable"


def test_readiness_times_out_slow_checks(app: FastAPI, client: TestClient) -> None:
    async def slow() -> None:
        await asyncio.sleep(1)

    app.state.health.timeout_seconds = 0.05
    app.state.health.register("slow", slow)
    resp = client.get("/readyz")
    assert resp.status_code == 503
    assert "timed out" in failed(resp.json(), "slow")["error"]


def test_readiness_reports_draining(app: FastAPI, client: TestClient) -> None:
    app.state.health.draining = True
    resp = client.get("/readyz")
    assert resp.status_code == 503
    assert resp.json()["status"] == "draining"


def test_request_id_is_echoed(client: TestClient) -> None:
    resp = client.get("/healthz", headers={"X-Request-ID": "trace-123"})
    assert resp.headers["X-Request-ID"] == "trace-123"


def test_request_id_is_generated_when_missing(client: TestClient) -> None:
    resp = client.get("/healthz")
    assert len(resp.headers["X-Request-ID"]) == 32
