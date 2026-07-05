# DispatchIQ — Architecture diagrams for client deck

The diagrams below are Mermaid sources. Render at [mermaid.live](https://mermaid.live) or via the Mermaid CLI and export as SVG/PNG for the PowerPoint deck.

---

## 1. Layered architecture (slide 8)

```mermaid
flowchart TB
    subgraph PRES["Presentation Layer"]
        UI[React Frontend<br/>Dispatcher + Technician]
        API[FastAPI<br/>REST + WebSocket]
    end

    subgraph APP["Application Layer — use cases and ports"]
        UC1[MatchJobsToTechnicians]
        UC2[OptimizeRoute]
        UC3[TriggerReplan]
        UC4[CalculateETA]
        UC5[ApplyOverride]
        UC6[GDPR]
    end

    subgraph INFRA["Infrastructure Layer — adapters"]
        DB[(PostgreSQL<br/>+ RLS policies)]
        RD[(Redis<br/>cache + broker)]
        MQ[RabbitMQ<br/>event bus]
        MB[Mapbox<br/>Directions · Matrix · Geocoding]
        ORT[OR-Tools<br/>CP-SAT VRP solver]
        SMS[Twilio<br/>SMS]
        EM[SendGrid<br/>Email]
        OTel[OpenTelemetry<br/>+ structlog]
    end

    subgraph DOM["Domain Layer — zero framework deps"]
        J[Job · 8-state lifecycle]
        C[Customer]
        T[Technician]
        R[Route · Assignment]
        O[Override · ReplanEvent]
    end

    UI --> API
    API --> UC1
    API --> UC2
    API --> UC3
    API --> UC4
    API --> UC5
    API --> UC6
    UC1 --> J
    UC2 --> ORT
    UC2 --> R
    UC3 --> R
    UC3 --> MQ
    UC4 --> T
    UC4 --> J
    UC5 --> O
    UC6 --> C
    UC1 --> DB
    UC2 --> DB
    UC3 --> DB
    UC4 --> DB
    UC5 --> DB
    UC1 --> RD
    UC2 --> MB
    UC2 --> ORT
    UC3 --> MQ
    UC4 --> MB
    UC4 --> SMS
    UC4 --> EM
    API --> OTel
    INFRA -.uses.-> DOM
    APP -.uses.-> DOM
```

**Color hint** (for Mermaid Live theme):
- Presentation: `#06B6D4` (cyan)
- Application: `#1E1B4B` (indigo)
- Infrastructure: `#F59E0B` (amber)
- Domain: `#10B981` (emerald)

---

## 2. Re-plan flow (slide 6)

```mermaid
sequenceDiagram
    autonumber
    actor Tech as Technician
    actor Disp as Dispatcher
    actor Cust as Customer
    participant API as FastAPI
    participant MQ as RabbitMQ
    participant ORT as OR-Tools
    participant SMS as Twilio

    Tech->>API: POST /v1/technicians/{id}/location
    API->>MQ: publish technician.location
    MQ->>API: consume → recalc ETA
    API->>API: detect ETA delta > 15min
    API->>MQ: publish notification.requested
    MQ->>SMS: consume → send SMS
    SMS-->>Cust: "Running 15 min late"

    Note over API,ORT: Concurrent re-plan
    API->>MQ: publish job.cancelled
    MQ->>ORT: consume → solve
    ORT-->>API: new route, gap=3.2%
    API->>API: status = pending_revert (120s)
    API-->>Disp: toast: "Route re-planned — Revert in 1:58"
    alt Dispatcher clicks Revert
        Disp->>API: POST /v1/routes/{id}/revert
        API->>API: status = draft
    else Window expires
        API->>API: status = committed (auto)
    end
```

---

## 3. Multi-tenancy enforcement (slide 9)

```mermaid
flowchart LR
    REQ[HTTP request<br/>+ JWT] --> MW[Tenant context<br/>middleware]
    MW --> SET[SET app.tenant_id = 'jwt.tid']
    SET --> CONN[Postgres connection]

    subgraph DB["PostgreSQL"]
        RLS[Row-Level Security<br/>policy on every table]
        T1[jobs table<br/>tenant_id column]
    end

    CONN --> RLS
    RLS -->|filter rows where<br/>tenant_id = app.tenant_id| T1
    RLS -->|reject otherwise| BLOCK[(0 rows returned)]

    style BLOCK fill:#FEE2E2,stroke:#DC2626
    style RLS fill:#D1FAE5,stroke:#10B981
```

---

## 4. State machine — Job lifecycle (appendix)

```mermaid
stateDiagram-v2
    [*] --> Open
    Open --> Assigned: assign_to(tech)
    Open --> Cancelled
    Assigned --> EnRoute
    Assigned --> OnHold
    Assigned --> Cancelled
    EnRoute --> OnSite
    EnRoute --> OnHold
    EnRoute --> Cancelled
    OnSite --> InProgress
    OnSite --> OnHold
    OnSite --> Cancelled
    InProgress --> Completed
    InProgress --> OnHold
    InProgress --> Cancelled
    OnHold --> Assigned
    OnHold --> Open
    OnHold --> Cancelled
    Completed --> [*]
    Cancelled --> [*]
```

---

## 5. Deployment topology (appendix)

```mermaid
flowchart TB
    subgraph K8S["Kubernetes cluster — production"]
        LB[Ingress / NGINX]

        subgraph API_TIER["API tier — 3+ replicas"]
            A1[FastAPI pod 1]
            A2[FastAPI pod 2]
            A3[FastAPI pod 3]
        end

        subgraph WORKER_TIER["Worker tier — Celery"]
            W1[replan_worker]
            W2[eta_worker]
            W3[notification_worker]
            W4[gdpr_erasure_worker]
        end

        subgraph DATA_TIER["Data tier — HA"]
            PG[(PostgreSQL<br/>primary)]
            PGR[(PostgreSQL<br/>replica)]
            R[(Redis<br/>cluster)]
            MQ[RabbitMQ<br/>cluster]
        end

        LB --> A1
        LB --> A2
        LB --> A3
        A1 --> W1
        A2 --> W2
        A3 --> W3
        W1 --> PG
        W1 --> R
        W2 --> PG
        W3 --> PG
        W3 --> R
        A1 --> PG
        A1 --> R
        A1 --> MQ
        PG --- PGR
    end

    EXT[Mapbox] -.HTTPS.-> A1
    EXT[Twilio] -.HTTPS.-> W3
    EXT[SendGrid] -.HTTPS.-> W3
```

---

## How to use these in the deck

1. Open each diagram at [mermaid.live](https://mermaid.live)
2. Paste the Mermaid code into the editor
3. Apply the color hints via the Theme menu
4. Export as **SVG** (best for PowerPoint — vector, scales without blur) or **PNG @ 2x** (fallback)
5. Drop into the slide; align to a 1/3 or 2/3 column
