import uuid
from typing import TYPE_CHECKING
from sqlalchemy import Boolean, Enum as SQLEnum, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import PaymentMethodStatus, PaymentMethodType, PaymentProviderType
from app.database.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.modules.customers.models import Customer


class PaymentMethod(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "payment_methods"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    provider: Mapped[PaymentProviderType] = mapped_column(
        SQLEnum(PaymentProviderType, name="paymentprovidertype"), default=PaymentProviderType.STRIPE, nullable=False
    )
    provider_payment_method_id: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[PaymentMethodType] = mapped_column(
        SQLEnum(PaymentMethodType, name="paymentmethodtype"), default=PaymentMethodType.CARD, nullable=False
    )
    status: Mapped[PaymentMethodStatus] = mapped_column(
        SQLEnum(PaymentMethodStatus, name="paymentmethodstatus"), default=PaymentMethodStatus.ACTIVE, nullable=False
    )
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="payment_methods")
