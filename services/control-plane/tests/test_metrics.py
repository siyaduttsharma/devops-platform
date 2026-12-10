from fastapi.testclient import TestClient


def test_metrics_endpoint_exposes_prometheus_format(client: TestClient) -> None:
    client.get("/api/v1/services")
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/plain")
    assert "http_requests_total" in resp.text


def test_routes_are_labelled_by_template_not_raw_path(client: TestClient) -> None:
    client.get("/api/v1/services/does-not-exist-123")
    body = client.get("/metrics").text
    assert 'route="/api/v1/services/{name}"' in body
    assert "does-not-exist-123" not in body


def test_probes_are_not_instrumented(client: TestClient) -> None:
    client.get("/healthz")
    assert 'route="/healthz"' not in client.get("/metrics").text
