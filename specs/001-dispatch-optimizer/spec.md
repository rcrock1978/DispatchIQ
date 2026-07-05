# Feature Specification: DispatchIQ — AI Dispatch & Route Optimizer

**Feature Branch**: `001-dispatch-optimizer`

**Created**: 2026-07-01

**Status**: Draft

**Input**: User description: "AI dispatch and route optimizer for HVAC, plumbing, and electrical fleets."

**Out of Scope**: Invoicing, billing, payment processing, parts inventory management, customer self-service portal, HR/employee management, and CRM *data management* (accounts, contacts, sales pipeline, opportunities) are explicitly out of scope. DispatchIQ does not own customer or employee records. *In scope*: receiving job events from external CRM systems via webhook (IR-004); reading parts availability and technician data from external systems. The system does not create, update, or delete CRM records.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Job Dispatch with Skill/Parts Matching (Priority: P1)

As a service dispatcher, I want the system to match open jobs to available technicians based on skills, parts availability, and location so that I spend less time manually triaging assignments.

**Why this priority**: This is the core value proposition — replacing manual dispatch decisions with an optimized, automated matching engine that respects real-world constraints.

**Independent Test**: Can be tested by creating a set of open jobs and available technicians with defined skills and parts, then verifying the system produces a matching that satisfies all constraints.

**Acceptance Scenarios**:

1. **Given** a set of open jobs each requiring specific skills and parts, **When** the dispatch engine runs, **Then** each job is assigned to a technician who has the required skills and access to the required parts.
2. **Given** a job requiring a skill no available technician possesses, **When** dispatch matching runs, **Then** the job is flagged as unassignable with the specific gap documented.
3. **Given** multiple technicians qualified for the same job, **When** dispatch matching runs, **Then** the job is assigned to the nearest qualified technician.

---

### User Story 2 - Route Optimization (Priority: P1)

As a service dispatcher, I want optimized routes for each technician's assigned jobs so that drive time and fuel costs are minimized.

**Why this priority**: Route optimization directly reduces operational costs and increases jobs-per-tech-per-day — a measurable ROI for every customer.

**Independent Test**: Can be tested by providing a set of jobs assigned to one technician and verifying the suggested route order is the shortest feasible path.

**Acceptance Scenarios**:

1. **Given** a technician with multiple assigned jobs at different locations, **When** the route optimizer runs, **Then** the suggested route order minimizes total travel distance compared to a naive ordering.
2. **Given** a technician with a hard time window (e.g., must arrive by 10 AM), **When** the route optimizer runs, **Then** the route respects the time constraint.
3. **Given** real-time traffic data, **When** route optimization runs, **Then** travel time estimates account for current conditions.

---

### User Story 3 - Live Re-planning on Disruptions (Priority: P2)

As a service dispatcher, I want the system to re-plan routes and assignments automatically when disruptions occur (cancellations, new urgent jobs, traffic, technician delays) so that the schedule stays optimal in real time.

**Why this priority**: Live re-planning is the key differentiator from static morning-route tools, but requires the matching and routing engines to be in place first.

**Independent Test**: Can be tested by triggering a cancellation or new urgent job while a schedule is active and verifying the system re-optimizes within a defined window.

**Acceptance Scenarios**:

1. **Given** an active schedule with jobs in progress, **When** a job is cancelled, **Then** the remaining route is re-optimized within 2 minutes.
2. **Given** an active schedule, **When** a high-priority emergency job arrives, **Then** the system proposes re-assignments to accommodate it.
3. **Given** an active schedule, **When** a technician reports a significant delay, **Then** downstream job ETAs are recalculated and affected customers are flagged for notification.

---

### User Story 4 - ETA Prediction & Customer Notifications (Priority: P2)

As a customer, I want accurate ETA updates and proactive notifications so that I know when to expect the technician without calling the dispatch office.

**Why this priority**: Customer notifications reduce inbound calls and improve satisfaction, but depend on routing and tracking capabilities.

**Independent Test**: Can be tested by simulating a technician route and verifying that predicted ETAs are published and notifications are triggered at appropriate thresholds.

**Acceptance Scenarios**:

1. **Given** a technician en route to a job, **When** their position updates, **Then** the ETA for the next stop is recalculated and available to query.
2. **Given** an ETA change exceeding a configurable threshold, **When** it is detected, **Then** a customer notification is triggered automatically.
3. **Given** a customer requests their ETA, **When** the system responds, **Then** the ETA is within 5 minutes of the actual arrival time in at least 90% of cases.

---

### User Story 5 - Capacity & Overtime Guardrails (Priority: P3)

As a fleet manager, I want the dispatch system to respect technician capacity limits and overtime rules so that my workforce is not overburdened and compliance is maintained.

**Why this priority**: Prevents burnout and compliance violations, but is a refinement layer on top of matching and routing.

**Independent Test**: Can be tested by loading a technician to their capacity limit and verifying no additional jobs are assigned without manual override.

**Acceptance Scenarios**:

1. **Given** a technician who has reached their daily capacity, **When** dispatch matching runs, **Then** no new jobs are assigned to that technician.
2. **Given** a technician approaching overtime thresholds, **When** dispatch matching runs, **Then** a warning is surfaced before the assignment is confirmed.
3. **Given** an authorized manager override, **When** a job is assigned past capacity, **Then** the override is logged for audit.

---

### User Story 6 - Tech Mobile Experience (Priority: P3)

As a field technician, I want to see my assigned jobs, optimized route, and job details on my mobile device so that I can work efficiently without returning to the office.

**Why this priority**: The mobile experience is critical for field adoption but can start as a responsive web application and be enhanced later.

**Independent Test**: Can be tested by logging in as a technician on a mobile browser and verifying the day's schedule, route, and job details are accessible.

**Acceptance Scenarios**:

1. **Given** a technician logs into the mobile interface, **When** they view their schedule, **Then** they see all assigned jobs for the day in route order.
2. **Given** a technician views a job detail, **When** they access the screen, **Then** they see the customer address, contact info, required skills, and job notes.
3. **Given** a technician completes a job, **When** they mark it complete, **Then** the dispatch system is updated and the next stop's ETA is recalculated.

---

### Edge Cases

- "Reasonable distance" for an urgent job without qualified local technicians is defined as 50 km from job site; beyond that, the job is escalated to the TenantAdmin queue and flagged "out_of_area."
- A technician calling in sick mid-shift triggers immediate re-plan (FR-003); all assigned jobs revert to `Open` and a notification is sent to the affected dispatcher.
- A "significant delay" reported by a technician is any ETA change > 15 minutes; the threshold is configurable per tenant.
- A partial cancellation (one job of a multi-job route) is handled by re-running optimization for the remaining assignments, not by abandoning the route.
- Overlapping time windows: when a single technician cannot satisfy two assigned jobs' hard windows, the lower-priority job is automatically unassigned with a documented reason and surfaced in the dispatcher UI.

## Clarifications

### Session 2026-07-01

- Q: What compliance and data privacy requirements apply, and what customer data should the system store? → A: The system stores full PII (name, phone, email, address, service history) and must comply with GDPR data subject rights (access, rectification, erasure, portability). Multi-tenancy row-level security must extend to PII access controls.
- Q: What's explicitly out of scope for this feature? → A: Invoicing, billing, payment processing, and parts inventory management are out of scope. DispatchIQ reads parts availability from external systems but does not manage stock, purchasing, or inventory levels.
- Q: What scale should the system support at launch? → A: Large fleet tier — up to 1000 technicians, ~10,000 jobs/day, 100 concurrent dispatchers. Architecture must support connection pooling, Redis caching, and horizontal scaling for the optimization engine.
- Q: How should fleets onboard and which map/traffic API? → A: API-first onboarding with a one-time CSV batch import for initial migration. Mapbox for routing and traffic data (strong rural coverage, usage-based pricing suitable for large fleet scale).
- Q: What should the job lifecycle look like? → A: Full 7-state lifecycle: Open → Assigned → En Route → On Site → In Progress → Completed, with Cancelled and On Hold as terminal/suspended states.
- Q: What availability and recovery targets should apply? → A: 24/7 availability with 99.9% monthly uptime target. Requires HA database setup, multi-replica API tier, and rolling deployment strategy.
- Q: Which customer notification channels are in scope for MVP? → A: SMS and Email only; in-app notifications are deferred to post-launch.
- Q: What authorization model governs overrides and administrative actions? → A: Role-based access control with three roles — Dispatcher, Manager, TenantAdmin. Override actions (capacity, overtime, automated assignment, route) require Manager or TenantAdmin. TenantAdmin manages users and tenant configuration.
- Q: How should automated re-plans execute and what authority controls them? → A: Automatic re-plan executes immediately on qualifying disruptions; the affected dispatcher is notified in real time and may revert the re-plan within a 2-minute window. After the window expires, the re-plan is committed and enters the standard audit log.
- Q: What happens when the Mapbox routing/traffic API is unavailable or rate-limited? → A: The system degrades gracefully by serving the last-cached route and ETA values for affected jobs, and surfaces a visible "stale map data" banner in the dispatcher UI. Optimization continues using cached data; freshness timestamps are recorded in the audit log.
- Q: What quantitative threshold defines an "optimized" route? → A: Each generated route MUST be within 5% of the theoretical optimum (shortest-feasible total travel distance given all hard constraints). The system MUST also publish a monthly operational metric reporting the average optimality gap across all generated routes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST match open jobs to available technicians based on required skills, parts availability, location proximity, and technician capacity.
- **FR-002**: System MUST generate optimized routes for each technician that minimize total travel time while respecting time windows and job priorities. Each route MUST be within 5% of the theoretical optimum (shortest-feasible path given hard constraints); a monthly optimality-gap metric MUST be published for operations review.
- **FR-003**: System MUST re-optimize schedules automatically when jobs are added, cancelled, or delayed. Re-plans execute immediately; the assigned dispatcher is notified in real time and may revert the re-plan within a 2-minute window before it becomes committed.
- **FR-004**: System MUST calculate and serve accurate ETAs for each job based on current location, route, and traffic conditions.
- **FR-005**: System MUST send customer notifications when ETAs change beyond a configurable threshold. MVP supports SMS and Email channels only; in-app notifications are out of scope for the initial release.
- **FR-006**: System MUST enforce technician capacity limits and overtime guardrails with manager override capability.
- **FR-007**: System MUST provide a mobile-responsive interface for technicians to view their schedule, route, and job details.
- **FR-008**: System MUST allow authorized users (Manager or TenantAdmin) to view and manually override any automated assignment or route. Dispatchers may view and propose reassignments but cannot apply overrides that bypass capacity or overtime guardrails.
- **FR-009**: System MUST log all dispatch decisions, overrides, and re-plans for audit and analysis.
- **FR-010**: System MUST support multiple service fleets (HVAC, plumbing, electrical) within a single tenant with a managed, per-tenant skill taxonomy. Each tenant can define custom skills per trade; the taxonomy is administered by TenantAdmin via the API and validated at job-create and technician-update time.
- **FR-011**: System MUST support all GDPR data subject rights — access, rectification, erasure, and data portability — for customer PII.
- **FR-012**: System MUST encrypt all customer PII at rest and in transit, with access controls scoped to tenant boundaries.

### Integration Requirements

- **IR-001**: All data enters the system via REST API. A one-time CSV batch import tool must be provided for initial tenant onboarding.
- **IR-002**: Mapbox API (Directions, Matrix, Geocoding) is the routing and traffic data provider. The integration must handle API rate limits and temporary unavailability gracefully. When the API is unavailable, the system MUST serve the last-cached route and ETA, display a "stale map data" banner in the dispatcher UI, and record freshness timestamps in the audit log.
- **IR-003**: Parts availability is read from an external inventory system via API — DispatchIQ does not create, update, or delete parts records.
- **IR-004**: Job requests may arrive via API (integration with existing CRM/dispatch systems) or be created manually by dispatchers through the UI.

### Non-Functional Requirements

- **NFR-001 (Security)**: All API endpoints handling PII must enforce authentication and tenant-scoped authorization. Secrets must never appear in code, logs, or images. Role-based access control MUST define at minimum three roles — Dispatcher, Manager, TenantAdmin — with override actions restricted to Manager and TenantAdmin.
- **NFR-002 (Compliance)**: Data retention policies must support configurable deletion schedules per GDPR requirements. Audit logs of all PII access must be retained for a minimum of 12 months.
- **NFR-003 (Observability)**: Structured JSON logs must include correlation/trace IDs, tenant ID, and user ID without including PII payloads. PII access must be separately auditable.
- **NFR-004 (Availability)**: System must achieve 99.9% monthly uptime. Architecture must include HA database, multi-replica API deployment, and rolling deployment capability.
- **NFR-005 (Recovery)**: RTO of 30 minutes and RPO of 5 minutes. Automated failover must not require manual intervention for database tier.

### Key Entities

- **Technician**: A field worker with associated skills, location, capacity limits, and work schedule.
- **Job**: A service request with required skills, parts, location, time window, priority level, and lifecycle state (Open, Assigned, En Route, On Site, In Progress, Completed, Cancelled, On Hold).
- **Route**: An ordered sequence of jobs assigned to a single technician for a shift.
- **Assignment**: The link between a job and a technician, including timing and status.
- **Service Territory**: A geographic area defining dispatch boundaries and coverage zones.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Dispatchers can go from logging in to an optimized daily schedule in under 5 minutes, compared to an estimated 30+ minutes for manual dispatch.
- **SC-002**: Average jobs-per-tech-per-day increases by at least 15% compared to manual dispatch baselines.
- **SC-003**: On-time arrival rate for scheduled jobs exceeds 85% during the pilot period.
- **SC-004**: Fleet managers can review and approve daily schedules in under 10 minutes.
- **SC-005**: Customers receive ETA notifications that are within 5 minutes of actual arrival in at least 90% of cases.
- **SC-006**: A single dispatcher can manage schedules for up to 50 technicians simultaneously without degradation in decision quality, with total system capacity of up to 1000 technicians per tenant.
- **SC-007**: Every generated route is within 5% of the theoretical optimum (shortest-feasible total travel distance given hard constraints), verified by the routing test suite against published benchmark instances.

## Assumptions

- Target customers have existing digital records of job requests, technician skills, and parts inventory (or are willing to create them).
- Technicians carry mobile devices with internet connectivity for the duration of their shift.
- Map and traffic data services are available and reliable in the target operating areas.
- Customers are willing to receive automated ETA notifications via their preferred channel (SMS, email, or in-app).
- The system starts with one or a few fleets (HVAC, plumbing, electrical) and expands to additional service verticals as the product matures.
