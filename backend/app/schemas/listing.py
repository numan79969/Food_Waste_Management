from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ListingCreate(BaseModel):
    category_id: int
    food_title: str = Field(min_length=2, max_length=150)
    quantity: int = Field(ge=1)
    quantity_unit: str = Field(min_length=1, max_length=20)
    prepared_time: datetime | None = None
    expiry_time: datetime
    pickup_window_start: datetime
    pickup_window_end: datetime


class ListingOut(BaseModel):
    listing_id: int
    donor_id: int
    category_id: int
    food_title: str
    quantity: int
    quantity_unit: str
    prepared_time: datetime | None
    expiry_time: datetime
    pickup_window_start: datetime
    pickup_window_end: datetime
    listing_status: str
    donor_name: str | None = None
    category_name: str | None = None
    donor_address: str | None = None

    model_config = ConfigDict(from_attributes=True)


class ListingRequestDecision(BaseModel):
    decision: str = Field(pattern="^(Approved|Rejected)$")


class MatchCandidateOut(BaseModel):
    request_id: int
    receiver_id: int
    receiver_name: str
    receiver_org: str
    requested_qty: int
    requested_at: datetime
    proximity_score: int
    urgency_hours_left: float

    model_config = ConfigDict(from_attributes=True)
