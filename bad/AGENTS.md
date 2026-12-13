# Backend Project Rules (`bad`)

## Mandatory Engineering & Architecture Rules

1. **Always write an Alembic migration on every schema change.**
   - Whenever any SQLAlchemy model is added or modified, create a corresponding Alembic migration in `alembic/versions/`, import all model modules in `alembic/env.py`, and verify `alembic upgrade head` (and `downgrade` where applicable).
2. **Modular Monolith Boundaries:**
   - Keep the 14 domains (`auth`, `customers`, `algorithms`, `research`, `execution`, `market_data`, `risk`, `brokers`, `subscriptions`, `payments`, `analytics`, `notifications`, `admin`, `compliance`) logically independent.
   - Separate API routes (`router.py`), business logic (`service.py`), database access (`repository.py`), ORM models (`models.py`), and Pydantic schemas (`schemas.py`).
3. **Proprietary IP & Security:**
   - This is a **company-owned** algorithmic trading platform (not a third-party marketplace).
   - Never expose proprietary algorithm source code, parameters, or internal execution logic through customer-facing APIs.
   - Never expose raw SQLAlchemy ORM models directly in API responses; always use Pydantic schemas.
   - Never commit secrets to source control or log sensitive data (passwords, tokens, broker credentials, PII).
4. **Execution & Compliance:**
   - Never enable live trading without explicit customer authorization, broker permissions, centralized risk checks, and applicable regulatory/compliance checks.
   - Maintain UTC timestamps (`DateTime(timezone=True)`) and traceable audit logs for financial, security, and execution events.
5. **DhanHQ Isolation:**
   - Keep `dhanhq` isolated inside `app/domains/market_data/` and `app/domains/brokers/` adapters—never import `dhanhq` directly in strategy, risk, or execution logic.
6. **Before Major Implementations:**
   - Explain purpose, architecture, database changes, API design, security implications, and testing requirements before implementing major features.
   - Verify dependencies and their licenses before adding them.
   - Add Pytest tests and run `pytest` + `ruff check` after changes.
