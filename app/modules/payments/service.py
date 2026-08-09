import uuid
from datetime import datetime, timezone
from typing import List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import PaymentAttemptStatus, PaymentStatus
from app.common.pagination import PaginationParams
from app.common.utils import decimal_to_cents
from app.core.exceptions import BadRequestException, NotFoundException
from app.infrastructure.providers.factory import get_payment_provider
from app.modules.customers.repository import CustomerRepository
from app.modules.payment_methods.repository import PaymentMethodRepository
from app.modules.payments.models import Payment
from app.modules.payments.repository import PaymentRepository


class PaymentService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.payment_repo = PaymentRepository(session)
        self.customer_repo = CustomerRepository(session)
        self.pm_repo = PaymentMethodRepository(session)
        self.provider = get_payment_provider()

    async def list_payments(
        self, organization_id: uuid.UUID, params: PaginationParams
    ) -> Tuple[List[Payment], int]:
        return await self.payment_repo.list_paginated(organization_id, params)

    async def get_payment(
        self, payment_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Payment:
        payment = await self.payment_repo.get_by_id(payment_id, organization_id)
        if not payment:
            raise NotFoundException("Payment not found", code="PAYMENT_NOT_FOUND")
        return payment

    async def execute_payment(self, payment_id: uuid.UUID) -> Payment:
        payment = await self.payment_repo.get_by_id_unscoped(payment_id)
        if not payment:
            raise NotFoundException("Payment not found", code="PAYMENT_NOT_FOUND")

        if payment.status in [PaymentStatus.SUCCEEDED, PaymentStatus.CANCELLED, PaymentStatus.REFUNDED]:
            return payment

        # Update status to PROCESSING
        await self.payment_repo.update_status(payment, status=PaymentStatus.PROCESSING)

        customer = await self.customer_repo.get_by_id(payment.customer_id, payment.organization_id)
        if not customer or not customer.stripe_customer_id:
            msg = "Customer has no valid provider customer ID"
            await self.payment_repo.create_attempt(
                payment_id=payment.id,
                attempt_number=len(payment.attempts) + 1,
                provider=payment.provider,
                status=PaymentAttemptStatus.FAILED,
                failure_code="missing_customer_id",
                failure_message=msg,
            )
            return await self.payment_repo.update_status(
                payment, status=PaymentStatus.FAILED, failure_reason=msg
            )

        pm = await self.pm_repo.get_default_for_customer(customer.id, payment.organization_id)
        if not pm:
            # Fall back to any active payment method
            pms = await self.pm_repo.list_by_customer(customer.id, payment.organization_id)
            if pms:
                pm = pms[0]

        if not pm:
            msg = "Customer has no active payment method attached"
            await self.payment_repo.create_attempt(
                payment_id=payment.id,
                attempt_number=len(payment.attempts) + 1,
                provider=payment.provider,
                status=PaymentAttemptStatus.FAILED,
                failure_code="missing_payment_method",
                failure_message=msg,
            )
            return await self.payment_repo.update_status(
                payment, status=PaymentStatus.FAILED, failure_reason=msg
            )

        attempt_number = len(payment.attempts) + 1
        idempotency_key = f"autopay:{payment.id}:attempt:{attempt_number}"
        amount_cents = decimal_to_cents(payment.amount)

        # Call payment provider abstraction
        result = await self.provider.process_payment(
            amount_cents=amount_cents,
            currency=payment.currency,
            provider_customer_id=customer.stripe_customer_id,
            provider_payment_method_id=pm.provider_payment_method_id,
            idempotency_key=idempotency_key,
            description=f"AutoPay Payment {payment.id}",
            metadata={
                "payment_id": str(payment.id),
                "organization_id": str(payment.organization_id),
                "customer_id": str(customer.id),
            },
        )

        if result.status == "succeeded":
            await self.payment_repo.create_attempt(
                payment_id=payment.id,
                attempt_number=attempt_number,
                provider=payment.provider,
                status=PaymentAttemptStatus.SUCCEEDED,
                provider_payment_id=result.provider_payment_id,
            )
            return await self.payment_repo.update_status(
                payment,
                status=PaymentStatus.SUCCEEDED,
                provider_payment_id=result.provider_payment_id,
                processed_at=datetime.now(timezone.utc),
            )
        elif result.is_transient_failure:
            await self.payment_repo.create_attempt(
                payment_id=payment.id,
                attempt_number=attempt_number,
                provider=payment.provider,
                status=PaymentAttemptStatus.FAILED,
                failure_code=result.failure_code,
                failure_message=result.failure_message,
            )
            await self.payment_repo.update_status(
                payment,
                status=PaymentStatus.SCHEDULED,
                failure_reason=result.failure_message,
            )
            raise RuntimeError(f"Transient payment failure: {result.failure_message}")
        else:
            await self.payment_repo.create_attempt(
                payment_id=payment.id,
                attempt_number=attempt_number,
                provider=payment.provider,
                status=PaymentAttemptStatus.FAILED,
                failure_code=result.failure_code,
                failure_message=result.failure_message,
            )
            return await self.payment_repo.update_status(
                payment,
                status=PaymentStatus.FAILED,
                failure_reason=result.failure_message,
                processed_at=datetime.now(timezone.utc),
            )
