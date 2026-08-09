import uuid
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import PaymentProviderType
from app.core.exceptions import BadRequestException, NotFoundException
from app.infrastructure.providers.factory import get_payment_provider
from app.modules.customers.repository import CustomerRepository
from app.modules.payment_methods.models import PaymentMethod
from app.modules.payment_methods.repository import PaymentMethodRepository
from app.modules.payment_methods.schemas import PaymentMethodCreate


class PaymentMethodService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.pm_repo = PaymentMethodRepository(session)
        self.customer_repo = CustomerRepository(session)
        self.provider = get_payment_provider()

    async def add_payment_method(
        self, organization_id: uuid.UUID, customer_id: uuid.UUID, data: PaymentMethodCreate
    ) -> PaymentMethod:
        customer = await self.customer_repo.get_by_id(customer_id, organization_id)
        if not customer:
            raise NotFoundException("Customer not found", code="CUSTOMER_NOT_FOUND")

        stripe_cus_id = customer.stripe_customer_id or f"cus_mock_{customer.id.hex[:10]}"

        # Attach token to external provider
        provider_pm = await self.provider.attach_payment_method(
            provider_customer_id=stripe_cus_id,
            payment_method_token=data.payment_method_token,
        )

        return await self.pm_repo.create(
            organization_id=organization_id,
            customer_id=customer_id,
            provider=PaymentProviderType.STRIPE if hasattr(self.provider, "secret_key") else PaymentProviderType.MOCK,
            provider_payment_method_id=provider_pm.provider_payment_method_id,
            is_default=data.is_default,
        )

    async def list_customer_payment_methods(
        self, organization_id: uuid.UUID, customer_id: uuid.UUID
    ) -> List[PaymentMethod]:
        customer = await self.customer_repo.get_by_id(customer_id, organization_id)
        if not customer:
            raise NotFoundException("Customer not found", code="CUSTOMER_NOT_FOUND")
        return await self.pm_repo.list_by_customer(customer_id, organization_id)
