import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List
from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Index, Integer, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import IdempotencyStatus, PaymentAttemptStatus, PaymentStatus
from app.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.modules.customers.models import Customer
    from app.modules.payment_plans.models import PaymentPlan


class Payment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "payments"
    __table_args__ = (
        Index("ix_payments_org_status", "organization_id", "status"),
        Index("ix_payments_scheduled_status", "scheduled_at", "status"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    payment_plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payment_plans.id", ondelete="SET NULL"), index=True, nullable=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[PaymentStatus] = mapped_column(
        SQLEnum(PaymentStatus, name="paymentstatus"), default=PaymentStatus.SCHEDULED, index=True, nullable=False
    )
    provider: Mapped[str] = mapped_column(String(50), default="STRIPE", nullable=False)
    provider_payment_id: Mapped[str] = mapped_column(String(255), index=True, nullable=True)
    failure_reason: Mapped[str] = mapped_column(Text, nullable=True)

    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="payments")
    payment_plan: Mapped["PaymentPlan"] = relationship("PaymentPlan", back_populates="payments")
    attempts: Mapped[List["PaymentAttempt"]] = relationship(
        "PaymentAttempt", back_populates="payment", cascade="all, delete-orphan", order_by="PaymentAttempt.attempt_number"
    )


class PaymentAttempt(Base, UUIDMixin):
    __tablename__ = "payment_attempts"

    payment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    provider_payment_id: Mapped[str] = mapped_column(String(255), nullable=True)
    status: Mapped[PaymentAttemptStatus] = mapped_column(
        SQLEnum(PaymentAttemptStatus, name="paymentattemptstatus"), nullable=False
    )
    failure_code: Mapped[str] = mapped_column(String(100), nullable=True)
    failure_message: Mapped[str] = mapped_column(Text, nullable=True)
    attempted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    payment: Mapped["Payment"] = relationship("Payment", back_populates="attempts")


class IdempotencyKey(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "idempotency_keys"
    __table_args__ = (
        UniqueConstraint("organization_id", "key", name="uq_idempotency_org_key"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    key: Mapped[str] = mapped_column(String(255), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    response: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=True)
    status: Mapped[IdempotencyStatus] = mapped_column(
        SQLEnum(IdempotencyStatus, name="idempotencystatus"), default=IdempotencyStatus.PROCESSING, nullable=False
    )
