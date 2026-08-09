import uuid
from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginatedResponse, PaginationParams
from app.core.dependencies import get_current_user, get_tenant_membership
from app.database.session import get_db
from app.modules.audit_logs.schemas import AuditLogResponse
from app.modules.audit_logs.service import AuditLogService
from app.modules.users.models import User

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=PaginatedResponse[AuditLogResponse])
async def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    x_organization_id: uuid.UUID = Header(..., alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_tenant_membership(organization_id=x_organization_id, current_user=current_user, db=db)
    params = PaginationParams(page=page, page_size=page_size)
    service = AuditLogService(db)
    items, total = await service.list_audit_logs(organization_id=x_organization_id, params=params)
    return PaginatedResponse.create(items=items, total=total, params=params)
