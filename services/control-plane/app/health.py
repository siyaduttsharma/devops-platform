"""Readiness check registry.

Liveness answers "is the process alive?" and must never depend on
downstream systems, otherwise a database blip restarts every pod.
Readiness answers "should I receive traffic?" and runs registered checks.
"""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

Check = Callable[[], Awaitable[None]]


@dataclass
class CheckResult:
    name: str
    healthy: bool
    duration_ms: float
    error: str | None = None


@dataclass
class HealthRegistry:
    timeout_seconds: float = 2.0
    _checks: dict[str, Check] = field(default_factory=dict)
    draining: bool = False

    def register(self, name: str, check: Check) -> None:
        self._checks[name] = check

    async def _run(self, name: str, check: Check) -> CheckResult:
        start = time.perf_counter()
        try:
            await asyncio.wait_for(check(), timeout=self.timeout_seconds)
            ok, err = True, None
        except TimeoutError:
            ok, err = False, f"timed out after {self.timeout_seconds}s"
        except Exception as exc:  # noqa: BLE001 - any failure means not ready
            ok, err = False, f"{type(exc).__name__}: {exc}"
        duration = round((time.perf_counter() - start) * 1000, 2)
        if not ok:
            logger.warning("readiness check failed", extra={"check": name, "error": err})
        return CheckResult(name=name, healthy=ok, duration_ms=duration, error=err)

    async def run_all(self) -> list[CheckResult]:
        return list(await asyncio.gather(*(self._run(n, c) for n, c in self._checks.items())))
