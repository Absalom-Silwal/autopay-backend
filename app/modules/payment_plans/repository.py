import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import PlanFrequency, PlanStatus
from app.common.pagination import PaginationParams
from app.modules.payment_plans.models import PaymentPlan


class PaymentPlanRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        organization_id: uuid.UUID,
        customer_id: uuid.UUID,
        name: str,
        amount: Decimal,
        frequency: PlanFrequency,
        start_date: datetime,
        next_payment_at: datetime,
        currency: str = "USD",
        interval: int = 1,
        description: Optional[str] = None,
        end_date: Optional[datetime] = None,
        provider: str = "STRIPE",
        provider_reference: Optional[str] = None,
    ) -> PaymentPlan:
        plan = PaymentPlan(
            organization_id=organization_id,
            customer_id=customer_id,
            name=name,
            description=description,
            amount=amount,
            currency=currency,
            frequency=frequency,
            interval=interval,
            start_date=start_date,
            end_date=end_date,
            next_payment_at=next_payment_at,
            status=PlanStatus.ACTIVE,
            provider=provider,
            provider_reference=provider_reference,
        )
        self.session.add(plan)
        await self.session.flush()
        return plan

    async def get_by_id(self, plan_id: uuid.UUID, organization_id: uuid.UUID) -> Optional[PaymentPlan]:
        stmt = select(PaymentPlan).where(
            PaymentPlan.id == plan_id,
            PaymentPlan.organization_id == organization_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_paginated(
        self, organization_id: uuid.UUID, params: PaginationParams
    ) -> Tuple[List[PaymentPlan], int]:
        query = select(PaymentPlan).where(PaymentPlan.organization_id == organization_id)
        count_query = select(func.count()).select_from(query.subquery())
        
        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        stmt = query.order_by(PaymentPlan.created_at.desc()).offset(params.offset).limit(params.page_size)
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def get_due_plans(self, target_time: Optional[datetime] = None, limit: int = 100) -> List[PaymentPlan]:
        now = target_time or datetime.now(timezone.utc)
        stmt = (
            select(PaymentPlan)
            .where(
                PaymentPlan.status == PlanStatus.ACTIVE,
                PaymentPlan.next_payment_at <= now,
            )
            .order_by(PaymentPlan.next_payment_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, plan: PaymentPlan, **fields) -> PaymentPlan:
        for k, v in fields.items():
            if v is not None and hasattr(plan, k):
                setattr(plan, k, v)
        await self.session.flush()
        return plan
