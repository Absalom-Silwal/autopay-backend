import uuid
from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import CustomerStatus
from app.common.pagination import PaginationParams
from app.modules.customers.models import Customer


class CustomerRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        organization_id: uuid.UUID,
        name: str,
        email: str,
        phone: Optional[str] = None,
        stripe_customer_id: Optional[str] = None,
    ) -> Customer:
        customer = Customer(
            organization_id=organization_id,
            name=name,
            email=email,
            phone=phone,
            stripe_customer_id=stripe_customer_id,
            status=CustomerStatus.ACTIVE,
        )
        self.session.add(customer)
        await self.session.flush()
        return customer

    async def get_by_id(self, customer_id: uuid.UUID, organization_id: uuid.UUID) -> Optional[Customer]:
        stmt = select(Customer).where(
            Customer.id == customer_id,
            Customer.organization_id == organization_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_paginated(
        self, organization_id: uuid.UUID, params: PaginationParams
    ) -> Tuple[List[Customer], int]:
        query = select(Customer).where(Customer.organization_id == organization_id)
        count_query = select(func.count()).select_from(query.subquery())
        
        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        stmt = query.order_by(Customer.created_at.desc()).offset(params.offset).limit(params.page_size)
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def update(self, customer: Customer, **fields) -> Customer:
        for k, v in fields.items():
            if v is not None and hasattr(customer, k):
                setattr(customer, k, v)
        await self.session.flush()
        return customer

    async def soft_delete(self, customer: Customer) -> Customer:
        customer.status = CustomerStatus.INACTIVE
        await self.session.flush()
        return customer
