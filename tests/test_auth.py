import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient):
    # 1. Register User & Org
    reg_payload = {
        "email": "testowner@example.com",
        "password": "Password123!",
        "full_name": "Test Owner",
        "organization_name": "Acme Payments Corp",
    }
    reg_response = await client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_response.status_code == 201
    token_data = reg_response.json()
    assert "access_token" in token_data
    assert "refresh_token" in token_data

    # 2. Login
    login_payload = {
        "email": "testowner@example.com",
        "password": "Password123!",
    }
    login_response = await client.post("/api/v1/auth/login", json=login_payload)
    assert login_response.status_code == 200
    login_tokens = login_response.json()
    assert "access_token" in login_tokens

    # 3. GET /auth/me
    headers = {"Authorization": f"Bearer {login_tokens['access_token']}"}
    me_response = await client.get("/api/v1/auth/me", headers=headers)
    assert me_response.status_code == 200
    me_data = me_response.json()
    assert me_data["user"]["email"] == "testowner@example.com"
    assert len(me_data["organizations"]) == 1
    assert me_data["organizations"][0]["role"] == "OWNER"
    assert me_data["organizations"][0]["organization"]["name"] == "Acme Payments Corp"


@pytest.mark.asyncio
async def test_invalid_login(client: AsyncClient):
    login_payload = {
        "email": "nonexistent@example.com",
        "password": "WrongPassword",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"
