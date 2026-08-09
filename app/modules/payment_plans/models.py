import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List
from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import PlanFrequency, PlanStatus
from app.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.modules.customers.models import Customer
    from app.modules.payments.models import Payment


class PaymentPlan(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "payment_plans"
    __table_args__ = (
        Index("ix_payment_plans_status_next_due", "status", "next_payment_at"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    frequency: Mapped[PlanFrequency] = mapped_column(
        SQLEnum(PlanFrequency, name="planfrequency"), nullable=False
    )
    interval: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    next_payment_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    status: Mapped[PlanStatus] = mapped_column(
        SQLEnum(PlanStatus, name="planstatus"), default=PlanStatus.ACTIVE, index=True, nullable=False
    )
    provider: Mapped[str] = mapped_column(String(50), default="STRIPE", nullable=False)
    provider_reference: Mapped[str] = mapped_column(String(255), nullable=True)

    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="payment_plans")
    payments: Mapped[List["Payment"]] = relationship("Payment", back_populates="payment_plan")
