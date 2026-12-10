import asyncio
import base64
import json

import httpx
import pytest

from app.deployer import (
    DeploymentError,
    DeploymentWorker,
    DryRunDeployer,
    GitHubGitOpsDeployer,
    set_image_tag,
)
from app.models import Deployment, DeploymentRequest, DeploymentStatus, ServiceCreate
from app.store import InMemoryRepository

VALUES = """\
replicaCount: 3
image:
  repository: ghcr.io/example/checkout-api
  # bumped by the control plane
  tag: "1.0.0"
sidecar:
  tag: "9.9.9"
"""


def test_set_image_tag_only_touches_image_block() -> None:
    out = set_image_tag(VALUES, "1.4.2")
    assert '  tag: "1.4.2"' in out
    assert '  tag: "9.9.9"' in out
    assert "# bumped by the control plane" in out


def test_set_image_tag_requires_image_block() -> None:
    with pytest.raises(DeploymentError):
        set_image_tag("replicaCount: 1\n", "1.0.0")


def make_deployment() -> Deployment:
    return Deployment(
        id="d1",
        service="checkout-api",
        environment="prod",
        image_tag="1.4.2",
        requested_by="alice",
        reason="bump",
    )


def test_github_deployer_commits_tag_bump() -> None:
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == (
            "/repos/org/gitops/contents/deploy/helm/checkout-api/values-prod.yaml"
        )
        if request.method == "GET":
            return httpx.Response(
                200, json={"sha": "abc", "content": base64.b64encode(VALUES.encode()).decode()}
            )
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"commit": {"sha": "0123456789abcdef"}})

    async def run() -> str:
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler), base_url="https://gh.test"
        ) as client:
            deployer = GitHubGitOpsDeployer(
                client, "org/gitops", "main", "deploy/helm/{service}/values-{environment}.yaml"
            )
            return await deployer.deploy(make_deployment())

    message = asyncio.run(run())
    assert message.startswith("committed 0123456789ab")
    assert seen["sha"] == "abc"
    assert seen["branch"] == "main"
    assert 'tag: "1.4.2"' in base64.b64decode(seen["content"]).decode()
    assert "Deployment-Id: d1" in seen["message"]


def test_github_deployer_reports_missing_values_file() -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(404))

    async def run() -> None:
        async with httpx.AsyncClient(transport=transport, base_url="https://gh.test") as client:
            await GitHubGitOpsDeployer(client, "o/r", "main", "{service}/{environment}").deploy(
                make_deployment()
            )

    with pytest.raises(DeploymentError, match="not found"):
        asyncio.run(run())


class FailingDeployer:
    async def deploy(self, deployment: Deployment) -> str:
        raise DeploymentError("boom")


async def _seed(repo: InMemoryRepository) -> Deployment:
    await repo.create_service(
        ServiceCreate(name="svc", team="platform", repository="https://github.com/o/svc")
    )
    return await repo.create_deployment(
        "svc", DeploymentRequest(environment="dev", image_tag="1"), requested_by="bob"
    )


@pytest.mark.parametrize(
    ("deployer", "expected"),
    [(DryRunDeployer(), DeploymentStatus.SUCCEEDED), (FailingDeployer(), DeploymentStatus.FAILED)],
)
def test_worker_drives_lifecycle(deployer, expected) -> None:
    async def run() -> Deployment:
        repo = InMemoryRepository()
        dep = await _seed(repo)
        return await DeploymentWorker(repo, deployer).process(dep.id)

    result = asyncio.run(run())
    assert result.status == expected
    assert result.message


def test_worker_skips_cancelled_deployments() -> None:
    async def run() -> Deployment:
        repo = InMemoryRepository()
        dep = await _seed(repo)
        await repo.update_deployment(dep.id, status=DeploymentStatus.CANCELLED)
        return await DeploymentWorker(repo, DryRunDeployer()).process(dep.id)

    assert asyncio.run(run()).status == DeploymentStatus.CANCELLED
