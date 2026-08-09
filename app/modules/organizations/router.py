import uuid
from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.modules.organizations.schemas import (
    MemberAddRequest,
    OrganizationCreate,
    OrganizationMembershipResponse,
    OrganizationResponse,
    OrganizationUpdate,
)
from app.modules.organizations.service import OrganizationService
from app.modules.users.models import User

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(
    data: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = OrganizationService(db)
    return await service.create_organization(user_id=current_user.id, data=data)


@router.get("", response_model=List[OrganizationMembershipResponse])
async def list_organizations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = OrganizationService(db)
    return await service.list_user_organizations(current_user.id)


@router.get("/{id}", response_model=OrganizationResponse)
async def get_organization(
    id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = OrganizationService(db)
    return await service.get_organization(org_id=id, user_id=current_user.id)


@router.patch("/{id}", response_model=OrganizationResponse)
async def update_organization(
    id: uuid.UUID,
    data: OrganizationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = OrganizationService(db)
    return await service.update_organization(org_id=id, user_id=current_user.id, data=data)


@router.post("/{id}/members", response_model=OrganizationMembershipResponse, status_code=status.HTTP_201_CREATED)
async def add_organization_member(
    id: uuid.UUID,
    data: MemberAddRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = OrganizationService(db)
    return await service.add_member_by_email(
        org_id=id,
        requester_user_id=current_user.id,
        target_email=data.user_email,
        role=data.role,
    )
