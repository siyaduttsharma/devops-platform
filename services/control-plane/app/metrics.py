"""Prometheus instrumentation (RED metrics + domain metrics).

Paths are labelled by route template (``/api/v1/services/{name}``), never by
raw URL, to keep label cardinality bounded.
"""

import time

from fastapi import APIRouter, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request

HTTP_REQUESTS = Counter(
    "http_requests_total",
    "HTTP requests by method, route template and status code.",
    ["method", "route", "status"],
)
HTTP_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency by method and route template.",
    ["method", "route"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
HTTP_IN_FLIGHT = Gauge("http_requests_in_flight", "HTTP requests currently being served.")

DEPLOYMENTS = Counter(
    "control_plane_deployments_total",
    "Deployments reaching a terminal state, by environment and outcome.",
    ["environment", "status"],
)
DEPLOYMENT_DURATION = Histogram(
    "control_plane_deployment_duration_seconds",
    "Time from deployment request to GitOps hand-off.",
    ["environment"],
    buckets=(0.5, 1, 2, 5, 10, 30, 60, 120),
)

_EXCLUDED = frozenset({"/metrics", "/healthz", "/readyz"})


def _route_template(request: Request) -> str:
    # The router records the matched route in the (shared) ASGI scope, so it
    # is available once the downstream app has handled the request.
    route = request.scope.get("route")
    return getattr(route, "path_format", None) or getattr(route, "path", None) or "unmatched"


class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path in _EXCLUDED:
            return await call_next(request)

        status = "500"
        HTTP_IN_FLIGHT.inc()
        start = time.perf_counter()
        try:
            response = await call_next(request)
            status = str(response.status_code)
            return response
        finally:
            route = _route_template(request)
            HTTP_LATENCY.labels(request.method, route).observe(time.perf_counter() - start)
            HTTP_REQUESTS.labels(request.method, route, status).inc()
            HTTP_IN_FLIGHT.dec()


router = APIRouter(include_in_schema=False)


@router.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
