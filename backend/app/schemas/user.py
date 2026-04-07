from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RoleOut(BaseModel):
    role_id: int
    role_name: str

    model_config = ConfigDict(from_attributes=True)


class DonorProfileOut(BaseModel):
    donor_id: int
    organization_name: str | None
    donor_type: str
    address: str
    is_verified: bool

    model_config = ConfigDict(from_attributes=True)


class ReceiverProfileOut(BaseModel):
    receiver_id: int
    organization_name: str
    registration_no: str | None
    capacity_people: int
    address: str
    is_verified: bool

    model_config = ConfigDict(from_attributes=True)


class VolunteerProfileOut(BaseModel):
    volunteer_id: int
    vehicle_type: str
    license_no: str | None
    is_available: bool
    service_area: str | None

    model_config = ConfigDict(from_attributes=True)


class UserOut(BaseModel):
    user_id: int
    full_name: str
    email: str
    phone: str
    status: str
    created_at: datetime
    role: RoleOut

    donor_profile: DonorProfileOut | None = None
    receiver_profile: ReceiverProfileOut | None = None
    volunteer_profile: VolunteerProfileOut | None = None

    model_config = ConfigDict(from_attributes=True)
