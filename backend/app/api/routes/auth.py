from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_active_user
from app.core.security import create_access_token, get_password_hash, verify_password
from app.db.session import get_db
from app.models.entities import DonorProfile, ReceiverProfile, Role, User, VolunteerProfile
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserOut
from app.services.activity import create_notification, log_action

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    payload.email = str(payload.email).strip().lower()
    payload.phone = payload.phone.strip()
    payload.organization_name = _clean_optional(payload.organization_name)
    payload.donor_type = _clean_optional(payload.donor_type)
    payload.address = _clean_optional(payload.address)
    payload.registration_no = _clean_optional(payload.registration_no)
    payload.vehicle_type = _clean_optional(payload.vehicle_type)
    payload.license_no = _clean_optional(payload.license_no)
    payload.service_area = _clean_optional(payload.service_area)

    role = db.query(Role).filter(Role.role_name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")

    existing_email = db.query(User).filter(func.lower(User.email) == payload.email).first()
    if existing_email:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    existing_phone = db.query(User).filter(User.phone == payload.phone).first()
    if existing_phone:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Phone already registered")

    if payload.role_name == "donor" and (not payload.address or not payload.donor_type):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Donor registration requires address and donor_type",
        )
    if payload.role_name == "receiver" and (
        not payload.organization_name or not payload.capacity_people or not payload.address
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Receiver registration requires organization_name, capacity_people, and address",
        )
    if payload.role_name == "receiver" and payload.registration_no:
        existing_registration_no = (
            db.query(ReceiverProfile)
            .filter(ReceiverProfile.registration_no == payload.registration_no)
            .first()
        )
        if existing_registration_no:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Registration number already registered",
            )
    if payload.role_name == "volunteer" and not payload.vehicle_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Volunteer registration requires vehicle_type",
        )

    user = User(
        role_id=role.role_id,
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        password_hash=get_password_hash(payload.password),
        status="Pending Verification" if payload.role_name in {"donor", "receiver"} else "Active",
    )
    db.add(user)
    db.flush()

    if payload.role_name == "donor":
        db.add(
            DonorProfile(
                donor_id=user.user_id,
                organization_name=payload.organization_name,
                donor_type=payload.donor_type,
                address=payload.address,
                is_verified=False,
            )
        )
    elif payload.role_name == "receiver":
        db.add(
            ReceiverProfile(
                receiver_id=user.user_id,
                organization_name=payload.organization_name,
                registration_no=payload.registration_no,
                capacity_people=payload.capacity_people,
                address=payload.address,
                is_verified=False,
            )
        )
    elif payload.role_name == "volunteer":
        db.add(
            VolunteerProfile(
                volunteer_id=user.user_id,
                vehicle_type=payload.vehicle_type,
                license_no=payload.license_no,
                is_available=True,
                service_area=payload.service_area,
            )
        )

    create_notification(
        db,
        user_id=user.user_id,
        title="Registration successful",
        message="Your account has been created. Admin verification may be required before full access.",
    )
    log_action(
        db,
        actor_user_id=user.user_id,
        action="User registered",
        entity_name="users",
        entity_id=user.user_id,
    )
    db.commit()

    user = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.donor_profile),
            joinedload(User.receiver_profile),
            joinedload(User.volunteer_profile),
        )
        .filter(User.user_id == user.user_id)
        .first()
    )
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).options(joinedload(User.role)).filter(func.lower(User.email) == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if user.status == "Inactive":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")

    access_token = create_access_token(subject=user.user_id, role=user.role.role_name)
    return TokenResponse(
        access_token=access_token,
        role=user.role.role_name,
        user_id=user.user_id,
        full_name=user.full_name,
    )


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_active_user)):
    return current_user
