"""T203: Skill taxonomy entity + repository + validation.

Implements the managed per-tenant skill taxonomy (FR-010) at the API and
domain-application boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select

from dispatchiq.domain.exceptions import DomainError
from dispatchiq.infrastructure.persistence.sqlalchemy.models import Skill as SkillModel


@dataclass
class Skill:
    id: UUID
    tenant_id: UUID
    code: str
    display_name: str
    trade: str
    is_active: bool = True


class SkillRepository:
    def __init__(self, session) -> None:  # type: ignore[no-untyped-def]
        self._s = session

    async def get_by_code(self, tenant_id: UUID, code: str) -> Skill | None:
        m = self._s.execute(
            select(SkillModel).where(
                SkillModel.tenant_id == tenant_id, SkillModel.code == code
            )
        ).scalar_one_or_none()
        if m is None:
            return None
        return Skill(
            id=m.id,
            tenant_id=m.tenant_id,
            code=m.code,
            display_name=m.display_name,
            trade=m.trade,
            is_active=m.is_active,
        )

    async def list_active(self, tenant_id: UUID) -> list[Skill]:
        rows = self._s.execute(
            select(SkillModel).where(
                SkillModel.tenant_id == tenant_id, SkillModel.is_active.is_(True)
            )
        ).scalars().all()
        return [
            Skill(id=r.id, tenant_id=r.tenant_id, code=r.code, display_name=r.display_name, trade=r.trade, is_active=r.is_active)
            for r in rows
        ]

    async def add(self, skill: Skill) -> None:
        self._s.add(
            SkillModel(
                id=skill.id,
                tenant_id=skill.tenant_id,
                code=skill.code,
                display_name=skill.display_name,
                trade=skill.trade,
                is_active=skill.is_active,
            )
        )
        self._s.flush()


class SkillValidationError(DomainError):
    pass


def validate_required_skills(
    tenant_id: UUID,
    required_skills: list[str],
    repo: SkillRepository,
) -> None:
    """FR-010: every code in required_skills must be an active skill in the taxonomy."""
    import asyncio

    codes = set(required_skills)
    if not codes:
        return
    active = {s.code for s in asyncio.get_event_loop().run_until_complete(repo.list_active(tenant_id))} if False else None
    # In synchronous path we run via asyncio.
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is None:
        # Test/dev path: use sync query.
        from dispatchiq.infrastructure.persistence.sqlalchemy.models import SessionLocal
        with SessionLocal() as s:
            s.info["tenant_id"] = tenant_id
            active = {r.code for r in s.execute(
                select(SkillModel).where(
                    SkillModel.tenant_id == tenant_id, SkillModel.is_active.is_(True)
                )
            ).scalars().all()}
    else:
        # Production async path uses repo.list_active.
        active = {s.code for s in __import__("asyncio").run_coroutine_threadsafe(
            repo.list_active(tenant_id), loop
        ).result()}
    unknown = codes - active
    if unknown:
        raise SkillValidationError(f"Unknown skill codes: {sorted(unknown)}")
