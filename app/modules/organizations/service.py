import re
import uuid
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException
from app.modules.organizations.models import Organization, OrganizationMembership
from app.modules.organizations.repository import OrganizationRepository
from app.modules.organizations.schemas import OrganizationCreate, OrganizationUpdate
from app.modules.users.repository import UserRepository


def generate_slug(name: str) -> str:
    slug = name.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_-]+", "-", slug)
    return slug


class OrganizationService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.org_repo = OrganizationRepository(session)
        self.user_repo = UserRepository(session)

    async def create_organization(
        self, user_id: uuid.UUID, data: OrganizationCreate
    ) -> Organization:
        base_slug = data.slug or generate_slug(data.name)
        slug = base_slug
        counter = 1
        while await self.org_repo.get_by_slug(slug):
            slug = f"{base_slug}-{counter}"
            counter += 1

        org = await self.org_repo.create(name=data.name, slug=slug)
        await self.org_repo.add_member(org_id=org.id, user_id=user_id, role=UserRole.OWNER)
        return org

    async def list_user_organizations(self, user_id: uuid.UUID) -> List[OrganizationMembership]:
        return await self.org_repo.list_for_user(user_id)

    async def get_organization(self, org_id: uuid.UUID, user_id: uuid.UUID) -> Organization:
        membership = await self.org_repo.get_membership(org_id=org_id, user_id=user_id)
        if not membership:
            raise ForbiddenException("You are not a member of this organization")
        
        org = await self.org_repo.get_by_id(org_id)
        if not org:
            raise NotFoundException("Organization not found")
        return org

    async def update_organization(
        self, org_id: uuid.UUID, user_id: uuid.UUID, data: OrganizationUpdate
    ) -> Organization:
        membership = await self.org_repo.get_membership(org_id=org_id, user_id=user_id)
        if not membership or membership.role not in [UserRole.OWNER, UserRole.ADMIN]:
            raise ForbiddenException("Only organization owners or admins can modify settings")

        org = await self.org_repo.get_by_id(org_id)
        if not org:
            raise NotFoundException("Organization not found")

        return await self.org_repo.update(org, name=data.name)

    async def add_member_by_email(
        self, org_id: uuid.UUID, requester_user_id: uuid.UUID, target_email: str, role: UserRole
    ) -> OrganizationMembership:
        membership = await self.org_repo.get_membership(org_id=org_id, user_id=requester_user_id)
        if not membership or membership.role not in [UserRole.OWNER, UserRole.ADMIN]:
            raise ForbiddenException("Only organization owners or admins can add members")

        target_user = await self.user_repo.get_by_email(target_email)
        if not target_user:
            raise NotFoundException("User with specified email does not exist")

        existing_membership = await self.org_repo.get_membership(org_id=org_id, user_id=target_user.id)
        if existing_membership:
            raise ConflictException("User is already a member of this organization")

        return await self.org_repo.add_member(org_id=org_id, user_id=target_user.id, role=role)
