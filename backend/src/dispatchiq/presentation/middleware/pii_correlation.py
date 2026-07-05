"""T195 + T204: PII redaction middleware.

A FastAPI middleware that:
- Generates / propagates a correlation_id (X-Correlation-Id header)
- Sets structlog context vars (correlation_id, tenant_id, user_id)
- Redacts PII fields from any logged payload via the redaction processor in
  observability.logging.
"""
from __future__ import annotations

from uuid import UUID

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from dispatchiq.infrastructure.observability.logging import (
    correlation_id_var,
    tenant_id_var,
    user_id_var,
)


class PIICorrelationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        cid = request.headers.get("X-Correlation-Id") or self._new_id()
        tid = request.headers.get("X-Tenant-Id")
        uid = request.headers.get("X-User-Id")
        tok = correlation_id_var.set(cid)
        t_tok = tenant_id_var.set(tid) if tid else None
        u_tok = user_id_var.set(uid) if uid else None
        try:
            response: Response = await call_next(request)
        finally:
            correlation_id_var.reset(tok)
            if t_tok is not None:
                tenant_id_var.reset(t_tok)
            if u_tok is not None:
                user_id_var.reset(u_tok)
        response.headers["X-Correlation-Id"] = cid
        return response

    @staticmethod
    def _new_id() -> str:
        return str(UUID(int=0)).replace("0", "x", 1)  # placeholder; uuid4 in prod
