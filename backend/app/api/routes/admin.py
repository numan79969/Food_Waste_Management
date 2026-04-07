from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import (
    AuditLog,
    Delivery,
    DonorProfile,
    FoodListing,
    PickupAssignment,
    PickupRequest,
    ReceiverProfile,
    Role,
    User,
    VolunteerProfile,
)
from app.schemas.admin import AnalyticsOut, UpdateUserStatusRequest, VerifyUserRequest
from app.schemas.assignment import AssignmentCreate, AssignmentOut
from app.schemas.audit import AuditLogOut
from app.schemas.request import PickupRequestOut
from app.schemas.user import UserOut
from app.services.activity import create_notifications, log_action

router = APIRouter(prefix="/admin", tags=["Admin"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@router.get("/pending-verifications", response_model=list[UserOut])
def pending_verifications(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.donor_profile),
            joinedload(User.receiver_profile),
            joinedload(User.volunteer_profile),
        )
        .join(Role, User.role_id == Role.role_id)
        .filter(Role.role_name.in_(["donor", "receiver"]), User.status == "Pending Verification")
        .all()
    )


@router.post("/verify/{user_id}", response_model=UserOut)
def verify_user(
    user_id: int,
    payload: VerifyUserRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.donor_profile),
            joinedload(User.receiver_profile),
            joinedload(User.volunteer_profile),
        )
        .filter(User.user_id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.role.role_name not in {"donor", "receiver"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only donor/receiver users can be verified")

    if payload.approve:
        user.status = "Active"
        if user.role.role_name == "donor" and user.donor_profile:
            user.donor_profile.is_verified = True
        if user.role.role_name == "receiver" and user.receiver_profile:
            user.receiver_profile.is_verified = True

        create_notifications(
            db,
            user_ids=[user.user_id],
            title="Account approved",
            message="Your account has been verified by admin.",
        )
    else:
        user.status = "Inactive"
        if user.role.role_name == "donor" and user.donor_profile:
            user.donor_profile.is_verified = False
        if user.role.role_name == "receiver" and user.receiver_profile:
            user.receiver_profile.is_verified = False

        create_notifications(
            db,
            user_ids=[user.user_id],
            title="Account rejected",
            message="Your account verification was rejected by admin.",
        )

    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="User verification decision",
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
        .filter(User.user_id == user_id)
        .first()
    )
    return user


@router.get("/volunteers", response_model=list[UserOut])
def list_volunteers(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.volunteer_profile),
        )
        .join(Role, User.role_id == Role.role_id)
        .filter(Role.role_name == "volunteer")
        .all()
    )


@router.get("/approved-requests", response_model=list[PickupRequestOut])
def approved_requests_without_assignment(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return (
        db.query(PickupRequest)
        .outerjoin(PickupAssignment, PickupAssignment.request_id == PickupRequest.request_id)
        .filter(PickupRequest.request_status == "Approved", PickupAssignment.assignment_id.is_(None))
        .all()
    )


@router.post("/assignments", response_model=AssignmentOut, status_code=status.HTTP_201_CREATED)
def create_assignment(
    payload: AssignmentCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    request = (
        db.query(PickupRequest)
        .options(joinedload(PickupRequest.listing))
        .filter(PickupRequest.request_id == payload.request_id)
        .first()
    )
    if not request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")
    if request.request_status != "Approved":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Request must be approved before assignment")

    existing_assignment = db.query(PickupAssignment).filter(PickupAssignment.request_id == payload.request_id).first()
    if existing_assignment:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Assignment already exists for this request")

    volunteer = (
        db.query(User)
        .options(joinedload(User.volunteer_profile), joinedload(User.role))
        .filter(User.user_id == payload.volunteer_id)
        .first()
    )
    if not volunteer or volunteer.role.role_name != "volunteer" or not volunteer.volunteer_profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Volunteer not found")
    if volunteer.status != "Active":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Volunteer account is not active")
    if not volunteer.volunteer_profile.is_available:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Volunteer is not available")

    assignment = PickupAssignment(
        request_id=request.request_id,
        volunteer_id=volunteer.user_id,
        assignment_status="Assigned",
    )
    db.add(assignment)
    db.flush()

    db.add(Delivery(assignment_id=assignment.assignment_id, delivery_status="InTransit"))
    volunteer.volunteer_profile.is_available = False
    request.listing.listing_status = "Allocated"

    # Gather address info for rich notifications
    donor_profile = (
        db.query(DonorProfile).filter(DonorProfile.donor_id == request.listing.donor_id).first()
    )
    receiver_profile = (
        db.query(ReceiverProfile).filter(ReceiverProfile.receiver_id == request.receiver_id).first()
    )
    donor_addr = donor_profile.address if donor_profile else "N/A"
    receiver_addr = receiver_profile.address if receiver_profile else "N/A"
    food_title = request.listing.food_title

    create_notifications(
        db,
        user_ids=[volunteer.user_id],
        title="New pickup assignment",
        message=(
            f"Pick up '{food_title}' from donor at: {donor_addr}. "
            f"Deliver to receiver at: {receiver_addr}."
        ),
    )
    create_notifications(
        db,
        user_ids=[request.listing.donor_id],
        title="Volunteer assigned for pickup",
        message=(
            f"A volunteer has been assigned to pick up '{food_title}' from your location ({donor_addr}). "
            f"Please keep the food ready."
        ),
    )
    create_notifications(
        db,
        user_ids=[request.receiver_id],
        title="Volunteer assigned for delivery",
        message=(
            f"A volunteer has been assigned to deliver '{food_title}' to your location ({receiver_addr}). "
            f"Pickup is from: {donor_addr}."
        ),
    )

    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="Volunteer assigned",
        entity_name="pickup_assignments",
        entity_id=assignment.assignment_id,
    )

    db.commit()
    db.refresh(assignment)
    return assignment


@router.post("/sweep-expired")
def sweep_expired_listings(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    now = utc_now()
    updated = (
        db.query(FoodListing)
        .filter(
            FoodListing.expiry_time < now,
            FoodListing.listing_status.in_(["Open", "Allocated"]),
        )
        .update({FoodListing.listing_status: "Expired"}, synchronize_session=False)
    )
    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="Expired listing sweep",
        entity_name="food_listings",
        entity_id=None,
    )
    db.commit()
    return {"message": "Sweep completed", "updated": updated}


@router.get("/analytics", response_model=AnalyticsOut)
def analytics(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    users_total = db.query(func.count(User.user_id)).scalar() or 0
    donors_verified = db.query(func.count(DonorProfile.donor_id)).filter(DonorProfile.is_verified.is_(True)).scalar() or 0
    receivers_verified = (
        db.query(func.count(ReceiverProfile.receiver_id)).filter(ReceiverProfile.is_verified.is_(True)).scalar() or 0
    )
    volunteers_total = db.query(func.count(VolunteerProfile.volunteer_id)).scalar() or 0

    listings_total = db.query(func.count(FoodListing.listing_id)).scalar() or 0
    listings_open = db.query(func.count(FoodListing.listing_id)).filter(FoodListing.listing_status == "Open").scalar() or 0
    listings_allocated = (
        db.query(func.count(FoodListing.listing_id)).filter(FoodListing.listing_status == "Allocated").scalar() or 0
    )
    listings_picked = db.query(func.count(FoodListing.listing_id)).filter(FoodListing.listing_status == "Picked").scalar() or 0

    requests_total = db.query(func.count(PickupRequest.request_id)).scalar() or 0
    requests_pending = (
        db.query(func.count(PickupRequest.request_id)).filter(PickupRequest.request_status == "Pending").scalar() or 0
    )
    requests_approved = (
        db.query(func.count(PickupRequest.request_id)).filter(PickupRequest.request_status == "Approved").scalar() or 0
    )

    deliveries_delivered = db.query(func.count(Delivery.delivery_id)).filter(Delivery.delivery_status == "Delivered").scalar() or 0
    deliveries_failed = db.query(func.count(Delivery.delivery_id)).filter(Delivery.delivery_status == "Failed").scalar() or 0

    total_qty_rescued = (
        db.query(func.coalesce(func.sum(PickupRequest.requested_qty), 0))
        .join(PickupAssignment, PickupAssignment.request_id == PickupRequest.request_id)
        .join(Delivery, Delivery.assignment_id == PickupAssignment.assignment_id)
        .filter(Delivery.delivery_status == "Delivered")
        .scalar()
        or 0
    )

    return AnalyticsOut(
        users_total=users_total,
        donors_verified=donors_verified,
        receivers_verified=receivers_verified,
        volunteers_total=volunteers_total,
        listings_total=listings_total,
        listings_open=listings_open,
        listings_allocated=listings_allocated,
        listings_picked=listings_picked,
        requests_total=requests_total,
        requests_pending=requests_pending,
        requests_approved=requests_approved,
        deliveries_delivered=deliveries_delivered,
        deliveries_failed=deliveries_failed,
        total_qty_rescued=total_qty_rescued,
    )


@router.get("/audit-logs", response_model=list[AuditLogOut])
def audit_logs(
    limit: int = 100,
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    limit = max(1, min(limit, 500))
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()


@router.get("/users", response_model=list[UserOut])
def list_all_users(
    role: str | None = None,
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    q = (
        db.query(User)
        .options(
            joinedload(User.role),
            joinedload(User.donor_profile),
            joinedload(User.receiver_profile),
            joinedload(User.volunteer_profile),
        )
    )
    if role:
        q = q.join(Role, User.role_id == Role.role_id).filter(Role.role_name == role)
    return q.order_by(User.user_id.asc()).all()


@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: int,
    payload: UpdateUserStatusRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.user_id == current_user.user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot change your own status")

    user.status = payload.status
    create_notifications(
        db,
        user_ids=[user.user_id],
        title="Account status changed",
        message=f"Your account status has been updated to {payload.status} by admin.",
    )
    log_action(
        db,
        actor_user_id=current_user.user_id,
        action=f"User status set to {payload.status}",
        entity_name="users",
        entity_id=user.user_id,
    )
    db.commit()
    return {"message": f"User {user_id} status updated to {payload.status}"}
