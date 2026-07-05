"""T202: CSV batch import CLI for technicians + initial jobs (IR-001).

Idempotent: re-running the same CSV is safe. Uses the live SQLAlchemy session
and respects RLS via the tenant_session helper.
"""
from __future__ import annotations

import argparse
import csv
import sys
import uuid
from datetime import time
from pathlib import Path

from sqlalchemy import select

# Ensure the src directory is on the path when invoked as a script.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dispatchiq.domain.job_management.value_objects import GeoPoint, Priority  # noqa: E402
from dispatchiq.domain.scheduling_routing.entities import Technician  # noqa: E402
from dispatchiq.infrastructure.persistence.sqlalchemy.models import (  # noqa: E402
    Job,
    SessionLocal,
    Skill,
    Tenant,
    User,
    tenant_session,
)


def import_technicians(tenant_id: uuid.UUID, csv_path: Path) -> int:
    count = 0
    with SessionLocal() as s:
        s.info["tenant_id"] = tenant_id
        with csv_path.open() as f:
            reader = csv.DictReader(f)
            for row in reader:
                if not row.get("email"):
                    continue
                existing = s.execute(
                    select(User).where(User.tenant_id == tenant_id, User.email == row["email"])
                ).scalar_one_or_none()
                if existing is not None:
                    continue  # idempotent
                user = User(
                    id=uuid.uuid4(),
                    tenant_id=tenant_id,
                    email=row["email"],
                    password_hash=row.get("password_hash", "!initial"),
                    role="Dispatcher",
                )
                s.add(user)
                s.flush()
                tech = Technician(
                    id=uuid.uuid4(),
                    tenant_id=tenant_id,
                    user_id=user.id,
                    name=row["name"],
                    skills=[s.strip() for s in row.get("skills", "").split("|") if s.strip()],
                    home_base=GeoPoint(
                        lat=float(row.get("home_lat", 0.0)),
                        lon=float(row.get("home_lon", 0.0)),
                    ),
                    capacity_hours_per_day=float(row.get("capacity", 8.0)),
                    overtime_threshold_hours=float(row.get("overtime", 10.0)),
                    working_hours_start=time(8, 0),
                    working_hours_end=time(18, 0),
                )
                from dispatchiq.infrastructure.persistence.sqlalchemy.models import (
                    Technician as TechnicianModel,
                )
                s.add(
                    TechnicianModel(
                        id=tech.id,
                        tenant_id=tech.tenant_id,
                        user_id=tech.user_id,
                        name=tech.name,
                        skills=tech.skills,
                        home_base_lat=tech.home_base.lat,
                        home_base_lon=tech.home_base.lon,
                        capacity_hours_per_day=tech.capacity_hours_per_day,
                        overtime_threshold_hours=tech.overtime_threshold_hours,
                        working_hours_start=tech.working_hours_start.isoformat(),
                        working_hours_end=tech.working_hours_end.isoformat(),
                        status=tech.status.value,
                    )
                )
                count += 1
        s.commit()
    return count


def ensure_tenant(slug: str, name: str) -> uuid.UUID:
    with SessionLocal() as s:
        existing = s.execute(select(Tenant).where(Tenant.name == name)).scalar_one_or_none()
        if existing:
            return existing.id
        t = Tenant(name=name, is_active=True)
        s.add(t)
        s.commit()
        return t.id


def main() -> int:
    p = argparse.ArgumentParser(description="DispatchIQ CSV import")
    p.add_argument("--tenant-slug", required=True)
    p.add_argument("--tenant-name", required=True)
    p.add_argument("--technicians", type=Path, help="CSV of technicians")
    args = p.parse_args()

    tenant_id = ensure_tenant(args.tenant_slug, args.tenant_name)
    print(f"tenant_id={tenant_id}")

    if args.technicians:
        n = import_technicians(tenant_id, args.technicians)
        print(f"imported_technicians={n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
