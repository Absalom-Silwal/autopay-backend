import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from app.common.enums import PaymentMethodStatus, PaymentMethodType, PaymentProviderType


class PaymentMethodCreate(BaseModel):
    payment_method_token: str = Field(..., min_length=1, description="Stripe PaymentMethod token (e.g. pm_123 or tok_123)")
    is_default: bool = False


class PaymentMethodResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    customer_id: uuid.UUID
    provider: PaymentProviderType
    provider_payment_method_id: str
    type: PaymentMethodType
    status: PaymentMethodStatus
    is_default: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
