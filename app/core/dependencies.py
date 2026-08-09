import uuid
from typing import Optional
from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import decode_token
from app.database.session import get_db
from app.modules.organizations.models import OrganizationMembership
from app.modules.organizations.repository import OrganizationRepository
from app.modules.users.models import User
from app.modules.users.repository import UserRepository

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    token = credentials.credentials
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise UnauthorizedException("Invalid token type")
        user_id_str: str = payload.get("sub")
        if not user_id_str:
            raise UnauthorizedException("Token missing subject claim")
        user_id = uuid.UUID(user_id_str)
    except Exception:
        raise UnauthorizedException("Could not validate credentials")

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    if not user or not user.is_active:
        raise UnauthorizedException("User not found or inactive")
    return user


async def get_tenant_membership(
    organization_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> OrganizationMembership:
    """Verifies user membership in the specified organization to enforce tenant isolation."""
    org_repo = OrganizationRepository(db)
    membership = await org_repo.get_membership(org_id=organization_id, user_id=current_user.id)
    if not membership:
        raise ForbiddenException("User does not have access to this organization")
    return membership
