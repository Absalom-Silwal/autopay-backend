from datetime import datetime, timezone
from typing import Any, Dict, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.webhooks.models import WebhookEvent


class WebhookRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_provider_event_id(
        self, provider: str, provider_event_id: str
    ) -> Optional[WebhookEvent]:
        stmt = select(WebhookEvent).where(
            WebhookEvent.provider == provider,
            WebhookEvent.provider_event_id == provider_event_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self, provider: str, provider_event_id: str, event_type: str, payload: Dict[str, Any]
    ) -> WebhookEvent:
        event = WebhookEvent(
            provider=provider,
            provider_event_id=provider_event_id,
            event_type=event_type,
            payload=payload,
            processed=False,
        )
        self.session.add(event)
        await self.session.flush()
        return event

    async def mark_processed(self, event: WebhookEvent) -> WebhookEvent:
        event.processed = True
        event.processed_at = datetime.now(timezone.utc)
        await self.session.flush()
        return event
