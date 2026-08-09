import uuid
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict
from app.common.enums import PaymentAttemptStatus, PaymentStatus


class PaymentAttemptResponse(BaseModel):
    id: uuid.UUID
    payment_id: uuid.UUID
    attempt_number: int
    provider: str
    provider_payment_id: Optional[str] = None
    status: PaymentAttemptStatus
    failure_code: Optional[str] = None
    failure_message: Optional[str] = None
    attempted_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaymentResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    customer_id: uuid.UUID
    payment_plan_id: Optional[uuid.UUID] = None
    amount: Decimal
    currency: str
    scheduled_at: datetime
    processed_at: Optional[datetime] = None
    status: PaymentStatus
    provider: str
    provider_payment_id: Optional[str] = None
    failure_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    attempts: List[PaymentAttemptResponse] = []

    model_config = ConfigDict(from_attributes=True)
