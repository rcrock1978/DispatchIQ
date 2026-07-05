# Data Model: DispatchIQ — AI Dispatch & Route Optimizer

**Date**: 2026-07-03 | **Feature**: 001-dispatch-optimizer
**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Bounded contexts**: Job Management, Scheduling & Routing, Dispatch (Tracking + Analytics post-MVP)

All tenant-scoped tables include `tenant_id UUID NOT NULL` with RLS policy `USING (tenant_id = current_setting('app.tenant_id')::uuid)`.

## Bounded Context 1: Job Management

### `Job`

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `tenant_id` | UUID | NOT NULL, indexed | RLS key |
| `external_ref` | string | nullable, indexed | CRM correlation ID per IR-004 |
| `customer_id` | UUID | FK → Customer, NOT NULL | |
| `required_skills` | string[] | NOT NULL | Tags from skill taxonomy per FR-010 |
| `required_parts` | string[] | NOT NULL | Parts SKUs (verified against external parts API) |
| `location_lat` | numeric(9,6) | NOT NULL | |
| `location_lon` | numeric(9,6) | NOT NULL | |
| `address` | string | NOT NULL, encrypted at rest | PII per spec clarification Q1 |
| `time_window_start` | timestamptz | nullable | Soft constraint |
| `time_window_end` | timestamptz | nullable | Hard constraint |
| `priority` | enum(low, normal, high, urgent) | NOT NULL, default `normal` | `urgent` triggers immediate re-plan |
| `lifecycle_state` | enum(Open, Assigned, EnRoute, OnSite, InProgress, Completed, Cancelled, OnHold) | NOT NULL | 7-state lifecycle per spec clarification Q3 |
| `created_at` | timestamptz | NOT NULL, default now() | |
| `updated_at` | timestamptz | NOT NULL | |
| `created_by` | UUID | FK → User, NOT NULL | Dispatcher or system actor |

**State transitions** (validated by domain service):
```
Open → Assigned (when Assignment created)
Open → Cancelled (manual or system)
Assigned → EnRoute (technician starts travel)
Assigned → OnHold (manual)
EnRoute → OnSite (arrival event)
OnSite → InProgress (job started)
InProgress → Completed (job finished)
Any → Cancelled (permitted with reason audit entry)
OnHold → Assigned (resume)
```
Invalid transitions raise `InvalidStateTransition` and are audit-logged.

### `Customer`

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `tenant_id` | UUID | NOT NULL, indexed | RLS key |
| `name` | string | NOT NULL, encrypted at rest | PII |
| `phone` | string | NOT NULL, encrypted at rest | PII, used for SMS (FR-005) |
| `email` | string | nullable, encrypted at rest | PII, used for email (FR-005) |
| `address` | string | NOT NULL, encrypted at rest | PII |
| `gdpr_erasure_requested_at` | timestamptz | nullable | Triggers PII purge + reservation of audit metadata (FR-011) |
| `consent_sms` | boolean | NOT NULL, default false | Required before SMS send |
| `consent_email` | boolean | NOT NULL, default false | Required before email send |
| `created_at` / `updated_at` | timestamptz | NOT NULL | |

### `JobAuditEntry` (FR-009)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `tenant_id` | UUID | RLS key |
| `job_id` | UUID | FK → Job |
| `actor_id` | UUID | FK → User (dispatcher/manager/system) |
| `action` | enum(created, state_changed, override_applied, replan_triggered, parts_checked) | |
| `from_state` | enum | nullable |
| `to_state` | enum | nullable |
| `reason` | text | nullable (required for overrides) |
| `payload` | jsonb | structured details |
| `created_at` | timestamptz | NOT NULL |

Retained 12 months minimum (NFR-002).

## Bounded Context 2: Scheduling & Routing

### `Technician`

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `tenant_id` | UUID | NOT NULL, indexed | RLS key |
| `user_id` | UUID | FK → User, NOT NULL | Login identity |
| `name` | string | NOT NULL | |
| `skills` | string[] | NOT NULL | Skill taxonomy tags |
| `home_base_lat` / `home_base_lon` | numeric(9,6) | NOT NULL | |
| `current_lat` / `current_lon` | numeric(9,6) | nullable | Updated via location stream |
| `capacity_hours_per_day` | numeric(5,2) | NOT NULL | FR-006 |
| `overtime_threshold_hours` | numeric(5,2) | NOT NULL | FR-006 |
| `working_hours_start` / `working_hours_end` | time | NOT NULL | |
| `status` | enum(available, on_job, off_shift, sick) | NOT NULL, default `available` | |
| `created_at` / `updated_at` | timestamptz | NOT NULL | |

### `Assignment`

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `tenant_id` | UUID | RLS key |
| `job_id` | UUID | FK → Job, UNIQUE (one active assignment per job) |
| `technician_id` | UUID | FK → Technician |
| `route_id` | UUID | FK → Route, NOT NULL |
| `sequence_in_route` | int | NOT NULL |
| `assigned_at` | timestamptz | NOT NULL |
| `started_at` | timestamptz | nullable |
| `completed_at` | timestamptz | nullable |
| `is_override` | boolean | NOT NULL, default false |
| `override_reason` | text | nullable, required if `is_override` |

### `Route`

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `tenant_id` | UUID | RLS key |
| `technician_id` | UUID | FK → Technician |
| `shift_date` | date | NOT NULL |
| `status` | enum(draft, pending_revert, committed, completed) | `pending_revert` enforces the 2-minute dispatcher window (clarification Q3) |
| `total_distance_meters` | int | NOT NULL |
| `total_duration_seconds` | int | NOT NULL |
| `optimality_gap_pct` | numeric(5,2) | NOT NULL, ≤ 5.0 per SC-007 |
| `committed_at` | timestamptz | nullable |
| `revert_window_expires_at` | timestamptz | nullable (set when status=pending_revert) |
| `created_at` / `updated_at` | timestamptz | NOT NULL |

`pending_revert` → `committed` transition: automatic via Celery task at `revert_window_expires_at`; dispatcher-initiated revert flips back to `draft` and re-triggers optimization.

### `ServiceTerritory`

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `tenant_id` | UUID | RLS key |
| `name` | string | NOT NULL |
| `boundary` | geography(Polygon, 4326) | NOT NULL | PostGIS or simple bounding box |
| `dispatch_priority` | int | NOT NULL, default 0 | Lower number = higher priority |
| `is_active` | boolean | NOT NULL, default true |

### `Skill` (managed per-tenant taxonomy per FR-010)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `tenant_id` | UUID | RLS key |
| `code` | string | NOT NULL, tenant-scoped UNIQUE |
| `display_name` | string | NOT NULL |
| `trade` | enum(HVAC, Plumbing, Electrical) | NOT NULL |
| `is_active` | boolean | NOT NULL, default true |
| `created_at` / `updated_at` | timestamptz | NOT NULL |

`Job.required_skills` and `Technician.skills` are FK references (or string codes matching `Skill.code`) validated against this table on create/update (per task T175).

## Bounded Context 3: Dispatch

### `User`

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `tenant_id` | UUID | RLS key (TenantAdmin can see all in their tenant) |
| `email` | string | NOT NULL, UNIQUE within tenant |
| `password_hash` | string | NOT NULL (bcrypt via passlib) |
| `role` | enum(Dispatcher, Manager, TenantAdmin) | NOT NULL, per spec clarification Q2 |
| `is_active` | boolean | NOT NULL, default true |
| `mfa_secret` | string | nullable, TOTP |
| `last_login_at` | timestamptz | nullable |
| `created_at` / `updated_at` | timestamptz | NOT NULL |

### `Tenant`

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `name` | string | NOT NULL |
| `is_active` | boolean | NOT NULL, default true |
| `created_at` | timestamptz | NOT NULL |

`Tenant` is intentionally NOT tenant-scoped (it is the tenant). TenantAdmin role bypasses RLS for tenant-level operations.

### `DispatchOverride`

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `tenant_id` | UUID | RLS key |
| `actor_id` | UUID | FK → User, must be Manager or TenantAdmin (FR-008, clarification Q2) |
| `target_type` | enum(assignment, route, capacity, overtime) | |
| `target_id` | UUID | |
| `reason` | text | NOT NULL |
| `before_state` | jsonb | |
| `after_state` | jsonb | |
| `created_at` | timestamptz | NOT NULL |

### `ReplanEvent`

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `tenant_id` | UUID | RLS key |
| `trigger` | enum(job_cancelled, urgent_job_received, technician_delayed, traffic_change, manual) | |
| `affected_route_ids` | UUID[] | |
| `solve_duration_ms` | int | |
| `optimality_gap_pct` | numeric(5,2) | |
| `dispatcher_reverted` | boolean | default false |
| `committed_at` | timestamptz | NOT NULL |

## Cross-Cutting

### `PIIAccessLog` (NFR-003)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `tenant_id` | UUID | RLS key |
| `actor_id` | UUID | FK → User |
| `customer_id` | UUID | FK → Customer |
| `fields_accessed` | string[] | e.g. `["name", "phone"]` — never the values |
| `purpose` | text | e.g. "dispatch_notification_send" |
| `created_at` | timestamptz | NOT NULL |

12-month retention minimum (NFR-002).

## Identity & Uniqueness Rules

- `tenant_id` is a UUIDv4 generated server-side; never client-supplied
- `(tenant_id, email)` UNIQUE on `User`
- `(tenant_id, job.external_ref)` UNIQUE nullable on `Job` for CRM correlation
- `Job.id` is the public ID surfaced in URLs and webhooks
- `Technician.id` is the public ID in dispatcher UI
- `Route` UNIQUE on `(tenant_id, technician_id, shift_date, status IN ('pending_revert', 'committed'))` — at most one active route per technician per shift

## Lifecycle / State Transitions Summary

The state machine for `Job.lifecycle_state` and the `Route.status` machine (with the 2-minute revert window) are the two critical lifecycle controls. Both are enforced in the domain layer; repository methods that violate transitions raise `InvalidStateTransition` and emit an audit entry.

## Validation Rules (selected)

- `Job.time_window_end` must be ≥ `Job.time_window_start` if both are non-null
- `Technician.capacity_hours_per_day` must be > 0 and ≤ 24
- `Route.optimality_gap_pct` must be ≤ 5.0 on `commit`; > 5.0 is allowed in `draft` but triggers a warning
- `User.role` transitions only via TenantAdmin action with audit entry
- `Customer.gdpr_erasure_requested_at` triggers a 30-day grace period; on expiry, PII fields are zeroed and a tombstone Customer row is retained for FK integrity
