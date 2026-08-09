import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.common.enums import PlanFrequency, PlanStatus


class PaymentPlanBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    amount: Decimal = Field(..., gt=Decimal("0.00"), description="Plan amount greater than zero")
    currency: str = Field(default="USD", min_length=3, max_length=3)
    frequency: PlanFrequency
    interval: int = Field(default=1, ge=1)
    start_date: datetime
    end_date: Optional[datetime] = None

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        return v.upper()


class PaymentPlanCreate(PaymentPlanBase):
    customer_id: uuid.UUID

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, v: Optional[datetime], info) -> Optional[datetime]:
        start_date = info.data.get("start_date")
        if v and start_date and v <= start_date:
            raise ValueError("end_date must be strictly after start_date")
        return v


class PaymentPlanUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    amount: Optional[Decimal] = Field(None, gt=Decimal("0.00"))


class PaymentPlanResponse(PaymentPlanBase):
    id: uuid.UUID
    organization_id: uuid.UUID
    customer_id: uuid.UUID
    next_payment_at: datetime
    status: PlanStatus
    provider: str
    provider_reference: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
