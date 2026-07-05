"""Domain services for Job Management.

Pure functions over domain entities. No I/O, no framework.
"""
from __future__ import annotations

from uuid import UUID

from dispatchiq.domain.exceptions import UnassignableJob
from dispatchiq.domain.job_management.entities import Job
from dispatchiq.domain.scheduling_routing.entities import Technician


def skill_overlap(job: Job, technician: Technician) -> set[str]:
    """Return the set of skills the technician has that the job requires."""
    tech_skills = set(technician.skills)
    return set(job.required_skills) & tech_skills


def is_qualified(job: Job, technician: Technician) -> bool:
    """FR-001: a technician is qualified iff all required skills are present."""
    if not technician.skills:
        return False
    return set(job.required_skills).issubset(set(technician.skills))


def can_be_assigned(job: Job, technician: Technician, *, parts_available: set[str]) -> tuple[bool, str | None]:
    """Comprehensive assignment check.

    Returns (assignable, reason_if_not). Used by MatchJobsToTechnicians to document
    unassignable jobs per FR-001 acceptance scenario 2.
    """
    if not is_qualified(job, technician):
        missing = sorted(set(job.required_skills) - set(technician.skills))
        return False, f"missing_skills: {','.join(missing)}"

    if job.required_parts and not set(job.required_parts).issubset(parts_available):
        missing_parts = sorted(set(job.required_parts) - parts_available)
        return False, f"missing_parts: {','.join(missing_parts)}"

    if not technician.is_available:
        return False, f"technician_status: {technician.status.value}"

    if not technician.has_capacity_for(job):
        return False, "technician_at_capacity"

    return True, None


def nearest_qualified_technician(
    job: Job,
    candidates: list[Technician],
    parts_available: set[str],
) -> Technician | None:
    """FR-001 acceptance scenario 3: nearest qualified technician wins ties."""
    qualified: list[Technician] = []
    for t in candidates:
        ok, _ = can_be_assigned(job, t, parts_available=parts_available)
        if ok:
            qualified.append(t)

    if not qualified:
        return None

    def distance(t: Technician) -> float:
        origin = t.current_location or t.home_base
        return origin.haversine_km(job.location)

    return min(qualified, key=distance)


def unassignable_reason(job_id: UUID, technician: Technician, parts_available: set[str]) -> str:
    """Return the documented gap for an unassignable job (FR-001 acceptance 2)."""
    _, reason = can_be_assigned(
        _stub_job(job_id, job_skills=technician.skills),  # type: ignore[arg-type]
        technician,
        parts_available=parts_available,
    )
    return reason or "unknown"


def _stub_job(job_id: UUID, job_skills: list[str]) -> Job:
    """Helper for unassignable_reason: builds a minimal Job with skills defined."""
    from dispatchiq.domain.job_management.value_objects import GeoPoint, Priority

    return Job(
        id=job_id,
        tenant_id=UUID("00000000-0000-0000-0000-000000000000"),
        customer_id=UUID("00000000-0000-0000-0000-000000000000"),
        required_skills=job_skills,
        required_parts=[],
        location=GeoPoint(lat=0.0, lon=0.0),
        address="stub",
        priority=Priority.NORMAL,
    )
