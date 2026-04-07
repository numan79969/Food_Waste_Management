from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AssignmentCreate(BaseModel):
    request_id: int
    volunteer_id: int


class AssignmentStatusUpdate(BaseModel):
    assignment_status: str = Field(pattern="^(Picked|Delivered|Failed)$")
    proof_image_url: str | None = Field(default=None, max_length=255)


class AssignmentOut(BaseModel):
    assignment_id: int
    request_id: int
    volunteer_id: int
    assigned_at: datetime
    assignment_status: str
    food_title: str | None = None
    quantity: int | None = None
    quantity_unit: str | None = None
    donor_name: str | None = None
    donor_address: str | None = None
    donor_phone: str | None = None
    receiver_name: str | None = None
    receiver_address: str | None = None
    receiver_phone: str | None = None

    model_config = ConfigDict(from_attributes=True)


class DeliveryOut(BaseModel):
    delivery_id: int
    assignment_id: int
    pickup_time: datetime | None
    drop_time: datetime | None
    delivery_status: str
    proof_image_url: str | None

    model_config = ConfigDict(from_attributes=True)
