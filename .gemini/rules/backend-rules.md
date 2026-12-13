---
description: Permanent implementation rules for the Blum Proprietary Indian Algorithmic Trading Platform backend
---

# Project Implementation Rules

- **Alembic Migrations:** Always write an Alembic migration for every SQLAlchemy schema/model change and verify `alembic upgrade head`. Ensure all domain `models.py` modules are imported in `alembic/env.py`.
- **Architecture:** Maintain a modular monolith under `bad/app/domains/` with strict separation between `router.py`, `service.py`, `repository.py`, `models.py`, and `schemas.py`.
- **Business Direction:** Proprietary company-owned algorithms only (no third-party marketplace). Never expose proprietary strategy code/parameters or raw ORM models to customer APIs.
- **DhanHQ Isolation:** Wrap `dhanhq` inside `market_data` and `brokers` adapters only.
- **Security & Compliance:** Hash passwords with Argon2id, keep secrets out of VCS and logs, enforce backend RBAC, and record UTC audit logs for security/account/execution events. Never enable live trading without explicit authorization and risk checks.
- **Pre-Implementation & Verification:** Before major features, explain purpose, architecture, DB changes, API design, security implications, and testing requirements. Always run `pytest` and `ruff check` after edits.
