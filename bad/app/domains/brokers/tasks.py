"""Celery tasks for DhanHQ broker token auto-refresh."""

import asyncio
from datetime import UTC, datetime

import httpx
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.domains.brokers.encryption import decrypt_secret, encrypt_secret
from app.domains.brokers.models import BrokerAccount


async def _renew_all_dhan_tokens() -> dict[str, int]:
    settings = get_settings()
    base_url = settings.DHAN_API_BASE_URL.rstrip("/")
    renewed = 0
    failed = 0

    async with AsyncSessionLocal() as db:
        accounts = (
            await db.execute(
                select(BrokerAccount)
                .options(selectinload(BrokerAccount.credential))
                .where(
                    BrokerAccount.broker_name == "dhan",
                    BrokerAccount.connection_status == "verified",
                )
            )
        ).scalars().all()

        async with httpx.AsyncClient(timeout=15.0) as client:
            for acct in accounts:
                if not acct.credential:
                    continue
                try:
                    token = decrypt_secret(acct.credential.encrypted_access_token)
                    res = await client.get(
                        f"{base_url}/RenewToken",
                        headers={"access-token": token, "dhanClientId": acct.client_id},
                    )
                    if res.status_code == 200:
                        data = res.json()
                        new_tok = data.get("accessToken") or data.get("access_token")
                        if new_tok:
                            acct.credential.encrypted_access_token = encrypt_secret(new_tok)
                            acct.last_verified_at = datetime.now(UTC)
                            renewed += 1
                            continue
                    failed += 1
                except (httpx.HTTPError, ValueError):
                    failed += 1

        await db.commit()

    return {"renewed": renewed, "failed": failed}


@celery_app.task(name="brokers.renew_dhan_tokens")
def renew_dhan_tokens() -> dict[str, int]:
    """Periodically renew active DhanHQ access tokens before 24h expiry."""
    return asyncio.run(_renew_all_dhan_tokens())
