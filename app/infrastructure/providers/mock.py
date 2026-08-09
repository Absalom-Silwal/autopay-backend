import uuid
from typing import Any, Dict, Optional
from app.infrastructure.providers.base import (
    PaymentProvider,
    ProviderCustomerResult,
    ProviderPaymentMethodResult,
    ProviderPaymentResult,
)


class MockPaymentProvider(PaymentProvider):
    def __init__(self, should_fail: bool = False, is_transient: bool = False):
        self.should_fail = should_fail
        self.is_transient = is_transient

    async def create_customer(
        self, name: str, email: str, phone: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None
    ) -> ProviderCustomerResult:
        mock_id = f"cus_mock_{uuid.uuid4().hex[:12]}"
        return ProviderCustomerResult(
            provider_customer_id=mock_id,
            raw_response={"id": mock_id, "name": name, "email": email, "object": "customer"},
        )

    async def attach_payment_method(
        self, provider_customer_id: str, payment_method_token: str
    ) -> ProviderPaymentMethodResult:
        pm_id = payment_method_token if payment_method_token.startswith("pm_") else f"pm_mock_{uuid.uuid4().hex[:12]}"
        return ProviderPaymentMethodResult(
            provider_payment_method_id=pm_id,
            type="card",
            raw_response={"id": pm_id, "customer": provider_customer_id, "object": "payment_method"},
        )

    async def process_payment(
        self,
        amount_cents: int,
        currency: str,
        provider_customer_id: str,
        provider_payment_method_id: str,
        idempotency_key: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ProviderPaymentResult:
        if self.should_fail:
            if self.is_transient:
                return ProviderPaymentResult(
                    provider_payment_id="",
                    status="failed",
                    failure_code="network_timeout",
                    failure_message="Mock temporary network timeout error",
                    is_transient_failure=True,
                    raw_response={"error": "network_timeout"},
                )
            else:
                return ProviderPaymentResult(
                    provider_payment_id="",
                    status="failed",
                    failure_code="card_declined",
                    failure_message="Mock card declined error",
                    is_transient_failure=False,
                    raw_response={"error": "card_declined"},
                )

        payment_id = f"pi_mock_{uuid.uuid4().hex[:12]}"
        return ProviderPaymentResult(
            provider_payment_id=payment_id,
            status="succeeded",
            raw_response={
                "id": payment_id,
                "amount": amount_cents,
                "currency": currency,
                "status": "succeeded",
                "idempotency_key": idempotency_key,
            },
        )

    async def refund_payment(
        self, provider_payment_id: str, amount_cents: Optional[int] = None
    ) -> ProviderPaymentResult:
        refund_id = f"re_mock_{uuid.uuid4().hex[:12]}"
        return ProviderPaymentResult(
            provider_payment_id=refund_id,
            status="succeeded",
            raw_response={"id": refund_id, "payment_intent": provider_payment_id, "status": "succeeded"},
        )
