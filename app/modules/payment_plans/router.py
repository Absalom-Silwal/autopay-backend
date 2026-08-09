import uuid
from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginatedResponse, PaginationParams
from app.core.dependencies import get_current_user, get_tenant_membership
from app.database.session import get_db
from app.modules.payment_plans.schemas import PaymentPlanCreate, PaymentPlanResponse, PaymentPlanUpdate
from app.modules.payment_plans.service import PaymentPlanService
from app.modules.users.models import User

router = APIRouter(prefix="/payment-plans", tags=["Payment Plans"])


@router.post("", response_model=PaymentPlanResponse, status_code=status.HTTP_201_CREATED)
async def create_payment_plan(
    data: PaymentPlanCreate,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = PaymentPlanService(db)
    return await service.create_plan(organization_id=x_organization_id, data=data)


@router.get("", response_model=PaginatedResponse[PaymentPlanResponse])
async def list_payment_plans(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    params = PaginationParams(page=page, page_size=page_size)
    service = PaymentPlanService(db)
    items, total = await service.list_plans(organization_id=x_organization_id, params=params)
    return PaginatedResponse.create(items=items, total=total, params=params)


@router.get("/{id}", response_model=PaymentPlanResponse)
async def get_payment_plan(
    id: uuid.UUID,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = PaymentPlanService(db)
    return await service.get_plan(plan_id=id, organization_id=x_organization_id)


@router.patch("/{id}", response_model=PaymentPlanResponse)
async def update_payment_plan(
    id: uuid.UUID,
    data: PaymentPlanUpdate,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = PaymentPlanService(db)
    return await service.update_plan(plan_id=id, organization_id=x_organization_id, data=data)


@router.post("/{id}/pause", response_model=PaymentPlanResponse)
async def pause_payment_plan(
    id: uuid.UUID,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = PaymentPlanService(db)
    return await service.pause_plan(plan_id=id, organization_id=x_organization_id)


@router.post("/{id}/resume", response_model=PaymentPlanResponse)
async def resume_payment_plan(
    id: uuid.UUID,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = PaymentPlanService(db)
    return await service.resume_plan(plan_id=id, organization_id=x_organization_id)


@router.post("/{id}/cancel", response_model=PaymentPlanResponse)
async def cancel_payment_plan(
    id: uuid.UUID,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = PaymentPlanService(db)
    return await service.cancel_plan(plan_id=id, organization_id=x_organization_id)
