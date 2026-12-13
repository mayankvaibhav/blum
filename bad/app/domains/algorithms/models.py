from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin, UUIDMixin


class Algorithm(Base, UUIDMixin, TimestampMixin):
    """Company-owned proprietary trading algorithm master record."""

    __tablename__ = "algorithms"

    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    instrument_category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    exchange: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    trading_style: Mapped[str] = mapped_column(String(64), nullable=False)
    risk_classification: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    capital_requirement: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    supported_timeframe: Mapped[str] = mapped_column(String(32), nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    created_by: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    versions: Mapped[list["AlgorithmVersion"]] = relationship(
        back_populates="algorithm",
        cascade="all, delete-orphan",
        order_by="AlgorithmVersion.created_at.desc()",
    )


class AlgorithmVersion(Base, UUIDMixin, TimestampMixin):
    """Immutable versioned specification and lifecycle state of a proprietary algorithm."""

    __tablename__ = "algorithm_versions"
    __table_args__ = (
        UniqueConstraint("algorithm_id", "version", name="uq_algorithm_versions_algo_ver"),
    )

    algorithm_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("algorithms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    entry_conditions: Mapped[str] = mapped_column(Text, nullable=False)
    exit_conditions: Mapped[str] = mapped_column(Text, nullable=False)
    stop_loss_rules: Mapped[str] = mapped_column(Text, nullable=False)
    target_rules: Mapped[str] = mapped_column(Text, nullable=False)
    position_sizing_rules: Mapped[str] = mapped_column(Text, nullable=False)

    development_status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    testing_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    approval_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    production_status: Mapped[str] = mapped_column(String(32), nullable=False, default="inactive")
    lifecycle_stage: Mapped[str] = mapped_column(
        String(40), nullable=False, default="development", index=True
    )

    strategy_module_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    is_locked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_by: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_by: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    algorithm: Mapped[Algorithm] = relationship(back_populates="versions")
    configuration: Mapped["AlgorithmConfiguration | None"] = relationship(
        back_populates="algorithm_version",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    lifecycle_events: Mapped[list["AlgorithmLifecycleEvent"]] = relationship(
        back_populates="algorithm_version",
        cascade="all, delete-orphan",
        order_by="AlgorithmLifecycleEvent.created_at.asc()",
    )


class AlgorithmConfiguration(Base, UUIDMixin, TimestampMixin):
    """Proprietary parameter set bound to an AlgorithmVersion (never exposed to customers)."""

    __tablename__ = "algorithm_configurations"

    algorithm_version_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("algorithm_versions.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    parameters_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    algorithm_version: Mapped[AlgorithmVersion] = relationship(back_populates="configuration")


class AlgorithmLifecycleEvent(Base, UUIDMixin):
    """Immutable audit trail of algorithm version lifecycle transitions."""

    __tablename__ = "algorithm_lifecycle_events"

    algorithm_version_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("algorithm_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    from_stage: Mapped[str] = mapped_column(String(40), nullable=False)
    to_stage: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )

    algorithm_version: Mapped[AlgorithmVersion] = relationship(back_populates="lifecycle_events")


class AlgorithmSubscription(Base, UUIDMixin, TimestampMixin):
    """Customer's active selection of a proprietary algorithm for automated execution."""

    __tablename__ = "algorithm_subscriptions"
    __table_args__ = (
        UniqueConstraint("user_id", "algorithm_id", name="uq_user_algorithm_subscription"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    algorithm_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("algorithms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    lot_multiplier: Mapped[int] = mapped_column(nullable=False, default=1)
