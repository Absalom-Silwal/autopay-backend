import uuid
from typing import TYPE_CHECKING, List
from sqlalchemy import Enum as SQLEnum, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import CustomerStatus
from app.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.modules.payment_methods.models import PaymentMethod
    from app.modules.payment_plans.models import PaymentPlan
    from app.modules.payments.models import Payment


class Customer(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "customers"
    __table_args__ = (
        Index("ix_customers_org_email", "organization_id", "email"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=True)
    status: Mapped[CustomerStatus] = mapped_column(
        SQLEnum(CustomerStatus, name="customerstatus"), default=CustomerStatus.ACTIVE, nullable=False
    )
    stripe_customer_id: Mapped[str] = mapped_column(String(255), index=True, nullable=True)

    # Relationships
    payment_methods: Mapped[List["PaymentMethod"]] = relationship(
        "PaymentMethod", back_populates="customer", cascade="all, delete-orphan"
    )
    payment_plans: Mapped[List["PaymentPlan"]] = relationship(
        "PaymentPlan", back_populates="customer", cascade="all, delete-orphan"
    )
    payments: Mapped[List["Payment"]] = relationship(
        "Payment", back_populates="customer", cascade="all, delete-orphan"
    )
