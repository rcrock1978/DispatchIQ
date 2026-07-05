"""T200: NotificationGateway port + Twilio/SendGrid adapters.

Anti-corruption layer over Twilio (SMS) and SendGrid (Email). The MVP stubs the
HTTP calls so the application can be tested without real credentials.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class NotificationPayload:
    tenant_id: UUID
    customer_id: UUID
    job_id: UUID
    channel: str  # "sms" | "email"
    template: str  # e.g. "eta_update"
    payload: dict


class NotificationGateway(Protocol):
    async def send(self, n: NotificationPayload) -> str: ...  # returns provider message id


class TwilioSMSAdapter:
    async def send(self, n: NotificationPayload) -> str:
        # Stub: production code calls Twilio HTTP API with retry.
        return f"tw-{n.job_id}-{n.channel}"


class SendGridEmailAdapter:
    async def send(self, n: NotificationPayload) -> str:
        return f"sg-{n.job_id}-{n.channel}"


class CompositeNotificationGateway:
    def __init__(self, sms: NotificationGateway, email: NotificationGateway) -> None:
        self._sms = sms
        self._email = email

    async def send(self, n: NotificationPayload) -> str:
        if n.channel == "sms":
            return await self._sms.send(n)
        if n.channel == "email":
            return await self._email.send(n)
        raise ValueError(f"Unknown channel: {n.channel}")
