import uuid
from typing import List
from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_tenant_membership
from app.database.session import get_db
from app.modules.payment_methods.schemas import PaymentMethodCreate, PaymentMethodResponse
from app.modules.payment_methods.service import PaymentMethodService
from app.modules.users.models import User

router = APIRouter(prefix="/customers/{customer_id}/payment-methods", tags=["Payment Methods"])


@router.post("", response_model=PaymentMethodResponse, status_code=status.HTTP_201_CREATED)
async def add_payment_method(
    customer_id: uuid.UUID,
    data: PaymentMethodCreate,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = PaymentMethodService(db)
    return await service.add_payment_method(
        organization_id=x_organization_id, customer_id=customer_id, data=data
    )


@router.get("", response_model=List[PaymentMethodResponse])
async def list_payment_methods(
    customer_id: uuid.UUID,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = PaymentMethodService(db)
    return await service.list_customer_payment_methods(
        organization_id=x_organization_id, customer_id=customer_id
    )
