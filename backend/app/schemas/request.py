from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PickupRequestCreate(BaseModel):
    listing_id: int
    requested_qty: int = Field(ge=1)


class PickupRequestOut(BaseModel):
    request_id: int
    listing_id: int
    receiver_id: int
    requested_qty: int
    request_status: str
    requested_at: datetime
    delivery_status: str | None = None

    model_config = ConfigDict(from_attributes=True)


class FeedbackCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comments: str | None = Field(default=None, max_length=255)


class ReceiptConfirm(BaseModel):
    comments: str | None = Field(default=None, max_length=255)
