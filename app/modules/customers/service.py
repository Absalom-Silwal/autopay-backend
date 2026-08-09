import uuid
from typing import List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginationParams
from app.core.exceptions import NotFoundException
from app.infrastructure.providers.factory import get_payment_provider
from app.modules.customers.models import Customer
from app.modules.customers.repository import CustomerRepository
from app.modules.customers.schemas import CustomerCreate, CustomerUpdate


class CustomerService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.customer_repo = CustomerRepository(session)
        self.provider = get_payment_provider()

    async def create_customer(
        self, organization_id: uuid.UUID, data: CustomerCreate
    ) -> Customer:
        # Create external payment provider customer (e.g. Stripe Customer)
        stripe_customer_id = None
        try:
            provider_result = await self.provider.create_customer(
                name=data.name,
                email=data.email,
                phone=data.phone,
                metadata={"organization_id": str(organization_id)},
            )
            stripe_customer_id = provider_result.provider_customer_id
        except Exception:
            # Fallback or log if provider creation encounters issues
            pass

        return await self.customer_repo.create(
            organization_id=organization_id,
            name=data.name,
            email=data.email,
            phone=data.phone,
            stripe_customer_id=stripe_customer_id,
        )

    async def list_customers(
        self, organization_id: uuid.UUID, params: PaginationParams
    ) -> Tuple[List[Customer], int]:
        return await self.customer_repo.list_paginated(organization_id, params)

    async def get_customer(
        self, customer_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Customer:
        customer = await self.customer_repo.get_by_id(customer_id, organization_id)
        if not customer:
            raise NotFoundException("Customer not found", code="CUSTOMER_NOT_FOUND")
        return customer

    async def update_customer(
        self, customer_id: uuid.UUID, organization_id: uuid.UUID, data: CustomerUpdate
    ) -> Customer:
        customer = await self.get_customer(customer_id, organization_id)
        return await self.customer_repo.update(
            customer,
            name=data.name,
            email=data.email,
            phone=data.phone,
            status=data.status,
        )

    async def delete_customer(
        self, customer_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Customer:
        customer = await self.get_customer(customer_id, organization_id)
        return await self.customer_repo.soft_delete(customer)
