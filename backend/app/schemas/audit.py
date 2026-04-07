from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuditLogOut(BaseModel):
    log_id: int
    actor_user_id: int
    action: str
    entity_name: str
    entity_id: int | None
    ip_address: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
