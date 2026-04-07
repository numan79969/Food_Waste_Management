from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    notification_id: int
    user_id: int
    title: str
    message: str
    channel: str
    is_read: bool
    sent_at: datetime

    model_config = ConfigDict(from_attributes=True)
