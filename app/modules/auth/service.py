import uuid
from typing import Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, UnauthorizedException
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.modules.auth.schemas import LoginRequest, RegisterRequest
from app.modules.organizations.schemas import OrganizationCreate
from app.modules.organizations.service import OrganizationService
from app.modules.users.models import User
from app.modules.users.repository import UserRepository


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)
        self.org_service = OrganizationService(session)

    async def register(self, data: RegisterRequest) -> Tuple[User, str, str]:
        existing_user = await self.user_repo.get_by_email(data.email)
        if existing_user:
            raise ConflictException("User with this email already exists", code="EMAIL_EXISTS")

        hashed_pwd = hash_password(data.password)
        user = await self.user_repo.create(
            email=data.email,
            password_hash=hashed_pwd,
            full_name=data.full_name,
        )

        # Create default organization with user as OWNER
        org_data = OrganizationCreate(name=data.organization_name)
        await self.org_service.create_organization(user_id=user.id, data=org_data)

        access_token = create_access_token(subject=str(user.id))
        refresh_token = create_refresh_token(subject=str(user.id))
        return user, access_token, refresh_token

    async def login(self, data: LoginRequest) -> Tuple[User, str, str]:
        user = await self.user_repo.get_by_email(data.email)
        if not user or not verify_password(data.password, user.password_hash):
            raise UnauthorizedException("Invalid email or password", code="INVALID_CREDENTIALS")

        if not user.is_active:
            raise UnauthorizedException("Account is disabled", code="ACCOUNT_DISABLED")

        access_token = create_access_token(subject=str(user.id))
        refresh_token = create_refresh_token(subject=str(user.id))
        return user, access_token, refresh_token

    async def refresh_tokens(self, refresh_token_str: str) -> Tuple[str, str]:
        try:
            payload = decode_token(refresh_token_str)
            if payload.get("type") != "refresh":
                raise UnauthorizedException("Invalid token type")
            user_id_str: str = payload.get("sub")
            user_id = uuid.UUID(user_id_str)
        except Exception:
            raise UnauthorizedException("Invalid or expired refresh token")

        user = await self.user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise UnauthorizedException("User not found or inactive")

        new_access_token = create_access_token(subject=str(user.id))
        new_refresh_token = create_refresh_token(subject=str(user.id))
        return new_access_token, new_refresh_token
