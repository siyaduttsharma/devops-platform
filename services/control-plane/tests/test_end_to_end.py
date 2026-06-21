import time

from fastapi.testclient import TestClient


def test_deployment_is_processed_by_background_worker(client: TestClient) -> None:
    client.post(
        "/api/v1/services",
        json={"name": "search-api", "team": "search", "repository": "https://github.com/o/s"},
    )
    dep = client.post(
        "/api/v1/services/search-api/deployments",
        json={"environment": "dev", "image_tag": "2.0.0"},
    ).json()

    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        current = client.get(f"/api/v1/deployments/{dep['id']}").json()
        if current["status"] == "succeeded":
            break
        time.sleep(0.01)
    assert current["status"] == "succeeded"
    assert current["message"].startswith("dry-run")
