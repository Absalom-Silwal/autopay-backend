import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_stripe_webhook_processing_and_deduplication(client: AsyncClient):
    # Construct mock stripe webhook event payload
    webhook_payload = {
        "id": "evt_test_webhook_12345",
        "object": "event",
        "type": "payment_intent.succeeded",
        "data": {
            "object": {
                "id": "pi_mock_99999",
                "amount": 2999,
                "currency": "usd",
                "status": "succeeded",
            }
        }
    }

    # 1. Send Webhook Event
    res1 = await client.post("/api/v1/webhooks/stripe", json=webhook_payload)
    assert res1.status_code == 200
    evt_data = res1.json()
    assert evt_data["provider_event_id"] == "evt_test_webhook_12345"
    assert evt_data["processed"] is True

    # 2. Re-send identical Webhook Event (Idempotent duplicate handling)
    res2 = await client.post("/api/v1/webhooks/stripe", json=webhook_payload)
    assert res2.status_code == 200
    evt_data2 = res2.json()
    assert evt_data2["id"] == evt_data["id"]
