"""T033: Unit test for unassignable-job reason builder."""
from uuid import UUID

import pytest

from dispatchiq.domain.job_management.services import can_be_assigned
from dispatchiq.domain.job_management.value_objects import GeoPoint, Priority
from dispatchiq.domain.scheduling_routing.entities import Technician

from tests.conftest import TENANT_A


def _tech(skills: list[str], at_capacity: bool = False, status_value: str = "available") -> Technician:
    from dispatchiq.domain.scheduling_routing.entities import TechnicianStatus

    t = Technician.create(
        tenant_id=TENANT_A,
        user_id=UUID("00000000-0000-0000-0000-000000000001"),
        name="T",
        skills=skills,
        home_base=GeoPoint(lat=0, lon=0),
        capacity_hours_per_day=8.0,
        overtime_threshold_hours=10.0,
        working_hours_start=__import__("datetime").time(8, 0),
        working_hours_end=__import__("datetime").time(18, 0),
    )
    if at_capacity:
        t.assigned_hours_today = 8.0
    t.status = TechnicianStatus(status_value)
    return t


def _job(skills, parts):
    from dispatchiq.domain.job_management.entities import Job

    return Job.create(
        tenant_id=TENANT_A,
        customer_id=UUID("00000000-0000-0000-0000-000000000010"),
        required_skills=skills,
        required_parts=parts,
        location=GeoPoint(lat=0, lon=0),
        address="x",
        priority=Priority.NORMAL,
    )


def test_unassignable_missing_skills_reason():
    job = _job(["hvac_410a", "electrical_high_voltage"], [])
    tech = _tech(["hvac_410a"])
    ok, reason = can_be_assigned(job, tech, parts_available=set())
    assert ok is False
    assert "missing_skills" in (reason or "")
    assert "electrical_high_voltage" in (reason or "")


def test_unassignable_missing_parts_reason():
    job = _job(["a"], ["CAP-45MF", "WIRE-12AWG"])
    tech = _tech(["a"])
    ok, reason = can_be_assigned(job, tech, parts_available={"CAP-45MF"})
    assert ok is False
    assert "missing_parts" in (reason or "")
    assert "WIRE-12AWG" in (reason or "")


def test_unassignable_technician_status_reason():
    job = _job(["a"], [])
    tech = _tech(["a"], status_value="on_job")
    ok, reason = can_be_assigned(job, tech, parts_available=set())
    assert ok is False
    assert "technician_status" in (reason or "")


def test_assignable_when_all_constraints_met():
    job = _job(["a"], [])
    tech = _tech(["a"])
    ok, reason = can_be_assigned(job, tech, parts_available=set())
    assert ok is True
    assert reason is None
