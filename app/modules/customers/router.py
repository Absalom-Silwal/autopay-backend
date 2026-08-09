import uuid
from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginatedResponse, PaginationParams
from app.core.dependencies import get_current_user, get_tenant_membership
from app.database.session import get_db
from app.modules.customers.schemas import CustomerCreate, CustomerResponse, CustomerUpdate
from app.modules.customers.service import CustomerService
from app.modules.users.models import User

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
async def create_customer(
    data: CustomerCreate,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = CustomerService(db)
    return await service.create_customer(organization_id=x_organization_id, data=data)


@router.get("", response_model=PaginatedResponse[CustomerResponse])
async def list_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    params = PaginationParams(page=page, page_size=page_size)
    service = CustomerService(db)
    items, total = await service.list_customers(organization_id=x_organization_id, params=params)
    return PaginatedResponse.create(items=items, total=total, params=params)


@router.get("/{id}", response_model=CustomerResponse)
async def get_customer(
    id: uuid.UUID,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = CustomerService(db)
    return await service.get_customer(customer_id=id, organization_id=x_organization_id)


@router.patch("/{id}", response_model=CustomerResponse)
async def update_customer(
    id: uuid.UUID,
    data: CustomerUpdate,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = CustomerService(db)
    return await service.update_customer(customer_id=id, organization_id=x_organization_id, data=data)


@router.delete("/{id}", response_model=CustomerResponse)
async def delete_customer(
    id: uuid.UUID,
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    service = CustomerService(db)
    return await service.delete_customer(customer_id=id, organization_id=x_organization_id)
