import pytest
from app.infrastructure.providers.mock import MockPaymentProvider


@pytest.mark.asyncio
async def test_mock_payment_provider_success():
    provider = MockPaymentProvider(should_fail=False)
    
    # 1. Customer Creation
    cus_res = await provider.create_customer(name="Test Customer", email="test@example.com")
    assert cus_res.provider_customer_id.startswith("cus_mock_")

    # 2. Payment Method Attachment
    pm_res = await provider.attach_payment_method(
        provider_customer_id=cus_res.provider_customer_id,
        payment_method_token="pm_card_visa",
    )
    assert pm_res.provider_payment_method_id == "pm_card_visa"

    # 3. Process Payment
    pay_res = await provider.process_payment(
        amount_cents=1999,
        currency="USD",
        provider_customer_id=cus_res.provider_customer_id,
        provider_payment_method_id=pm_res.provider_payment_method_id,
        idempotency_key="autopay:test:attempt:1",
    )
    assert pay_res.status == "succeeded"
    assert pay_res.provider_payment_id.startswith("pi_mock_")


@pytest.mark.asyncio
async def test_mock_payment_provider_transient_failure():
    provider = MockPaymentProvider(should_fail=True, is_transient=True)
    
    pay_res = await provider.process_payment(
        amount_cents=1999,
        currency="USD",
        provider_customer_id="cus_mock_123",
        provider_payment_method_id="pm_mock_123",
        idempotency_key="autopay:test:attempt:1",
    )
    assert pay_res.status == "failed"
    assert pay_res.is_transient_failure is True
    assert pay_res.failure_code == "network_timeout"
