from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(min_length=6, max_length=20)
    password: str = Field(min_length=8, max_length=128)
    role_name: str = Field(pattern="^(donor|receiver|volunteer)$")

    organization_name: str | None = Field(default=None, max_length=150)
    donor_type: str | None = Field(default=None, max_length=40)
    address: str | None = Field(default=None, max_length=255)

    registration_no: str | None = Field(default=None, max_length=80)
    capacity_people: int | None = Field(default=None, ge=1)

    vehicle_type: str | None = Field(default=None, max_length=30)
    license_no: str | None = Field(default=None, max_length=50)
    service_area: str | None = Field(default=None, max_length=120)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user_id: int
    full_name: str
