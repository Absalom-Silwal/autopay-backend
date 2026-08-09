import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.common.enums import PaymentAttemptStatus, PaymentStatus
from app.common.pagination import PaginationParams
from app.modules.payments.models import Payment, PaymentAttempt


class PaymentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        organization_id: uuid.UUID,
        customer_id: uuid.UUID,
        amount: Decimal,
        currency: str,
        scheduled_at: datetime,
        payment_plan_id: Optional[uuid.UUID] = None,
        provider: str = "STRIPE",
    ) -> Payment:
        payment = Payment(
            organization_id=organization_id,
            customer_id=customer_id,
            payment_plan_id=payment_plan_id,
            amount=amount,
            currency=currency,
            scheduled_at=scheduled_at,
            status=PaymentStatus.SCHEDULED,
            provider=provider,
        )
        self.session.add(payment)
        await self.session.flush()
        return payment

    async def get_by_id(self, payment_id: uuid.UUID, organization_id: uuid.UUID) -> Optional[Payment]:
        stmt = (
            select(Payment)
            .options(selectinload(Payment.attempts))
            .where(
                Payment.id == payment_id,
                Payment.organization_id == organization_id,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_unscoped(self, payment_id: uuid.UUID) -> Optional[Payment]:
        stmt = (
            select(Payment)
            .options(selectinload(Payment.attempts))
            .where(Payment.id == payment_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_paginated(
        self, organization_id: uuid.UUID, params: PaginationParams
    ) -> Tuple[List[Payment], int]:
        query = select(Payment).where(Payment.organization_id == organization_id)
        count_query = select(func.count()).select_from(query.subquery())
        
        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        stmt = (
            query.options(selectinload(Payment.attempts))
            .order_by(Payment.created_at.desc())
            .offset(params.offset)
            .limit(params.page_size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def create_attempt(
        self,
        payment_id: uuid.UUID,
        attempt_number: int,
        provider: str,
        status: PaymentAttemptStatus,
        provider_payment_id: Optional[str] = None,
        failure_code: Optional[str] = None,
        failure_message: Optional[str] = None,
    ) -> PaymentAttempt:
        attempt = PaymentAttempt(
            payment_id=payment_id,
            attempt_number=attempt_number,
            provider=provider,
            provider_payment_id=provider_payment_id,
            status=status,
            failure_code=failure_code,
            failure_message=failure_message,
        )
        self.session.add(attempt)
        await self.session.flush()
        return attempt

    async def update_status(
        self,
        payment: Payment,
        status: PaymentStatus,
        provider_payment_id: Optional[str] = None,
        failure_reason: Optional[str] = None,
        processed_at: Optional[datetime] = None,
    ) -> Payment:
        payment.status = status
        if provider_payment_id:
            payment.provider_payment_id = provider_payment_id
        if failure_reason:
            payment.failure_reason = failure_reason
        if processed_at or status in [PaymentStatus.SUCCEEDED, PaymentStatus.FAILED]:
            payment.processed_at = processed_at or datetime.now(timezone.utc)
        await self.session.flush()
        return payment
