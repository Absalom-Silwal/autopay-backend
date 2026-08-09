from typing import List
from pydantic import BaseModel, EmailStr, Field
from app.modules.organizations.schemas import OrganizationMembershipResponse
from app.modules.users.schemas import UserResponse


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str = Field(..., min_length=2)
    organization_name: str = Field(..., min_length=2, description="Initial organization name")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthMeResponse(BaseModel):
    user: UserResponse
    organizations: List[OrganizationMembershipResponse]
