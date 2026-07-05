"""T204: structlog JSON logging configuration.

Per Constitution IV: every service MUST emit structured JSON logs with
correlation/trace IDs, tenant ID, and user ID. PII is never logged.
"""
from __future__ import annotations

import logging
import sys
from contextvars import ContextVar
from typing import Any

import structlog

correlation_id_var: ContextVar[str | None] = ContextVar("correlation_id", default=None)
tenant_id_var: ContextVar[str | None] = ContextVar("tenant_id", default=None)
user_id_var: ContextVar[str | None] = ContextVar("user_id", default=None)

# PII fields that must never appear in logs.
PII_FIELDS = {"name", "phone", "email", "address", "password", "ssn", "dob"}


def _redact_pii(_, __, event_dict: dict[str, Any]) -> dict[str, Any]:
    for k in list(event_dict.keys()):
        if k.lower() in PII_FIELDS:
            event_dict[k] = "[REDACTED]"
    return event_dict


def _add_context(_, __, event_dict: dict[str, Any]) -> dict[str, Any]:
    if correlation_id_var.get() is not None:
        event_dict.setdefault("correlation_id", correlation_id_var.get())
    if tenant_id_var.get() is not None:
        event_dict.setdefault("tenant_id", tenant_id_var.get())
    if user_id_var.get() is not None:
        event_dict.setdefault("user_id", user_id_var.get())
    return event_dict


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            _add_context,
            _redact_pii,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper(), logging.INFO)
        ),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
