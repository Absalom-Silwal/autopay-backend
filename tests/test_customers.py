import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_customer_crud_and_tenant_isolation(client: AsyncClient):
    # 1. Register User 1
    u1_res = await client.post("/api/v1/auth/register", json={
        "email": "user1@tenant1.com",
        "password": "Password123!",
        "full_name": "User One",
        "organization_name": "Tenant One Org",
    })
    token1 = u1_res.json()["access_token"]
    h1 = {"Authorization": f"Bearer {token1}"}

    me1 = await client.get("/api/v1/auth/me", headers=h1)
    org1_id = me1.json()["organizations"][0]["organization_id"]

    # 2. Register User 2 (Tenant 2)
    u2_res = await client.post("/api/v1/auth/register", json={
        "email": "user2@tenant2.com",
        "password": "Password123!",
        "full_name": "User Two",
        "organization_name": "Tenant Two Org",
    })
    token2 = u2_res.json()["access_token"]
    h2 = {"Authorization": f"Bearer {token2}"}

    me2 = await client.get("/api/v1/auth/me", headers=h2)
    org2_id = me2.json()["organizations"][0]["organization_id"]

    # 3. Create Customer in Tenant 1
    cust_payload = {
        "organization_id": org1_id,
        "name": "Customer John Doe",
        "email": "johndoe@example.com",
        "phone": "+1234567890",
    }
    cust_h1 = {**h1, "X-Organization-Id": org1_id}
    create_res = await client.post("/api/v1/customers", json=cust_payload, headers=cust_h1)
    assert create_res.status_code == 201
    cust_data = create_res.json()
    cust_id = cust_data["id"]
    assert cust_data["name"] == "Customer John Doe"

    # 4. Tenant Isolation Check: User 2 trying to access Tenant 1 customer
    cross_tenant_h2 = {**h2, "X-Organization-Id": org1_id}
    forbidden_res = await client.get(f"/api/v1/customers/{cust_id}", headers=cross_tenant_h2)
    assert forbidden_res.status_code == 403

    # 5. List Customers for Tenant 1
    list_res = await client.get("/api/v1/customers?page=1&page_size=10", headers=cust_h1)
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] == 1
    assert list_data["items"][0]["email"] == "johndoe@example.com"
