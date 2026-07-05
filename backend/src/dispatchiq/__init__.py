"""DispatchIQ backend package.

Bounded contexts (Constitution II):
- job_management: Job, Customer, lifecycle
- scheduling_routing: Technician, Route, Assignment, optimization
- dispatch: Override, Replan, audit

Dependency rules (Constitution II):
- Domain: zero framework deps
- Application: depends only on Domain
- Infrastructure & Presentation: implement ports defined in Application
"""
__version__ = "0.1.0"
