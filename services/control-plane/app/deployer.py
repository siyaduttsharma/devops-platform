"""Deployment execution.

The control plane never talks to Kubernetes. A deployment is "executed" by
committing the new image tag to the GitOps values file for the service and
environment; Argo CD syncs the change and Argo Rollouts runs the canary.
"""

import asyncio
import base64
import contextlib
import logging
import re
from typing import Protocol

import httpx

from app.metrics import DEPLOYMENT_DURATION, DEPLOYMENTS
from app.models import Deployment, DeploymentStatus, utcnow
from app.store import Repository

logger = logging.getLogger(__name__)

_TAG_LINE = re.compile(r"^(?P<indent>\s*)tag:\s*['\"]?[^'\"\s#]*['\"]?", re.MULTILINE)


class DeploymentError(RuntimeError):
    pass


class Deployer(Protocol):
    async def deploy(self, deployment: Deployment) -> str:
        """Perform the rollout hand-off and return a human-readable result message."""
        ...


def set_image_tag(values_yaml: str, tag: str) -> str:
    """Replace the first ``tag:`` entry under ``image:`` in a Helm values file.

    Regex (not a YAML round-trip) so comments and formatting are preserved
    and the GitOps diff is a single line.
    """
    image_block = re.search(r"^image:\s*$", values_yaml, re.MULTILINE)
    if image_block is None:
        raise DeploymentError("values file has no top-level 'image:' block")
    head, tail = values_yaml[: image_block.end()], values_yaml[image_block.end() :]
    new_tail, count = _TAG_LINE.subn(rf'\g<indent>tag: "{tag}"', tail, count=1)
    if count == 0:
        raise DeploymentError("values file has no image.tag to update")
    return head + new_tail


class DryRunDeployer:
    """Logs the intended change; used locally and in tests."""

    async def deploy(self, deployment: Deployment) -> str:
        logger.info(
            "dry-run deployment",
            extra={"service": deployment.service, "image_tag": deployment.image_tag},
        )
        return f"dry-run: would roll out {deployment.image_tag}"


class GitHubGitOpsDeployer:
    """Commits the image tag bump through the GitHub contents API."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        repository: str,
        branch: str,
        path_template: str,
    ) -> None:
        self._client = client
        self._repository = repository
        self._branch = branch
        self._path_template = path_template

    async def deploy(self, deployment: Deployment) -> str:
        path = self._path_template.format(
            service=deployment.service, environment=deployment.environment
        )
        url = f"/repos/{self._repository}/contents/{path}"

        resp = await self._client.get(url, params={"ref": self._branch})
        if resp.status_code == 404:
            raise DeploymentError(f"GitOps values file not found: {path}")
        resp.raise_for_status()
        current = resp.json()
        content = base64.b64decode(current["content"]).decode()

        updated = set_image_tag(content, deployment.image_tag)
        if updated == content:
            return f"{path} already at {deployment.image_tag}; nothing to commit"

        message = (
            f"deploy({deployment.service}): {deployment.environment} -> "
            f"{deployment.image_tag}\n\n{deployment.reason}\n\n"
            f"Deployment-Id: {deployment.id}\nRequested-By: {deployment.requested_by}"
        )
        put = await self._client.put(
            url,
            json={
                "message": message,
                "content": base64.b64encode(updated.encode()).decode(),
                "sha": current["sha"],
                "branch": self._branch,
            },
        )
        if put.status_code == 409:
            raise DeploymentError("concurrent change to values file; retry the deployment")
        put.raise_for_status()
        commit_sha = put.json()["commit"]["sha"]
        return f"committed {commit_sha[:12]} to {self._branch}:{path}"


class DeploymentWorker:
    """Single-consumer queue that drives deployments through their lifecycle."""

    def __init__(self, repository: Repository, deployer: Deployer) -> None:
        self._repo = repository
        self._deployer = deployer
        self._queue: asyncio.Queue[str] = asyncio.Queue()
        self._task: asyncio.Task[None] | None = None

    async def submit(self, deployment_id: str) -> None:
        await self._queue.put(deployment_id)

    def start(self) -> None:
        self._task = asyncio.create_task(self._run(), name="deployment-worker")

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task

    async def _run(self) -> None:
        while True:
            deployment_id = await self._queue.get()
            try:
                await self.process(deployment_id)
            except Exception:
                logger.exception(
                    "deployment worker crashed", extra={"deployment_id": deployment_id}
                )
            finally:
                self._queue.task_done()

    async def process(self, deployment_id: str) -> Deployment:
        dep = await self._repo.get_deployment(deployment_id)
        if dep.status != DeploymentStatus.PENDING:
            logger.info("skipping non-pending deployment", extra={"deployment_id": dep.id})
            return dep

        dep = await self._repo.update_deployment(dep.id, status=DeploymentStatus.IN_PROGRESS)
        log_ctx = {"deployment_id": dep.id, "service": dep.service, "env": dep.environment}
        try:
            message = await self._deployer.deploy(dep)
        except (DeploymentError, httpx.HTTPError) as exc:
            logger.warning("deployment failed", extra={**log_ctx, "error": str(exc)})
            return await self._finish(dep, DeploymentStatus.FAILED, str(exc))
        logger.info("deployment handed off to GitOps", extra={**log_ctx, "result": message})
        return await self._finish(dep, DeploymentStatus.SUCCEEDED, message)

    async def _finish(self, dep: Deployment, status: DeploymentStatus, message: str) -> Deployment:
        DEPLOYMENTS.labels(dep.environment.value, status.value).inc()
        DEPLOYMENT_DURATION.labels(dep.environment.value).observe(
            (utcnow() - dep.created_at).total_seconds()
        )
        return await self._repo.update_deployment(dep.id, status=status, message=message)
