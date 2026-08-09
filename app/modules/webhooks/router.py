from typing import Optional
from fastapi import APIRouter, Depends, Header, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.modules.webhooks.schemas import WebhookEventResponse
from app.modules.webhooks.service import WebhookService

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post("/stripe", response_model=WebhookEventResponse, status_code=status.HTTP_200_OK)
async def stripe_webhook_ingress(
    request: Request,
    stripe_signature: Optional[str] = Header(None, alias="stripe-signature"),
    db: AsyncSession = Depends(get_db),
):
    payload_bytes = await request.body()
    service = WebhookService(db)
    event_dict = service.verify_and_construct_stripe_event(payload_bytes, stripe_signature)
    webhook_event = await service.process_stripe_event(event_dict)
    return webhook_event
