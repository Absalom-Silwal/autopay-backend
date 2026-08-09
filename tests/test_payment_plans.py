from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_payment_plan_lifecycle(client: AsyncClient):
    # Setup Org & Customer
    u_res = await client.post("/api/v1/auth/register", json={
        "email": "planowner@example.com",
        "password": "Password123!",
        "full_name": "Plan Owner",
        "organization_name": "SaaS Billing Inc",
    })
    token = u_res.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    me = await client.get("/api/v1/auth/me", headers=h)
    org_id = me.json()["organizations"][0]["organization_id"]
    org_h = {**h, "X-Organization-Id": org_id}

    cust_res = await client.post("/api/v1/customers", json={
        "organization_id": org_id,
        "name": "Subscribing Customer",
        "email": "subscriber@example.com",
    }, headers=org_h)
    cust_id = cust_res.json()["id"]

    # 1. Create Payment Plan
    start = datetime.now(timezone.utc)
    plan_payload = {
        "customer_id": cust_id,
        "name": "Pro Monthly Plan",
        "amount": "49.99",
        "currency": "USD",
        "frequency": "MONTHLY",
        "interval": 1,
        "start_date": start.isoformat(),
    }
    create_res = await client.post("/api/v1/payment-plans", json=plan_payload, headers=org_h)
    assert create_res.status_code == 201
    plan_data = create_res.json()
    plan_id = plan_data["id"]
    assert plan_data["status"] == "ACTIVE"

    # 2. Pause Plan
    pause_res = await client.post(f"/api/v1/payment-plans/{plan_id}/pause", headers=org_h)
    assert pause_res.status_code == 200
    assert pause_res.json()["status"] == "PAUSED"

    # 3. Resume Plan
    resume_res = await client.post(f"/api/v1/payment-plans/{plan_id}/resume", headers=org_h)
    assert resume_res.status_code == 200
    assert resume_res.json()["status"] == "ACTIVE"

    # 4. Cancel Plan
    cancel_res = await client.post(f"/api/v1/payment-plans/{plan_id}/cancel", headers=org_h)
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "CANCELLED"

    # 5. Verify Resume Cancelled Plan fails
    resume_cancelled_res = await client.post(f"/api/v1/payment-plans/{plan_id}/resume", headers=org_h)
    assert resume_cancelled_res.status_code == 400
    assert resume_cancelled_res.json()["error"]["code"] == "CANNOT_RESUME_CANCELLED_PLAN"
