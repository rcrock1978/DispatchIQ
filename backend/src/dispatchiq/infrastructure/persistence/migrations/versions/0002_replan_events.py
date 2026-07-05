"""add replan_events table (Constitution V: tenant-scoped RLS)."""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "0002_replan_events"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "replan_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("trigger", sa.String(64), nullable=False),
        sa.Column("affected_route_ids", postgresql.ARRAY(sa.String), nullable=False),
        sa.Column("solve_duration_ms", sa.Integer, nullable=False, server_default="0"),
        sa.Column("optimality_gap_pct", sa.Float, nullable=False, server_default="0"),
        sa.Column("dispatcher_reverted", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("committed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.execute("ALTER TABLE replan_events ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE replan_events FORCE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON replan_events
        USING (tenant_id::text = current_setting('app.tenant_id', true))
        WITH CHECK (tenant_id::text = current_setting('app.tenant_id', true));
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON replan_events;")
    op.drop_table("replan_events")
