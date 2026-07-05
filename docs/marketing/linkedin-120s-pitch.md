# DispatchIQ — 120-second LinkedIn pitch

## Version A — the operator (recommended for technical audience)

> Every morning, the dispatcher at an HVAC or plumbing company opens a spreadsheet, looks at 50 technicians, 200 open jobs, and a parts inventory list — and manually decides who goes where. It takes 30 minutes per technician. By the time they're done, the first job is already late. And the second they hit "save," the day is already out of date: a cancellation, an urgent call, a technician calling in sick — any of it means they start over.
>
> DispatchIQ replaces that entire workflow with an AI engine. Open jobs go in one end; an optimized schedule — within 5% of the theoretical best — comes out the other, in seconds. Every job matched to a qualified technician with the right parts in their van. Every route optimized for the shortest drive time. Customers get accurate ETAs and proactive SMS updates. And when the day changes — and it always does — the system re-plans the whole thing in under two minutes, with a 2-minute window for the dispatcher to roll back if they disagree.
>
> The result: dispatchers get their day back, technicians get 15% more jobs done, customers stop calling to ask "where's my tech?" — and the fleet saves money on fuel, overtime, and missed appointments. All running on PostgreSQL with row-level security for multi-tenancy, Google OR-Tools for the math, and a clean architecture that lets us swap any component without rewriting the rest.
>
> DispatchIQ — give your dispatchers their day back. Link in the comments.

*Approx 110 seconds spoken at 165 wpm.*

---

## Version B — the executive (for buyers and decision makers)

> Field service is a 50-billion-dollar industry running on spreadsheets and gut instinct. DispatchIQ is the AI co-pilot that turns it into a software problem.
>
> We help HVAC, plumbing, and electrical fleets go from a 30-minute morning planning session to a 5-minute one — while doing it better. Our solver picks the right technician for the right job based on skills, parts, and proximity. Then it routes the day in the optimal order. When something changes — and it always does — the schedule re-plans itself in under two minutes.
>
> For a 50-technician fleet, that's 7 extra jobs a day. Two hours of dispatcher time back. And a measurable lift in customer satisfaction. Built on a multi-tenant SaaS architecture with GDPR, RBAC, and 99.9% uptime baked in from day one.
>
> We're not just digitizing the clipboard. We're replacing the dispatcher with a system that never gets tired, never makes a bad match, and never gets stuck in traffic without telling someone. DispatchIQ. Built for the trades. Powered by AI.

*Approx 95 seconds.*

---

## Version C — the developer (for hiring + engineering brand)

> The most interesting code we wrote at DispatchIQ isn't the AI. It's the boundary between the AI and the rest of the system.
>
> We follow Clean Architecture religiously. The domain layer has zero framework imports — no FastAPI, no SQLAlchemy, no Redis. Just pure Python dataclasses and the eight-state job lifecycle. Every adapter implements a port. The whole optimizer is a single interface you could swap in a day.
>
> The interesting part is the migration from prototype to production. Our MVP runs against an in-memory store. The same use cases now run against PostgreSQL with row-level security policies that enforce tenant isolation at the data layer — not in application code, where bugs would leak data. The OR-Tools CP-SAT solver is wrapped in a port that returns both the route and a measured optimality gap, so we publish a monthly metric to operations proving every route is within 5% of theoretical.
>
> If you care about the seam between policy and mechanism, between prototype and production, and between a correct algorithm and a verified production system — we're hiring. Link in the comments.

*Approx 115 seconds.*

---

## Suggested LinkedIn post structure

```
[Hook emoji + first line — Version A above]

[Body — Version A]

[CTA — link to website / blog post / demo]

#AI #FieldService #Logistics #Dispatch #Optimization #HVAC #Plumbing #SaaS #Startup
```

### Posting tips
- **Best times to post**: Tuesday–Thursday, 8–10 AM in your audience's timezone
- **First comment**: drop a link to the README or a 30-second demo video
- **Carousel option**: split Version A into 6 LinkedIn carousel slides (hook, problem, solution, capabilities, results, CTA)
- **Tag** relevant people (early customers, advisors, partners) in the first comment, not the post body
- **Pin** the post to your profile for the first 2 weeks after launch
