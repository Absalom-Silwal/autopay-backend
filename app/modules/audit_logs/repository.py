import uuid
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.pagination import PaginationParams
from app.modules.audit_logs.models import AuditLog


class AuditLogRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def log_action(
        self,
        organization_id: uuid.UUID,
        action: str,
        entity_type: str,
        entity_id: str,
        user_id: Optional[uuid.UUID] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        log_entry = AuditLog(
            organization_id=organization_id,
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            metadata_json=metadata,
        )
        self.session.add(log_entry)
        await self.session.flush()
        return log_entry

    async def list_paginated(
        self, organization_id: uuid.UUID, params: PaginationParams
    ) -> Tuple[List[AuditLog], int]:
        query = select(AuditLog).where(AuditLog.organization_id == organization_id)
        count_query = select(func.count()).select_from(query.subquery())
        
        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        stmt = query.order_by(AuditLog.created_at.desc()).offset(params.offset).limit(params.page_size)
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total
