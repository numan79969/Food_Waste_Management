from pydantic import BaseModel, Field


class VerifyUserRequest(BaseModel):
    approve: bool


class UpdateUserStatusRequest(BaseModel):
    status: str = Field(pattern="^(Active|Inactive)$")


class AnalyticsOut(BaseModel):
    users_total: int
    donors_verified: int
    receivers_verified: int
    volunteers_total: int
    listings_total: int
    listings_open: int
    listings_allocated: int
    listings_picked: int
    requests_total: int
    requests_pending: int
    requests_approved: int
    deliveries_delivered: int
    deliveries_failed: int
    total_qty_rescued: int
