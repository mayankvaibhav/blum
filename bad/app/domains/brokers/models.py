from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin, UUIDMixin


class BrokerAccount(Base, UUIDMixin, TimestampMixin):
    """Customer's connected broker account metadata and authorization state."""

    __tablename__ = "broker_accounts"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "broker_name",
            "client_id",
            name="uq_broker_accounts_user_broker_client",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    broker_name: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    client_id: Mapped[str] = mapped_column(String(64), nullable=False)
    connection_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="connected"
    )
    is_live_authorized: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    consent_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    regulatory_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    credential: Mapped["BrokerCredential | None"] = relationship(
        back_populates="broker_account",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class BrokerCredential(Base, UUIDMixin, TimestampMixin):
    """Encrypted broker API credentials (never exposed in API responses or logs)."""

    __tablename__ = "broker_credentials"

    broker_account_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("broker_accounts.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    encrypted_access_token: Mapped[str] = mapped_column(Text, nullable=False)

    broker_account: Mapped[BrokerAccount] = relationship(back_populates="credential")
