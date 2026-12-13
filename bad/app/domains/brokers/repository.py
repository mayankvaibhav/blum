from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.brokers.models import BrokerAccount, BrokerCredential


class BrokerRepository:
    """Data-access layer for customer broker accounts and encrypted credentials."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_account_by_id(self, account_id: UUID) -> BrokerAccount | None:
        stmt = select(BrokerAccount).where(BrokerAccount.id == account_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_account_by_user_broker_client(
        self, *, user_id: UUID, broker_name: str, client_id: str
    ) -> BrokerAccount | None:
        stmt = select(BrokerAccount).where(
            BrokerAccount.user_id == user_id,
            BrokerAccount.broker_name == broker_name,
            BrokerAccount.client_id == client_id,
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_accounts_for_user(self, user_id: UUID) -> list[BrokerAccount]:
        stmt = (
            select(BrokerAccount)
            .where(BrokerAccount.user_id == user_id)
            .order_by(BrokerAccount.created_at.desc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def create_account_with_credential(
        self, account: BrokerAccount, encrypted_token: str
    ) -> BrokerAccount:
        self.db.add(account)
        await self.db.flush()
        cred = BrokerCredential(
            broker_account_id=account.id,
            encrypted_access_token=encrypted_token,
        )
        self.db.add(cred)
        await self.db.flush()
        return account

    async def delete_account(self, account: BrokerAccount) -> None:
        await self.db.delete(account)
        await self.db.flush()
