import json
from typing import Any, Dict, Optional
import stripe
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import PaymentStatus
from app.core.config import settings
from app.core.exceptions import BadRequestException
from app.modules.payments.models import Payment
from app.modules.webhooks.models import WebhookEvent
from app.modules.webhooks.repository import WebhookRepository


class WebhookService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.webhook_repo = WebhookRepository(session)

    def verify_and_construct_stripe_event(
        self, payload_bytes: bytes, sig_header: Optional[str]
    ) -> Dict[str, Any]:
        if settings.PAYMENT_PROVIDER_MODE == "mock":
            # In mock mode, construct dictionary directly from JSON payload
            try:
                return json.loads(payload_bytes.decode("utf-8"))
            except Exception as e:
                raise BadRequestException(f"Invalid JSON payload: {str(e)}")

        if not sig_header:
            raise BadRequestException("Missing stripe-signature header")

        try:
            event = stripe.Webhook.construct_event(
                payload=payload_bytes,
                sig_header=sig_header,
                secret=settings.STRIPE_WEBHOOK_SECRET,
            )
            return dict(event)
        except stripe.error.SignatureVerificationError as e:
            raise BadRequestException(f"Invalid webhook signature: {str(e)}")
        except Exception as e:
            raise BadRequestException(f"Webhook construction failed: {str(e)}")

    async def process_stripe_event(self, event_dict: Dict[str, Any]) -> WebhookEvent:
        event_id = event_dict.get("id")
        event_type = event_dict.get("type")

        if not event_id or not event_type:
            raise BadRequestException("Invalid webhook event payload: missing id or type")

        # Check for duplicate webhook event (Idempotent handling)
        existing_event = await self.webhook_repo.get_by_provider_event_id("STRIPE", event_id)
        if existing_event:
            return existing_event

        webhook_event = await self.webhook_repo.create(
            provider="STRIPE",
            provider_event_id=event_id,
            event_type=event_type,
            payload=event_dict,
        )

        data_obj = event_dict.get("data", {}).get("object", {})
        provider_payment_id = data_obj.get("id")

        if provider_payment_id:
            # Query internal payment by provider_payment_id
            stmt = select(Payment).where(Payment.provider_payment_id == provider_payment_id)
            res = await self.session.execute(stmt)
            payment = res.scalar_one_or_none()

            if payment:
                if event_type == "payment_intent.succeeded":
                    payment.status = PaymentStatus.SUCCEEDED
                elif event_type == "payment_intent.payment_failed":
                    payment.status = PaymentStatus.FAILED
                    payment.failure_reason = data_obj.get("last_payment_error", {}).get("message") or "Webhook: Payment failed"
                elif event_type == "payment_intent.processing":
                    payment.status = PaymentStatus.PROCESSING
                await self.session.flush()

        await self.webhook_repo.mark_processed(webhook_event)
        return webhook_event
