import uuid
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginationParams
from app.modules.audit_logs.models import AuditLog
from app.modules.audit_logs.repository import AuditLogRepository


class AuditLogService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.audit_repo = AuditLogRepository(session)

    async def record_action(
        self,
        organization_id: uuid.UUID,
        action: str,
        entity_type: str,
        entity_id: str,
        user_id: Optional[uuid.UUID] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        return await self.audit_repo.log_action(
            organization_id=organization_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            user_id=user_id,
            metadata=metadata,
        )

    async def list_audit_logs(
        self, organization_id: uuid.UUID, params: PaginationParams
    ) -> Tuple[List[AuditLog], int]:
        return await self.audit_repo.list_paginated(organization_id, params)
