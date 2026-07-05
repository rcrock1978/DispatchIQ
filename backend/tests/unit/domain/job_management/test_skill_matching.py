"""T031: Unit test for skill-matching matrix."""
from uuid import UUID

import pytest

from dispatchiq.domain.job_management.entities import Job
from dispatchiq.domain.job_management.services import is_qualified, skill_overlap
from dispatchiq.domain.job_management.value_objects import GeoPoint, Priority
from dispatchiq.domain.scheduling_routing.entities import Technician

from tests.conftest import TENANT_A


def _tech(skills: list[str]) -> Technician:
    return Technician.create(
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


def _job(skills: list[str]) -> Job:
    return Job.create(
        tenant_id=TENANT_A,
        customer_id=UUID("00000000-0000-0000-0000-000000000010"),
        required_skills=skills,
        required_parts=[],
        location=GeoPoint(lat=0, lon=0),
        address="x",
        priority=Priority.NORMAL,
    )


def test_skill_overlap_intersects():
    job = _job(["hvac", "plumbing"])
    tech = _tech(["hvac", "electrical"])
    assert skill_overlap(job, tech) == {"hvac"}


def test_skill_overlap_empty():
    job = _job(["hvac"])
    tech = _tech(["electrical"])
    assert skill_overlap(job, tech) == set()


def test_is_qualified_all_skills_present():
    job = _job(["a", "b", "c"])
    tech = _tech(["a", "b", "c", "d"])
    assert is_qualified(job, tech) is True


def test_is_qualified_missing_one():
    job = _job(["a", "b", "c"])
    tech = _tech(["a", "b"])
    assert is_qualified(job, tech) is False


def test_is_qualified_empty_skills():
    job = _job(["a"])
    tech = _tech([])
    assert is_qualified(job, tech) is False
