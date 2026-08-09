import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import pytest
from app.common.enums import PlanFrequency, PlanStatus
from app.modules.payment_plans.repository import PaymentPlanRepository
from app.modules.payments.repository import PaymentRepository
from app.common.utils import calculate_next_payment_date


@pytest.mark.asyncio
async def test_scheduler_due_plan_scanning(db_session):
    plan_repo = PaymentPlanRepository(db_session)

    # 1. Create a due plan (next_payment_at in past)
    now = datetime.now(timezone.utc)
    past_due_date = now - timedelta(days=1)
    org_id = uuid.uuid4()
    cust_id = uuid.uuid4()
    
    plan = await plan_repo.create(
        organization_id=org_id,
        customer_id=cust_id,
        name="Past Due Plan",
        amount=Decimal("19.99"),
        frequency=PlanFrequency.MONTHLY,
        start_date=past_due_date,
        next_payment_at=past_due_date,
    )

    # 2. Query due plans
    due_plans = await plan_repo.get_due_plans(target_time=now)
    assert len(due_plans) == 1
    assert due_plans[0].id == plan.id

    # 3. Simulate scheduler advancing next_payment_at
    next_date = calculate_next_payment_date(plan.next_payment_at, plan.frequency, plan.interval)
    updated_plan = await plan_repo.update(plan, next_payment_at=next_date)
    assert updated_plan.next_payment_at > now

    # 4. Verify plan is no longer returned in due plans scan
    due_plans_after = await plan_repo.get_due_plans(target_time=now)
    assert len(due_plans_after) == 0
