import uuid
from typing import List, Optional
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import PaymentMethodStatus, PaymentMethodType, PaymentProviderType
from app.modules.payment_methods.models import PaymentMethod


class PaymentMethodRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        organization_id: uuid.UUID,
        customer_id: uuid.UUID,
        provider: PaymentProviderType,
        provider_payment_method_id: str,
        type: PaymentMethodType = PaymentMethodType.CARD,
        is_default: bool = False,
    ) -> PaymentMethod:
        if is_default:
            # Set previous defaults to False
            await self.session.execute(
                update(PaymentMethod)
                .where(
                    PaymentMethod.customer_id == customer_id,
                    PaymentMethod.organization_id == organization_id,
                )
                .values(is_default=False)
            )

        pm = PaymentMethod(
            organization_id=organization_id,
            customer_id=customer_id,
            provider=provider,
            provider_payment_method_id=provider_payment_method_id,
            type=type,
            status=PaymentMethodStatus.ACTIVE,
            is_default=is_default,
        )
        self.session.add(pm)
        await self.session.flush()
        return pm

    async def get_by_id(self, pm_id: uuid.UUID, organization_id: uuid.UUID) -> Optional[PaymentMethod]:
        stmt = select(PaymentMethod).where(
            PaymentMethod.id == pm_id,
            PaymentMethod.organization_id == organization_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_customer(
        self, customer_id: uuid.UUID, organization_id: uuid.UUID
    ) -> List[PaymentMethod]:
        stmt = select(PaymentMethod).where(
            PaymentMethod.customer_id == customer_id,
            PaymentMethod.organization_id == organization_id,
            PaymentMethod.status == PaymentMethodStatus.ACTIVE,
        ).order_by(PaymentMethod.is_default.desc(), PaymentMethod.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_default_for_customer(
        self, customer_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Optional[PaymentMethod]:
        stmt = select(PaymentMethod).where(
            PaymentMethod.customer_id == customer_id,
            PaymentMethod.organization_id == organization_id,
            PaymentMethod.status == PaymentMethodStatus.ACTIVE,
            PaymentMethod.is_default == True,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
