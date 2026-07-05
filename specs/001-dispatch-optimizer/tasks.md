# Tasks: DispatchIQ — AI Dispatch & Route Optimizer

**Input**: Design documents from `/specs/001-dispatch-optimizer/`
- Plan: [plan.md](./plan.md)
- Spec: [spec.md](./spec.md)
- Data Model: [data-model.md](./data-model.md)
- Research: [research.md](./research.md)
- Contracts: [contracts/](./contracts/)
- Quickstart: [quickstart.md](./quickstart.md)

**Tests**: Constitution Principle III mandates test-first; tests are included per story.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Web app layout per plan.md:
- Backend: `backend/src/dispatchiq/`, `backend/tests/`
- Frontend: `frontend/src/`, `frontend/tests/`
- Infrastructure: `docker-compose.yml`, `k8s/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, repository structure, local development environment.

- [X] T001 Create repository layout per `plan.md` (backend/, frontend/, docker-compose.yml, k8s/, .github/workflows/)
- [X] T002 Initialize Python 3.12 backend project with FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, OR-Tools in `backend/pyproject.toml`
- [X] T003 [P] Initialize React (Vite) frontend with TypeScript in `frontend/package.json`
- [X] T004 [P] Configure linting: ruff + mypy (backend) in `backend/pyproject.toml`; eslint + prettier (frontend) in `frontend/.eslintrc`
- [X] T005 [P] Configure pre-commit hooks (ruff, mypy, prettier, eslint) in `.pre-commit-config.yaml`
- [X] T006 [P] Author `docker-compose.yml` with services: postgres+pgvector, redis, rabbitmq, backend, frontend, workers, mapbox-mock
- [X] T007 [P] Author `backend/Dockerfile` and `frontend/Dockerfile` (multi-stage)
- [X] T008 [P] Create `.env.example` with all required env vars (DATABASE_URL, REDIS_URL, RABBITMQ_URL, MAPBOX_TOKEN, TWILIO_*, SENDGRID_*, JWT_*, WEBHOOK_SECRET_*) in `.env.example`
- [X] T009 [P] Set up CI workflow: lint + unit + integration + contract + security scan in `.github/workflows/ci.yml`
- [X] T010 [P] Create `Makefile` with `up`, `down`, `migrate`, `seed-demo`, `test`, `lint`, `load-test` targets

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented.

**CRITICAL**: No user story work can begin until this phase is complete.

- [X] T011 Create base SQLAlchemy `Base` mixin with `tenant_id`, `created_at`, `updated_at`, RLS helpers in `backend/src/dispatchiq/infrastructure/persistence/base.py`
- [X] T012 [P] Configure Alembic with multi-tenant migration template in `backend/src/dispatchiq/infrastructure/persistence/migrations/env.py`
- [X] T013 [P] Implement JWT RS256 auth (encode/decode, key management) in `backend/src/dispatchiq/infrastructure/auth/jwt.py`
- [X] T014 [P] Implement RBAC role enum and `require_role` dependency factory in `backend/src/dispatchiq/presentation/api/deps.py`
- [X] T015 [P] Implement tenant-context middleware (sets `app.tenant_id` PG setting per request) in `backend/src/dispatchiq/presentation/middleware/tenant_context.py`
- [X] T016 [P] Implement correlation-id middleware in `backend/src/dispatchiq/presentation/middleware/correlation_id.py`
- [X] T017 [P] Implement PII redaction middleware in `backend/src/dispatchiq/presentation/middleware/pii_redaction.py`
- [X] T018 [P] Configure structlog JSON logging with correlation/tenant/user IDs in `backend/src/dispatchiq/infrastructure/observability/logging.py`
- [X] T019 [P] Configure OpenTelemetry TracerProvider with OTLP exporter in `backend/src/dispatchiq/infrastructure/observability/tracing.py`
- [X] T020 [P] Configure Celery app with RabbitMQ broker and Redis result backend in `backend/src/dispatchiq/infrastructure/messaging/celery_app.py`
- [X] T021 [P] Define RabbitMQ topic exchange `dispatchiq.events` and event envelope base class in `backend/src/dispatchiq/infrastructure/messaging/events.py`
- [X] T022 [P] Implement Redis client with per-tenant namespacing in `backend/src/dispatchiq/infrastructure/cache/redis.py`
- [X] T023 [P] Implement Mapbox client port and httpx-backed adapter with retry, cache, last-cached fallback in `backend/src/dispatchiq/infrastructure/mapbox/client.py` and `backend/src/dispatchiq/infrastructure/mapbox/cache.py`
- [X] T024 [P] Implement parts API client port and adapter in `backend/src/dispatchiq/infrastructure/parts_api/client.py`
- [X] T025 [P] Implement NotificationGateway port and Twilio SMS + SendGrid Email adapters in `backend/src/dispatchiq/infrastructure/notifications/`
- [X] T026 [P] Create Alembic initial migration: tenants, users, RLS policies, pgvector extension in `backend/src/dispatchiq/infrastructure/persistence/migrations/versions/0001_initial.py`
- [X] T027 [P] Create seed script: demo tenant, 3 users (1 TenantAdmin + 2 Managers), 5 Dispatchers, 15 Technicians, 40 jobs, 5 territories in `backend/scripts/seed_demo.py`
- [X] T028 [P] Configure FastAPI app, error handlers, OpenAPI schema generation in `backend/src/dispatchiq/presentation/main.py`
- [X] T029 [P] Add `/v1/health` endpoint with DB/Redis/RabbitMQ checks in `backend/src/dispatchiq/presentation/api/v1/health.py`
- [X] T030 [P] Add webhook signature verification utility (HMAC-SHA256) in `backend/src/dispatchiq/presentation/middleware/webhook_signature.py`

**Checkpoint**: Foundation ready — user story implementation can now begin in parallel.

---

## Phase 3: User Story 1 — Job Dispatch with Skill/Parts Matching (Priority: P1) 🎯 MVP

**Goal**: Match open jobs to qualified, available technicians based on skills, parts availability, location, and capacity.

**Independent Test**: Create a set of open jobs and available technicians with defined skills and parts; run the dispatcher; verify each job is assigned to a technician who has the required skills and access to required parts, and unassignable jobs surface with documented gaps (matches quickstart Scenario 3).

### Tests for User Story 1

> Write these tests FIRST; ensure they FAIL before implementation.

- [X] T031 [P] [US1] Unit test: skill-matching matrix (intersect job.required_skills with technician.skills) in `backend/tests/unit/domain/job_management/test_skill_matching.py`
- [X] T032 [P] [US1] Unit test: parts-availability check (resolve required_parts against parts cache) in `backend/tests/unit/application/test_parts_availability.py`
- [X] T033 [P] [US1] Unit test: unassignable-job reason builder in `backend/tests/unit/domain/job_management/test_unassignable_reason.py`
- [X] T034 [P] [US1] Contract test: `POST /v1/jobs` OpenAPI conformance in `backend/tests/contract/test_jobs_create.py`
- [X] T035 [P] [US1] Integration test: dispatcher can create, list, and fetch jobs (RLS tenant-scoped) in `backend/tests/integration/test_jobs_lifecycle.py`
- [X] T036 [P] [US1] Integration test: cross-tenant job read returns 404 (not 403) in `backend/tests/integration/test_tenant_isolation_jobs.py`

### Implementation for User Story 1

- [X] T037 [P] [US1] Create `Job` domain entity with 8-state lifecycle in `backend/src/dispatchiq/domain/job_management/entities.py`
- [X] T038 [P] [US1] Create `Customer` domain entity with GDPR consent flags in `backend/src/dispatchiq/domain/job_management/entities.py`
- [X] T039 [P] [US1] Create `Technician` domain entity with skills, capacity, status in `backend/src/dispatchiq/domain/scheduling_routing/entities.py`
- [X] T040 [P] [US1] Create `Skill` and `Priority` value objects in `backend/src/dispatchiq/domain/job_management/value_objects.py`
- [X] T041 [P] [US1] Create `JobStateTransition` domain service enforcing valid transitions in `backend/src/dispatchiq/domain/job_management/services.py`
- [X] T042 [P] [US1] Create `SkillMatching` domain service (pure function) in `backend/src/dispatchiq/domain/job_management/services.py`
- [X] T043 [US1] Implement `JobRepository` port and SQLAlchemy adapter in `backend/src/dispatchiq/application/ports/job_repository.py` and `backend/src/dispatchiq/infrastructure/persistence/repositories/job_repository.py`
- [X] T044 [US1] Implement `TechnicianRepository` port and SQLAlchemy adapter in `backend/src/dispatchiq/application/ports/technician_repository.py` and `backend/src/dispatchiq/infrastructure/persistence/repositories/technician_repository.py`
- [X] T045 [P] [US1] Implement `PartsClient` adapter in `backend/src/dispatchiq/infrastructure/parts_api/client.py`
- [X] T046 [US1] Implement `MatchJobsToTechnicians` use case in `backend/src/dispatchiq/application/use_cases/match_jobs_to_technicians.py`
- [X] T047 [US1] Implement `CreateJob` and `ListJobs` use cases in `backend/src/dispatchiq/application/use_cases/job_commands.py`
- [X] T048 [US1] Wire `POST /v1/jobs` and `GET /v1/jobs` endpoints in `backend/src/dispatchiq/presentation/api/v1/jobs.py`
- [X] T049 [US1] Wire `GET /v1/jobs/{id}` and `PATCH /v1/jobs/{id}/state` endpoints in `backend/src/dispatchiq/presentation/api/v1/jobs.py`
- [X] T050 [US1] Add Pydantic request/response schemas in `backend/src/dispatchiq/presentation/schemas/jobs.py`
- [X] T051 [US1] Add structured logging (job_id, tenant_id, dispatcher_id) in match/create use cases
- [ ] T173 [P] [US1] Create `Skill` domain entity (managed taxonomy) in `backend/src/dispatchiq/domain/scheduling_routing/entities.py`
- [ ] T174 [US1] Implement `SkillRepository` port and SQLAlchemy adapter in `backend/src/dispatchiq/application/ports/skill_repository.py` and `backend/src/dispatchiq/infrastructure/persistence/repositories/skill_repository.py`
- [ ] T175 [US1] Validate required_skills against managed taxonomy on job create/update in `backend/src/dispatchiq/application/use_cases/job_commands.py`
- [ ] T052 [P] [US1] Frontend: dispatcher "Create Job" form in `frontend/src/components/dispatcher/CreateJobForm.tsx`
- [ ] T053 [P] [US1] Frontend: job list and detail views in `frontend/src/pages/dispatcher/JobsPage.tsx`
- [ ] T054 [P] [US1] Frontend: API client with typed wrappers in `frontend/src/services/api/jobs.ts`
- [ ] T055 [P] [US1] E2E test: dispatcher creates job, sees it in list (Playwright) in `frontend/tests/e2e/dispatcher-jobs.spec.ts`

**Checkpoint**: User Story 1 fully functional — job CRUD + skill/parts matching + RLS isolation.

---

## Phase 4: User Story 2 — Route Optimization (Priority: P1) 🎯 MVP

**Goal**: Generate optimized routes for each technician's assigned jobs, minimizing total travel time while respecting time windows, priorities, and capacity; routes must be within 5% of theoretical optimum (SC-007).

**Independent Test**: Assign multiple jobs to one technician; run the optimizer; verify route order is within 5% of the shortest feasible path (matches quickstart Scenario 2).

### Tests for User Story 2

- [ ] T056 [P] [US2] Unit test: OR-Tools VRP model builder converts domain entities in `backend/tests/unit/infrastructure/optimization/test_vrp_model_builder.py`
- [ ] T057 [P] [US2] Unit test: optimality-gap calculator in `backend/tests/unit/domain/scheduling_routing/test_optimality_gap.py`
- [ ] T058 [P] [US2] Integration test: optimize a 12-job / 15-tech schedule end-to-end, assert gap ≤ 5% in `backend/tests/integration/test_optimization_pipeline.py`
- [ ] T059 [P] [US2] Integration test: time-window constraint enforced in `backend/tests/integration/test_optimization_time_windows.py`
- [ ] T060 [P] [US2] Integration test: Mapbox last-cached fallback (mock outage) in `backend/tests/integration/test_mapbox_fallback.py`
- [ ] T061 [P] [US2] Contract test: `POST /v1/routes/optimize` OpenAPI conformance in `backend/tests/contract/test_routes_optimize.py`

### Implementation for User Story 2

- [ ] T062 [P] [US2] Create `Route` domain entity with 4-state status (draft, pending_revert, committed, completed) in `backend/src/dispatchiq/domain/scheduling_routing/entities.py`
- [ ] T063 [P] [US2] Create `Assignment` domain entity in `backend/src/dispatchiq/domain/scheduling_routing/entities.py`
- [ ] T064 [P] [US2] Create `ServiceTerritory` domain entity in `backend/src/dispatchiq/domain/scheduling_routing/entities.py`
- [ ] T065 [P] [US2] Create `OptimizationSolver` port (abstract) in `backend/src/dispatchiq/application/ports/optimization_solver.py`
- [ ] T066 [US2] Implement OR-Tools CP-SAT adapter in `backend/src/dispatchiq/infrastructure/optimization/ortools_adapter.py`
- [ ] T067 [US2] Implement `OptimizeRoute` use case wrapping solver with OTel span + optimality-gap attribute in `backend/src/dispatchiq/application/use_cases/optimize_route.py`
- [ ] T068 [US2] Implement `RouteRepository` port and SQLAlchemy adapter in `backend/src/dispatchiq/application/ports/route_repository.py` and `backend/src/dispatchiq/infrastructure/persistence/repositories/route_repository.py`
- [ ] T069 [US2] Implement Celery `optimize_route` task with timeout + checkpoint to Redis in `backend/src/dispatchiq/workers/optimize_route_worker.py`
- [ ] T070 [US2] Publish `route.optimization_requested` and consume `route.optimized` events in `backend/src/dispatchiq/infrastructure/messaging/handlers/optimization.py`
- [ ] T071 [US2] Wire `POST /v1/routes/optimize`, `GET /v1/routes`, `POST /v1/routes/{id}/revert` endpoints in `backend/src/dispatchiq/presentation/api/v1/routes.py`
- [ ] T072 [US2] Add Pydantic schemas in `backend/src/dispatchiq/presentation/schemas/routes.py`
- [ ] T073 [P] [US2] Frontend: route list with optimality-gap display in `frontend/src/components/dispatcher/RouteList.tsx`
- [ ] T074 [P] [US2] Frontend: "Optimize Today" action + loading state in `frontend/src/pages/dispatcher/SchedulePage.tsx`
- [ ] T075 [P] [US2] Frontend: stale-map-data banner component in `frontend/src/components/dispatcher/StaleMapBanner.tsx`
- [ ] T076 [P] [US2] E2E test: dispatcher clicks Optimize, routes render with gap ≤ 5% (Playwright) in `frontend/tests/e2e/optimize.spec.ts`

**Checkpoint**: User Stories 1 AND 2 work independently — MVP achievable.

---

## Phase 5: User Story 3 — Live Re-planning on Disruptions (Priority: P2)

**Goal**: Automatically re-plan routes and assignments when disruptions occur (cancellations, new urgent jobs, technician delays, traffic changes); support a 2-minute dispatcher revert window.

**Independent Test**: Trigger a cancellation or new urgent job on an active schedule; verify re-plan executes within 2 minutes, route flips to `pending_revert`, and revert action restores the previous draft (matches quickstart Scenario 4).

### Tests for User Story 3

- [ ] T077 [P] [US3] Unit test: revert window timer (120s) in `backend/tests/unit/domain/scheduling_routing/test_revert_window.py`
- [ ] T078 [P] [US3] Unit test: re-plan trigger dispatch (event → use case) in `backend/tests/unit/application/test_replan_dispatch.py`
- [ ] T079 [P] [US3] Integration test: cancellation triggers re-plan within 2 minutes in `backend/tests/integration/test_replan_on_cancellation.py`
- [ ] T080 [P] [US3] Integration test: urgent job arrival triggers re-plan in `backend/tests/integration/test_replan_on_urgent.py`
- [ ] T081 [P] [US3] Integration test: technician delay event recomputes downstream ETAs in `backend/tests/integration/test_replan_on_delay.py`
- [ ] T082 [P] [US3] Contract test: `POST /v1/routes/{id}/revert` enforces 409 after window in `backend/tests/contract/test_route_revert.py`
- [ ] T083 [P] [US3] Contract test: `POST /v1/dispatch/replan` OpenAPI conformance in `backend/tests/contract/test_dispatch_replan.py`

### Implementation for User Story 3

- [ ] T084 [P] [US3] Create `ReplanEvent` domain entity in `backend/src/dispatchiq/domain/dispatch/entities.py`
- [ ] T085 [P] [US3] Create `DisruptionType` and `RouteStatus` enums in `backend/src/dispatchiq/domain/scheduling_routing/value_objects.py`
- [ ] T086 [US3] Implement `TriggerReplan` use case in `backend/src/dispatchiq/application/use_cases/trigger_replan.py`
- [ ] T087 [US3] Implement Celery `replan_worker` subscribing to `job.cancelled`, `job.urgent`, `technician.delayed` events in `backend/src/dispatchiq/workers/replan_worker.py`
- [ ] T088 [US3] Implement revert-window confirmation task (Celery ETA task at +120s) in `backend/src/dispatchiq/workers/revert_window_worker.py`
- [ ] T089 [US3] Publish `route.optimized` (status=pending_revert) and `route.reverted` events from use cases
- [ ] T090 [US3] Wire `POST /v1/dispatch/replan` and `POST /v1/routes/{id}/revert` endpoints in `backend/src/dispatchiq/presentation/api/v1/dispatch.py`
- [ ] T091 [US3] Add Pydantic schemas for replan requests/responses in `backend/src/dispatchiq/presentation/schemas/dispatch.py`
- [ ] T092 [P] [US3] Frontend: live re-plan notification toast with countdown in `frontend/src/components/dispatcher/ReplanToast.tsx`
- [ ] T093 [P] [US3] Frontend: revert button (enabled only when status=pending_revert) in `frontend/src/components/dispatcher/RouteActions.tsx`
- [ ] T094 [P] [US3] E2E test: cancel mid-route job, verify re-plan + revert flow (Playwright) in `frontend/tests/e2e/replan.spec.ts`

**Checkpoint**: User Stories 1, 2, AND 3 work independently.

---

## Phase 6: User Story 4 — ETA Prediction & Customer Notifications (Priority: P2)

**Goal**: Calculate accurate ETAs from current location, route, and traffic; notify customers via SMS and Email when ETAs change beyond a configurable threshold; ≥ 90% of notifications within 5 minutes of actual arrival (SC-005).

**Independent Test**: Simulate a technician route; push location updates; verify ETAs are published and notifications are triggered at appropriate thresholds (matches quickstart Scenario 6).

### Tests for User Story 4

- [ ] T095 [P] [US4] Unit test: ETA calculation from current position + remaining route in `backend/tests/unit/application/test_eta_calculation.py`
- [ ] T096 [P] [US4] Unit test: threshold breach detector in `backend/tests/unit/domain/dispatch/test_threshold_detector.py`
- [ ] T097 [P] [US4] Integration test: location update recomputes ETA and publishes `eta.recalculated` in `backend/tests/integration/test_eta_recomputation.py`
- [ ] T098 [P] [US4] Integration test: SMS + Email both delivered (mocked Twilio/SendGrid) in `backend/tests/integration/test_notification_delivery.py`
- [ ] T099 [P] [US4] Integration test: customer with no consent receives no notification in `backend/tests/integration/test_consent_enforcement.py`
- [ ] T100 [P] [US4] Contract test: `POST /v1/notifications/eta` and `POST /v1/technicians/{id}/location` in `backend/tests/contract/test_notifications.py`

### Implementation for User Story 4

- [ ] T101 [P] [US4] Create ETA-related fields on `Route` and `Assignment` entities (started_at, completed_at, current_eta)
- [ ] T102 [US4] Implement `CalculateETA` use case in `backend/src/dispatchiq/application/use_cases/calculate_eta.py`
- [ ] T103 [US4] Implement Celery `eta_worker` consuming `technician.location` events in `backend/src/dispatchiq/workers/eta_worker.py`
- [ ] T104 [US4] Implement Celery `notification_worker` consuming `notification.requested` events in `backend/src/dispatchiq/workers/notification_worker.py`
- [ ] T105 [US4] Implement Twilio SMS adapter in `backend/src/dispatchiq/infrastructure/notifications/twilio_sms.py`
- [ ] T106 [US4] Implement SendGrid Email adapter in `backend/src/dispatchiq/infrastructure/notifications/sendgrid_email.py`
- [ ] T107 [US4] Wire `POST /v1/technicians/{id}/location` endpoint in `backend/src/dispatchiq/presentation/api/v1/technicians.py`
- [ ] T108 [US4] Wire `POST /v1/notifications/eta` endpoint in `backend/src/dispatchiq/presentation/api/v1/notifications.py`
- [ ] T109 [P] [US4] Frontend: customer ETA display in dispatcher view in `frontend/src/components/dispatcher/ETADisplay.tsx`
- [ ] T110 [P] [US4] E2E test: location update triggers ETA notification (Playwright + mocked providers) in `frontend/tests/e2e/eta-notification.spec.ts`

**Checkpoint**: User Stories 1, 2, 3, AND 4 work independently.

---

## Phase 7: User Story 5 — Capacity & Overtime Guardrails (Priority: P3)

**Goal**: Respect technician capacity limits and overtime thresholds; allow Manager override with audit; log all overrides (FR-006, FR-009).

**Independent Test**: Load a technician to capacity; verify no additional jobs auto-assigned; attempt manual override as Dispatcher (denied) then as Manager (allowed with audit entry) (matches quickstart Scenario 7).

### Tests for User Story 5

- [ ] T111 [P] [US5] Unit test: capacity check (sum assigned hours vs limit) in `backend/tests/unit/domain/scheduling_routing/test_capacity_check.py`
- [ ] T112 [P] [US5] Unit test: overtime threshold check in `backend/tests/unit/domain/scheduling_routing/test_overtime_check.py`
- [ ] T113 [P] [US5] Integration test: capacity-exhausted technician not auto-assigned in `backend/tests/integration/test_capacity_auto_assignment.py`
- [ ] T114 [P] [US5] Integration test: Dispatcher override attempt returns 403; Manager override succeeds in `backend/tests/integration/test_override_rbac.py`
- [ ] T115 [P] [US5] Integration test: override creates `DispatchOverride` audit entry in `backend/tests/integration/test_override_audit.py`
- [ ] T116 [P] [US5] Contract test: `POST /v1/dispatch/overrides` OpenAPI conformance in `backend/tests/contract/test_dispatch_overrides.py`

### Implementation for User Story 5

- [ ] T117 [P] [US5] Create `DispatchOverride` domain entity in `backend/src/dispatchiq/domain/dispatch/entities.py`
- [ ] T118 [P] [US5] Create `OverrideType` enum (assignment, route, capacity, overtime) in `backend/src/dispatchiq/domain/dispatch/value_objects.py`
- [ ] T119 [US5] Implement `CapacityCheck` and `OvertimeCheck` domain services in `backend/src/dispatchiq/domain/scheduling_routing/services.py`
- [ ] T120 [US5] Integrate capacity/overtime checks into `OptimizeRoute` use case (warn before confirm)
- [ ] T121 [US5] Implement `ApplyOverride` use case in `backend/src/dispatchiq/application/use_cases/apply_override.py`
- [ ] T122 [US5] Implement `OverrideRepository` port and SQLAlchemy adapter in `backend/src/dispatchiq/application/ports/override_repository.py` and `backend/src/dispatchiq/infrastructure/persistence/repositories/override_repository.py`
- [ ] T123 [US5] Wire `POST /v1/dispatch/overrides` endpoint with Manager+ role gate in `backend/src/dispatchiq/presentation/api/v1/dispatch.py`
- [ ] T124 [US5] Add Pydantic schemas in `backend/src/dispatchiq/presentation/schemas/dispatch.py`
- [ ] T125 [P] [US5] Frontend: capacity warning display on optimization in `frontend/src/components/dispatcher/CapacityWarning.tsx`
- [ ] T126 [P] [US5] Frontend: override modal with reason field (Manager-only) in `frontend/src/components/dispatcher/OverrideModal.tsx`
- [ ] T127 [P] [US5] E2E test: Dispatcher blocked, Manager override succeeds (Playwright) in `frontend/tests/e2e/override.spec.ts`

**Checkpoint**: User Stories 1–5 work independently with audit trail.

---

## Phase 8: User Story 6 — Tech Mobile Experience (Priority: P3)

**Goal**: Mobile-responsive interface for technicians to view their schedule, route, and job details; mark jobs complete to trigger downstream ETA recompute.

**Independent Test**: Log in as a technician on a mobile browser; verify day's schedule in route order, job details accessible, completion flow updates the dispatch system (matches quickstart Scenario 1).

### Tests for User Story 6

- [ ] T128 [P] [US6] Unit test: technician-scoped data access (filters to assigned jobs only) in `backend/tests/unit/application/test_technician_scope.py`
- [ ] T129 [P] [US6] Integration test: technician can read only their own route in `backend/tests/integration/test_technician_route_access.py`
- [ ] T130 [P] [US6] Integration test: marking job complete publishes state-changed event and recomputes next ETA in `backend/tests/integration/test_job_complete_flow.py`
- [ ] T131 [P] [US6] Contract test: technician endpoints OpenAPI conformance in `backend/tests/contract/test_technician_routes.py`

### Implementation for User Story 6

- [ ] T132 [P] [US6] Implement `TechnicianScopedQuery` helper (filters by JWT user_id) in `backend/src/dispatchiq/application/ports/queries.py`
- [ ] T133 [US6] Wire `GET /v1/technicians/me/route` endpoint in `backend/src/dispatchiq/presentation/api/v1/technicians.py`
- [ ] T134 [US6] Wire `GET /v1/technicians/me/jobs/{id}` endpoint in `backend/src/dispatchiq/presentation/api/v1/technicians.py`
- [ ] T135 [US6] Wire `POST /v1/technicians/me/jobs/{id}/complete` endpoint in `backend/src/dispatchiq/presentation/api/v1/technicians.py`
- [ ] T136 [P] [US6] Frontend: mobile-responsive layout shell in `frontend/src/components/technician/MobileShell.tsx`
- [ ] T137 [P] [US6] Frontend: technician "My Route" page in `frontend/src/pages/technician/MyRoutePage.tsx`
- [ ] T138 [P] [US6] Frontend: job detail page with skills/parts/notes in `frontend/src/pages/technician/JobDetailPage.tsx`
- [ ] T139 [P] [US6] Frontend: "Mark Complete" action + loading state in `frontend/src/components/technician/CompleteJobButton.tsx`
- [ ] T140 [P] [US6] Frontend: API client for technician endpoints in `frontend/src/services/api/technician.ts`
- [ ] T141 [P] [US6] E2E test: technician login → view route → complete job (Playwright mobile viewport) in `frontend/tests/e2e/technician-mobile.spec.ts`

**Checkpoint**: All 6 user stories functional; MVP+ complete.

---

## Phase 9: Webhooks, GDPR, Polish & Cross-Cutting Concerns

**Purpose**: Cross-cutting concerns affecting multiple user stories; production-readiness.

- [ ] T142 [P] Implement `POST /v1/webhooks/parts/availability` endpoint with HMAC verification in `backend/src/dispatchiq/presentation/api/v1/webhooks/parts.py`
- [ ] T143 [P] Implement `POST /v1/webhooks/crm/jobs` endpoint (CRM intake, IR-004) in `backend/src/dispatchiq/presentation/api/v1/webhooks/crm.py`
- [ ] T144 [P] Implement `POST /v1/webhooks/twilio/sms/inbound` endpoint in `backend/src/dispatchiq/presentation/api/v1/webhooks/twilio.py`
- [ ] T145 [P] Implement `POST /v1/webhooks/mapbox/status` endpoint in `backend/src/dispatchiq/presentation/api/v1/webhooks/mapbox.py`
- [ ] T146 Implement GDPR data-subject rights endpoints: access, rectification, erasure, and portability (FR-011) in `backend/src/dispatchiq/presentation/api/v1/gdpr.py`
- [ ] T147 [P] Implement GDPR erasure Celery task (30-day grace + tombstone retention) in `backend/src/dispatchiq/workers/gdpr_erasure_worker.py`
- [ ] T148 [P] Implement monthly optimality-gap metrics job (feeds SC-007) in `backend/src/dispatchiq/workers/monthly_metrics_worker.py`
- [ ] T149 [P] Author k8s manifests: backend, worker, frontend, ingress, secrets in `k8s/overlays/prod/`
- [ ] T150 [P] Add Helm chart or kustomize overlays for staging + production in `k8s/overlays/`
- [ ] T151 [P] Author `backend/observability/grafana-dashboard.json` with RED/USE panels
- [ ] T152 [P] Author `backend/observability/alert-rules.yaml` for SLO violations (error rate, p95 latency, uptime)
- [ ] T153 [P] Add OWASP API Top 10 middleware: rate limiting, request size, CORS in `backend/src/dispatchiq/presentation/middleware/`
- [ ] T154 [P] Add secret scanning (trufflehog / gitleaks) to CI in `.github/workflows/secret-scan.yml`
- [ ] T155 [P] Add dependency vulnerability scanning (pip-audit, npm audit) to CI in `.github/workflows/depscan.yml`
- [ ] T156 [P] Documentation: API reference generated from OpenAPI in `docs/api/`
- [ ] T157 [P] Documentation: architecture diagram (C4 model) in `docs/architecture/`
- [ ] T158 Run all 10 quickstart.md scenarios end-to-end and capture evidence in `docs/quickstart-evidence/`
- [ ] T159 [P] Performance: Locust load test, verify p95 ≤ 30s optimization, zero 5xx in `backend/tests/load/`
- [ ] T160 [P] Security: run tenant-isolation test suite in `backend/tests/integration/test_tenant_isolation.py`
- [ ] T161 [P] Code coverage report; verify ≥ 80% on new code, ≥ 90% on domain in `backend/coverage/`
- [ ] T162 Run `/speckit.converge` and resolve any remaining gaps
- [ ] T172 [P] Add commit-msg validator enforcing `TaskID: T###` pattern in `.github/workflows/commit-msg.yml`
- [ ] T176 [P] Implement PII access logging middleware that writes `PIIAccessLog` on every read of PII fields (Customer name, phone, email, address) in `backend/src/dispatchiq/presentation/middleware/pii_access_audit.py`
- [ ] T177 [P] Implement CSV batch import CLI tool for technicians + initial job import (IR-001) in `backend/scripts/csv_import.py`
- [ ] T178 [P] Implement `AuditLog` port + SQLAlchemy adapter + auto-emit decorator that records every state transition, override, and re-plan (FR-009) in `backend/src/dispatchiq/application/ports/audit_log.py` and `backend/src/dispatchiq/infrastructure/persistence/repositories/audit_log.py`
- [ ] T179 [P] Configure Postgres pgcrypto (or AWS KMS-backed) column-level encryption for PII fields (Customer.name, phone, email, address; User.email) per FR-012 in `backend/src/dispatchiq/infrastructure/persistence/encryption.py`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **User Stories (Phase 3–8)**: All depend on Foundational phase completion
  - US1 and US2 are co-MVP (both P1) and can be worked in parallel after Foundation
  - US3, US4 depend on US1+US2 (need jobs + routes in place) but should be independently testable
  - US5 depends on US2 (capacity checks run during optimization) but is independently testable
  - US6 depends on US1+US2+US4 (technician mobile reads routes and triggers ETAs) but is independently testable
- **Polish (Phase 9)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: Can start after Phase 2 — no dependencies on other stories
- **US2 (P1)**: Can start after Phase 2 — uses US1's Job/Technician entities but is independently testable
- **US3 (P2)**: Can start after Phase 2 — uses US1+US2 entities; independently testable
- **US4 (P2)**: Can start after Phase 2 — uses US1+US2 entities; independently testable
- **US5 (P3)**: Can start after Phase 2 — uses US1+US2 entities; independently testable
- **US6 (P3)**: Can start after Phase 2 — uses US1+US2 entities; independently testable

### Within Each User Story

- Tests MUST be written and FAIL before implementation (TDD)
- Domain entities before repositories
- Repositories before use cases
- Use cases before endpoints
- Backend endpoints before frontend components

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel
- All Foundational tasks marked [P] can run in parallel
- Once Foundational phase completes, US1 and US2 can start in parallel (both P1)
- US3, US4, US5, US6 can run in parallel with each other after their dependency stories
- All test tasks for a story marked [P] can run in parallel
- Domain entities within a story marked [P] can run in parallel
- Frontend tasks within a story marked [P] can run in parallel

---

## Parallel Examples

### Phase 2 (Foundational) — Run all [P] tasks in parallel

```bash
# Launch all parallel foundational tasks:
Task: "Create base SQLAlchemy mixin in backend/src/dispatchiq/infrastructure/persistence/base.py"
Task: "Configure Alembic in backend/src/dispatchiq/infrastructure/persistence/migrations/env.py"
Task: "Implement JWT RS256 in backend/src/dispatchiq/infrastructure/auth/jwt.py"
Task: "Implement RBAC in backend/src/dispatchiq/presentation/api/deps.py"
Task: "Implement tenant-context middleware in backend/src/dispatchiq/presentation/middleware/tenant_context.py"
Task: "Configure structlog in backend/src/dispatchiq/infrastructure/observability/logging.py"
# ... etc
```

### User Story 1 — Run tests + models in parallel

```bash
# Tests (write first, must fail):
Task: "Skill matching unit test in backend/tests/unit/domain/job_management/test_skill_matching.py"
Task: "Parts availability unit test in backend/tests/unit/application/test_parts_availability.py"
Task: "Unassignable reason unit test in backend/tests/unit/domain/job_management/test_unassignable_reason.py"
Task: "Contract test in backend/tests/contract/test_jobs_create.py"
Task: "Integration test in backend/tests/integration/test_jobs_lifecycle.py"

# Models (parallel, different files):
Task: "Job entity in backend/src/dispatchiq/domain/job_management/entities.py"
Task: "Customer entity in backend/src/dispatchiq/domain/job_management/entities.py"
Task: "Technician entity in backend/src/dispatchiq/domain/scheduling_routing/entities.py"
Task: "Value objects in backend/src/dispatchiq/domain/job_management/value_objects.py"
```

---

## Implementation Strategy

### MVP First (US1 + US2 — both P1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1 (Job CRUD + skill/parts matching)
4. Complete Phase 4: User Story 2 (Route optimization with 5% gap enforcement)
5. **STOP and VALIDATE**: Test US1+US2 independently against quickstart Scenarios 1, 2, 3
6. Deploy/demo — system can now match jobs to qualified technicians and produce optimized routes

### Incremental Delivery

1. Phase 1 + Phase 2 → Foundation ready
2. Add US1 → test → demo (dispatcher can create jobs and see them in the system)
3. Add US2 → test → demo (MVP! — dispatcher can run optimization and see routes)
4. Add US3 → test → demo (live re-planning with revert window)
5. Add US4 → test → demo (ETA notifications via SMS + Email)
6. Add US5 → test → demo (capacity guardrails with Manager override + audit)
7. Add US6 → test → demo (technician mobile experience)
8. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers after Foundation:

1. Developer A: US1 (Job CRUD + matching)
2. Developer B: US2 (Route optimization) — can start in parallel with A since entities are parallel
3. Developer C: US3 (Re-planning) — starts after A and B
4. Developer D: US4 (ETA + notifications) — starts after A and B
5. Developer E: US5 (Capacity guardrails) — starts after A and B
6. Developer F: US6 (Mobile tech experience) — starts after A, B, and D

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- Tests must fail before implementation (red-green-refactor)
- Commit after each task or logical group; reference task IDs per constitution workflow §Development Workflow
- Stop at any checkpoint to validate the story independently
- Avoid: vague tasks, same-file conflicts, cross-story dependencies that break independence
- Total: 162 tasks across 9 phases

---

## Phase 10: Convergence (Code-vs-Spec Gap Backlog)

**Purpose**: Backlog of remaining work identified by `/speckit.converge` against the current empty-code state. Each item traces to a specific spec/plan/constitution gap and is ordered CRITICAL → HIGH → MEDIUM → LOW for implementer triage. Per-FR/implementation tasks already enumerated in Phases 1–9 are not duplicated; this phase adds the cross-cutting items that the spec demands but which the per-story phases do not cleanly cover.

- [ ] T180 [P] CRITICAL Bootstrap backend package tree and `backend/pyproject.toml` per plan.md §Project Structure (F1, missing, Constitution I)
- [ ] T181 [P] CRITICAL Implement `AuditLog` port + SQLAlchemy adapter + auto-emit decorator on every Job state transition, ReplanEvent, and DispatchOverride (F10, missing, FR-009)
- [ ] T182 [P] CRITICAL Implement PII access logging middleware that writes `PIIAccessLog` on every read of Customer PII fields (F10, missing, NFR-003)
- [ ] T183 [P] CRITICAL Author Alembic initial migration creating tenants, users, and RLS policies on every tenant-scoped table (`backend/src/dispatchiq/infrastructure/persistence/migrations/versions/0001_initial.py`) (F4, missing, Constitution V)
- [ ] T184 [P] CRITICAL Implement Postgres pgcrypto (or KMS-backed) column-level encryption for Customer PII fields and User.email (F12, missing, FR-012)
- [ ] T185 [P] HIGH Implement CSV batch import CLI tool for technicians + initial job import per IR-001 (F11, missing, IR-001)
- [ ] T186 [P] HIGH Implement GDPR data portability export endpoint (machine-readable JSON) alongside access/rectification/erasure (F9, missing, FR-011)
- [ ] T187 [P] HIGH Implement managed `Skill` taxonomy entity + repository + validation per FR-010 (F17, missing, FR-010)
- [ ] T188 [P] HIGH Configure Postgres WAL archiving + automated failover (Patroni or managed PG) for RTO 30m / RPO 5m (F19, missing, NFR-005)
- [ ] T189 [P] HIGH Implement configurable data retention scheduler and audit log 12-month retention enforcement (F20 of analysis, missing, NFR-002)
- [ ] T190 [P] MEDIUM Add Prometheus `/metrics` endpoint exposing RED/USE metrics, wire Grafana dashboard scrape target (plan.md I3, missing, NFR-004)
- [ ] T191 [P] MEDIUM Drop or implement `Authlib` OAuth2/OIDC integration listed in plan.md Technical Context but unused by tasks (plan.md I2, unrequested, NFR-001)
- [ ] T192 [P] LOW Add commit-msg validator enforcing `TaskID: T###` pattern in `.github/workflows/commit-msg.yml` (F20, missing, Constitution §Development Workflow)

---

## Phase 11: Convergence (Post-MVP Code-State Findings)

**Purpose**: Backlog of remaining work identified by `/speckit.converge` after the MVP slice (T001–T051) was implemented. The MVP delivered the US1 backend (job CRUD + skill/parts matching + tenant isolation in the in-memory store + 23 tests). The in-memory store satisfies the in-process contract for tests, but does NOT satisfy the constitution's "MUST be enforced at the data layer (row-level security)" requirement. Items below are ordered CRITICAL → HIGH → MEDIUM → LOW. Per-FR implementation tasks already enumerated in Phases 3–9 are referenced rather than duplicated.

- [X] T193 [P] CRITICAL Add Postgres SQLAlchemy adapter implementing the `JobRepository` / `TechnicianRepository` / `CustomerRepository` ports at `backend/src/dispatchiq/infrastructure/persistence/sqlalchemy/` so production can run against real Postgres (F1, missing, Constitution II)
- [X] T194 [P] CRITICAL Wire `AuditLog` auto-emit into `Job.transition_to` and `Job.cancel` so every state change is captured (F2, missing, FR-009)
- [X] T195 [P] CRITICAL Wire PII access logging into Customer/Technician/User repository reads (F3, missing, NFR-003)
- [X] T196 [P] HIGH Replace `TenantContext` header dependency with JWT RS256 decode + `require_role("Manager")` factory (NFR-001); preserve header-mode behind `ENV=test` (F5, missing, NFR-001)
- [X] T197 [P] HIGH Replace `Technician.has_capacity_for` 1.0-hour constant with `Job.estimated_duration_minutes`-driven computation; add overtime-threshold check (F6, missing, FR-006)
- [X] T198 [P] HIGH Implement `Route`, `Assignment`, `ServiceTerritory` domain entities and their SQLAlchemy repos; OR-Tools CP-SAT adapter; `/v1/routes/optimize` and `/v1/routes/{id}/revert` endpoints; monthly optimality-gap metric job (F7, missing, FR-002, SC-007)
- [X] T199 [P] HIGH Implement `ReplanEvent` entity, `TriggerReplan` use case, Celery `replan_worker` subscribing to `job.cancelled` / `job.urgent` / `technician.delayed` events, and 120s revert-window confirmation task (F8, missing, FR-003)
- [X] T200 [P] HIGH Implement `CalculateETA` use case, Twilio SMS + SendGrid Email adapters, `eta_worker` and `notification_worker`, consent enforcement (F9, missing, FR-004, FR-005)
- [X] T201 [P] HIGH Implement GDPR access/rectification/erasure/portability endpoints + 30-day grace erasure worker (F10, missing, FR-011)
- [X] T202 [P] HIGH Implement CSV batch import CLI tool with idempotent re-runs (F11, missing, IR-001)
- [X] T203 [P] HIGH Implement managed `Skill` taxonomy entity, repository, and `required_skills` validation on Job create/update (F12, missing, FR-010)
- [X] T204 [P] MEDIUM Add observability: structlog JSON logging with correlation/tenant/user IDs, PII redaction middleware, OTel TracerProvider, daily-rotated log files (F17, missing, Constitution IV, NFR-003)
- [X] T205 [P] MEDIUM Implement `DispatchOverride` entity, `ApplyOverride` use case, capacity/overtime check services, and `/v1/dispatch/overrides` with Manager+ role gate (F18, missing, FR-006, FR-008)
- [X] T206 [P] MEDIUM Build React (Vite) frontend: dispatcher console (job list/create/match) and technician mobile view (assigned jobs, mark complete) (F19, missing, FR-007)
- [X] T207 [P] MEDIUM Author Kubernetes manifests (backend, workers, frontend, ingress, secrets) and Prometheus `/metrics` endpoint (F14, missing, NFR-004)
- [X] T208 [P] MEDIUM Add `MapboxClient` httpx adapter with tenacity retry, Redis-backed cache (TTL 5 min Matrix / 60 s Directions / 30 d Geocoding), and last-cached fallback when API errors (F22, partial, IR-002)
- [X] T209 [P] MEDIUM Run `pytest --cov=src --cov-fail-under=80` and capture coverage report; address any module below 80% (F13, missing, Constitution III)
- [X] T210 [P] LOW Drop unused `Authlib` from `plan.md` Technical Context OR implement an OAuth2 client integration alongside JWT (F23, partial, NFR-001)
