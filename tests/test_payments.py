import uuid
from datetime import datetime, timezone
from decimal import Decimal
import pytest
from httpx import AsyncClient
from app.modules.payments.service import PaymentService
from app.modules.payment_plans.service import PaymentPlanService


@pytest.mark.asyncio
async def test_payment_execution_and_attempts(client: AsyncClient, db_session):
    # Setup Auth, Org, Customer, Payment Plan
    u_res = await client.post("/api/v1/auth/register", json={
        "email": "payuser@example.com",
        "password": "Password123!",
        "full_name": "Pay User",
        "organization_name": "Payment Test Org",
    })
    token = u_res.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    me = await client.get("/api/v1/auth/me", headers=h)
    org_id_str = me.json()["organizations"][0]["organization_id"]
    org_id = uuid.UUID(org_id_str)
    org_h = {**h, "X-Organization-Id": org_id_str}

    cust_res = await client.post("/api/v1/customers", json={
        "organization_id": org_id_str,
        "name": "Paying Customer",
        "email": "paying@example.com",
    }, headers=org_h)
    cust_id_str = cust_res.json()["id"]
    cust_id = uuid.UUID(cust_id_str)

    # Add Payment Method
    pm_res = await client.post(
        f"/api/v1/customers/{cust_id_str}/payment-methods",
        json={"payment_method_token": "pm_card_visa", "is_default": True},
        headers=org_h,
    )
    assert pm_res.status_code == 201

    # Create Payment Plan
    plan_res = await client.post("/api/v1/payment-plans", json={
        "customer_id": cust_id_str,
        "name": "Standard Plan",
        "amount": "99.00",
        "currency": "USD",
        "frequency": "MONTHLY",
        "interval": 1,
        "start_date": datetime.now(timezone.utc).isoformat(),
    }, headers=org_h)
    plan_id_str = plan_res.json()["id"]
    plan_id = uuid.UUID(plan_id_str)

    # Execute Payment via PaymentService
    pay_service = PaymentService(db_session)
    payment = await pay_service.payment_repo.create(
        organization_id=org_id,
        customer_id=cust_id,
        payment_plan_id=plan_id,
        amount=Decimal("99.00"),
        currency="USD",
        scheduled_at=datetime.now(timezone.utc),
    )

    executed_payment = await pay_service.execute_payment(payment.id)
    assert executed_payment.status == "SUCCEEDED"
    assert len(executed_payment.attempts) == 1
    assert executed_payment.attempts[0].status == "SUCCEEDED"
    assert executed_payment.attempts[0].attempt_number == 1

    # GET /api/v1/payments endpoint test
    list_res = await client.get("/api/v1/payments?page=1&page_size=10", headers=org_h)
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] == 1
    assert list_data["items"][0]["status"] == "SUCCEEDED"
