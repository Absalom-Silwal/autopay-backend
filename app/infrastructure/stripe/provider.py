import stripe
from typing import Any, Dict, Optional
from app.core.config import settings
from app.infrastructure.providers.base import (
    PaymentProvider,
    ProviderCustomerResult,
    ProviderPaymentMethodResult,
    ProviderPaymentResult,
)


class StripePaymentProvider(PaymentProvider):
    def __init__(self, secret_key: Optional[str] = None):
        self.secret_key = secret_key or settings.STRIPE_SECRET_KEY
        stripe.api_key = self.secret_key

    async def create_customer(
        self, name: str, email: str, phone: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None
    ) -> ProviderCustomerResult:
        params: Dict[str, Any] = {"name": name, "email": email}
        if phone:
            params["phone"] = phone
        if metadata:
            params["metadata"] = metadata

        try:
            res = stripe.Customer.create(**params)
            return ProviderCustomerResult(
                provider_customer_id=res.id,
                raw_response=dict(res),
            )
        except Exception as e:
            raise RuntimeError(f"Stripe Customer creation failed: {str(e)}") from e

    async def attach_payment_method(
        self, provider_customer_id: str, payment_method_token: str
    ) -> ProviderPaymentMethodResult:
        try:
            pm = stripe.PaymentMethod.attach(
                payment_method_token,
                customer=provider_customer_id,
            )
            return ProviderPaymentMethodResult(
                provider_payment_method_id=pm.id,
                type=pm.type,
                raw_response=dict(pm),
            )
        except Exception as e:
            raise RuntimeError(f"Stripe PaymentMethod attach failed: {str(e)}") from e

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
        try:
            intent = stripe.PaymentIntent.create(
                amount=amount_cents,
                currency=currency.lower(),
                customer=provider_customer_id,
                payment_method=provider_payment_method_id,
                off_session=True,
                confirm=True,
                description=description,
                metadata=metadata or {},
                idempotency_key=idempotency_key,
            )

            status_str = intent.status
            if status_str == "succeeded":
                return ProviderPaymentResult(
                    provider_payment_id=intent.id,
                    status="succeeded",
                    raw_response=dict(intent),
                )
            elif status_str == "processing":
                return ProviderPaymentResult(
                    provider_payment_id=intent.id,
                    status="processing",
                    raw_response=dict(intent),
                )
            else:
                return ProviderPaymentResult(
                    provider_payment_id=intent.id,
                    status="failed",
                    failure_code=status_str,
                    failure_message=f"PaymentIntent status: {status_str}",
                    is_transient_failure=False,
                    raw_response=dict(intent),
                )

        except stripe.error.CardError as e:
            err = e.error
            return ProviderPaymentResult(
                provider_payment_id=err.payment_intent.id if err.payment_intent else "",
                status="failed",
                failure_code=err.code or "card_error",
                failure_message=err.message or str(e),
                is_transient_failure=False,
                raw_response={"error": str(e)},
            )
        except (stripe.error.APIConnectionError, stripe.error.RateLimitError, stripe.error.APIError) as e:
            # Transient infrastructure failures
            return ProviderPaymentResult(
                provider_payment_id="",
                status="failed",
                failure_code="transient_stripe_error",
                failure_message=str(e),
                is_transient_failure=True,
                raw_response={"error": str(e)},
            )
        except Exception as e:
            return ProviderPaymentResult(
                provider_payment_id="",
                status="failed",
                failure_code="unexpected_stripe_error",
                failure_message=str(e),
                is_transient_failure=False,
                raw_response={"error": str(e)},
            )

    async def refund_payment(
        self, provider_payment_id: str, amount_cents: Optional[int] = None
    ) -> ProviderPaymentResult:
        try:
            params: Dict[str, Any] = {"payment_intent": provider_payment_id}
            if amount_cents:
                params["amount"] = amount_cents

            refund = stripe.Refund.create(**params)
            return ProviderPaymentResult(
                provider_payment_id=refund.id,
                status="succeeded",
                raw_response=dict(refund),
            )
        except Exception as e:
            return ProviderPaymentResult(
                provider_payment_id="",
                status="failed",
                failure_code="refund_failed",
                failure_message=str(e),
                is_transient_failure=False,
                raw_response={"error": str(e)},
            )
