"""T207: Prometheus /metrics endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)


registry = CollectorRegistry()
REQUESTS = Counter("dispatchiq_requests_total", "Total HTTP requests", ["method", "path", "status"], registry=registry)
LATENCY = Histogram("dispatchiq_request_duration_seconds", "Request latency", ["path"], registry=registry)


router = APIRouter(prefix="/v1", tags=["Metrics"])


@router.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)
