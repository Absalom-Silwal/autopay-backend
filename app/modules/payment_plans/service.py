import uuid
from datetime import datetime, timezone
from typing import List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import PlanStatus
from app.common.pagination import PaginationParams
from app.common.utils import calculate_next_payment_date
from app.core.exceptions import BadRequestException, NotFoundException
from app.modules.customers.repository import CustomerRepository
from app.modules.payment_plans.models import PaymentPlan
from app.modules.payment_plans.repository import PaymentPlanRepository
from app.modules.payment_plans.schemas import PaymentPlanCreate, PaymentPlanUpdate


class PaymentPlanService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.plan_repo = PaymentPlanRepository(session)
        self.customer_repo = CustomerRepository(session)

    async def create_plan(
        self, organization_id: uuid.UUID, data: PaymentPlanCreate
    ) -> PaymentPlan:
        customer = await self.customer_repo.get_by_id(data.customer_id, organization_id)
        if not customer:
            raise NotFoundException("Customer not found", code="CUSTOMER_NOT_FOUND")

        start_date = data.start_date
        if start_date.tzinfo is None:
            start_date = start_date.replace(tzinfo=timezone.utc)

        # Initial next payment at start date
        next_payment_at = start_date

        return await self.plan_repo.create(
            organization_id=organization_id,
            customer_id=data.customer_id,
            name=data.name,
            description=data.description,
            amount=data.amount,
            currency=data.currency,
            frequency=data.frequency,
            interval=data.interval,
            start_date=start_date,
            end_date=data.end_date,
            next_payment_at=next_payment_at,
        )

    async def list_plans(
        self, organization_id: uuid.UUID, params: PaginationParams
    ) -> Tuple[List[PaymentPlan], int]:
        return await self.plan_repo.list_paginated(organization_id, params)

    async def get_plan(
        self, plan_id: uuid.UUID, organization_id: uuid.UUID
    ) -> PaymentPlan:
        plan = await self.plan_repo.get_by_id(plan_id, organization_id)
        if not plan:
            raise NotFoundException("Payment plan not found", code="PLAN_NOT_FOUND")
        return plan

    async def update_plan(
        self, plan_id: uuid.UUID, organization_id: uuid.UUID, data: PaymentPlanUpdate
    ) -> PaymentPlan:
        plan = await self.get_plan(plan_id, organization_id)
        if plan.status == PlanStatus.CANCELLED:
            raise BadRequestException("Cannot modify a cancelled payment plan", code="PLAN_CANCELLED")

        return await self.plan_repo.update(
            plan,
            name=data.name,
            description=data.description,
            amount=data.amount,
        )

    async def pause_plan(self, plan_id: uuid.UUID, organization_id: uuid.UUID) -> PaymentPlan:
        plan = await self.get_plan(plan_id, organization_id)
        if plan.status == PlanStatus.CANCELLED:
            raise BadRequestException("Cannot pause a cancelled payment plan", code="PLAN_CANCELLED")
        if plan.status == PlanStatus.PAUSED:
            return plan

        return await self.plan_repo.update(plan, status=PlanStatus.PAUSED)

    async def resume_plan(self, plan_id: uuid.UUID, organization_id: uuid.UUID) -> PaymentPlan:
        plan = await self.get_plan(plan_id, organization_id)
        if plan.status == PlanStatus.CANCELLED:
            raise BadRequestException("Cannot resume a cancelled payment plan", code="CANNOT_RESUME_CANCELLED_PLAN")
        if plan.status == PlanStatus.ACTIVE:
            return plan

        now = datetime.now(timezone.utc)
        next_payment = plan.next_payment_at
        if next_payment.tzinfo is None:
            next_payment = next_payment.replace(tzinfo=timezone.utc)

        # If next payment was due while paused, recalculate from now
        if next_payment <= now:
            next_payment = calculate_next_payment_date(now, plan.frequency, plan.interval)

        return await self.plan_repo.update(plan, status=PlanStatus.ACTIVE, next_payment_at=next_payment)

    async def cancel_plan(self, plan_id: uuid.UUID, organization_id: uuid.UUID) -> PaymentPlan:
        plan = await self.get_plan(plan_id, organization_id)
        if plan.status == PlanStatus.CANCELLED:
            return plan

        return await self.plan_repo.update(plan, status=PlanStatus.CANCELLED)
