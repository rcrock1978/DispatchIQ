"""Health check endpoint."""
from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/v1", tags=["Health"])


@router.get("/health")
async def health() -> dict:
    """MVP health: liveness only. Production: include DB/Redis/RabbitMQ checks."""
    return {"status": "ok", "service": "dispatchiq", "version": "0.1.0"}
