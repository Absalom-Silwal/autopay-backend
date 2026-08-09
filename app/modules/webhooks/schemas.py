import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict


class WebhookEventResponse(BaseModel):
    id: uuid.UUID
    provider: str
    provider_event_id: str
    event_type: str
    processed: bool
    processed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
