from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import DonorProfile, FoodCategory, FoodListing, PickupRequest, ReceiverProfile, User
from app.schemas.listing import ListingCreate, ListingOut, ListingRequestDecision, MatchCandidateOut
from app.schemas.request import PickupRequestOut
from app.services.activity import create_notification, log_action

router = APIRouter(prefix="/listings", tags=["Listings"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _get_city(address: str | None) -> str:
    if not address:
        return ""
    parts = [part.strip().lower() for part in address.split(",") if part.strip()]
    return parts[-1] if parts else ""


def _ensure_verified_donor(user: User) -> None:
    if not user.donor_profile:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Donor profile not found")
    if not user.donor_profile.is_verified or user.status != "Active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Donor account must be active and verified",
        )


@router.post("", response_model=ListingOut, status_code=status.HTTP_201_CREATED)
def create_listing(
    payload: ListingCreate,
    current_user: User = Depends(require_roles("donor")),
    db: Session = Depends(get_db),
):
    _ensure_verified_donor(current_user)

    now = utc_now()
    if payload.expiry_time <= now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Expiry time must be in the future")
    if payload.pickup_window_start >= payload.pickup_window_end:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="pickup_window_start must be earlier than pickup_window_end",
        )
    if payload.pickup_window_end > payload.expiry_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="pickup_window_end cannot be later than expiry_time",
        )

    category = (
        db.query(FoodCategory)
        .filter(FoodCategory.category_id == payload.category_id, FoodCategory.is_active.is_(True))
        .first()
    )
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active category not found")

    listing = FoodListing(
        donor_id=current_user.user_id,
        category_id=payload.category_id,
        food_title=payload.food_title,
        quantity=payload.quantity,
        quantity_unit=payload.quantity_unit,
        prepared_time=payload.prepared_time,
        expiry_time=payload.expiry_time,
        pickup_window_start=payload.pickup_window_start,
        pickup_window_end=payload.pickup_window_end,
        listing_status="Open",
    )
    db.add(listing)
    db.flush()

    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="Food listing created",
        entity_name="food_listings",
        entity_id=listing.listing_id,
    )
    create_notification(
        db,
        user_id=current_user.user_id,
        title="Listing published",
        message=f"Your listing '{listing.food_title}' is now open for receiver requests.",
    )
    db.commit()
    db.refresh(listing)
    return listing


@router.get("/open", response_model=list[ListingOut])
def list_open_listings(
    category_id: int | None = None,
    q: str | None = None,
    _: User = Depends(require_roles("receiver", "admin", "donor", "volunteer")),
    db: Session = Depends(get_db),
):
    now = utc_now()
    db.query(FoodListing).filter(
        FoodListing.listing_status == "Open",
        FoodListing.expiry_time <= now,
    ).update({FoodListing.listing_status: "Expired"}, synchronize_session=False)
    db.commit()

    query = (
        db.query(FoodListing)
        .options(
            joinedload(FoodListing.donor).joinedload(DonorProfile.user),
            joinedload(FoodListing.category),
        )
        .filter(
            FoodListing.listing_status == "Open",
            FoodListing.expiry_time > now,
        )
    )
    if category_id:
        query = query.filter(FoodListing.category_id == category_id)
    if q:
        query = query.filter(FoodListing.food_title.ilike(f"%{q}%"))

    rows = query.order_by(FoodListing.expiry_time.asc()).all()
    results = []
    for listing in rows:
        data = ListingOut.model_validate(listing).model_dump()
        data["donor_name"] = listing.donor.user.full_name if listing.donor and listing.donor.user else None
        data["category_name"] = listing.category.category_name if listing.category else None
        data["donor_address"] = listing.donor.address if listing.donor else None
        results.append(data)
    return results


@router.get("/mine", response_model=list[ListingOut])
def my_listings(
    current_user: User = Depends(require_roles("donor")),
    db: Session = Depends(get_db),
):
    return (
        db.query(FoodListing)
        .filter(FoodListing.donor_id == current_user.user_id)
        .order_by(FoodListing.listing_id.desc())
        .all()
    )


@router.patch("/{listing_id}/cancel", response_model=ListingOut)
def cancel_listing(
    listing_id: int,
    current_user: User = Depends(require_roles("donor")),
    db: Session = Depends(get_db),
):
    listing = db.query(FoodListing).filter(FoodListing.listing_id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
    if listing.donor_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot cancel this listing")
    if listing.listing_status in {"Picked", "Cancelled", "Expired"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Listing cannot be cancelled")

    listing.listing_status = "Cancelled"
    requests = db.query(PickupRequest).filter(PickupRequest.listing_id == listing_id).all()
    for req in requests:
        if req.request_status in {"Pending", "Approved"}:
            req.request_status = "Cancelled"
            create_notification(
                db,
                user_id=req.receiver_id,
                title="Request cancelled",
                message=f"A donor cancelled listing #{listing.listing_id}.",
            )

    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="Listing cancelled",
        entity_name="food_listings",
        entity_id=listing.listing_id,
    )
    db.commit()
    db.refresh(listing)
    return listing


@router.get("/{listing_id}/requests", response_model=list[PickupRequestOut])
def listing_requests(
    listing_id: int,
    current_user: User = Depends(require_roles("donor", "admin")),
    db: Session = Depends(get_db),
):
    listing = db.query(FoodListing).filter(FoodListing.listing_id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
    if current_user.role.role_name == "donor" and listing.donor_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return (
        db.query(PickupRequest)
        .filter(PickupRequest.listing_id == listing_id)
        .order_by(PickupRequest.requested_at.asc())
        .all()
    )


@router.post("/{listing_id}/requests/{request_id}/decision", response_model=PickupRequestOut)
def decide_request(
    listing_id: int,
    request_id: int,
    payload: ListingRequestDecision,
    current_user: User = Depends(require_roles("donor")),
    db: Session = Depends(get_db),
):
    listing = db.query(FoodListing).filter(FoodListing.listing_id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
    if listing.donor_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot modify this listing")

    request = db.query(PickupRequest).filter(PickupRequest.request_id == request_id).first()
    if not request or request.listing_id != listing_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    if request.request_status != "Pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Request is not pending")

    if payload.decision == "Approved":
        if listing.listing_status != "Open":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Listing is no longer open for approval",
            )

        request.request_status = "Approved"
        listing.listing_status = "Allocated"

        others = (
            db.query(PickupRequest)
            .filter(
                PickupRequest.listing_id == listing_id,
                PickupRequest.request_id != request.request_id,
                PickupRequest.request_status == "Pending",
            )
            .all()
        )
        for other in others:
            other.request_status = "Rejected"
            create_notification(
                db,
                user_id=other.receiver_id,
                title="Request update",
                message=f"Your request #{other.request_id} was not selected for listing #{listing_id}.",
            )

        create_notification(
            db,
            user_id=request.receiver_id,
            title="Request approved",
            message=f"Your request #{request.request_id} has been approved and is awaiting volunteer assignment.",
        )
    else:
        request.request_status = "Rejected"
        create_notification(
            db,
            user_id=request.receiver_id,
            title="Request rejected",
            message=f"Your request #{request.request_id} has been rejected by donor.",
        )

    log_action(
        db,
        actor_user_id=current_user.user_id,
        action=f"Pickup request {payload.decision.lower()}",
        entity_name="pickup_requests",
        entity_id=request.request_id,
    )
    db.commit()
    db.refresh(request)
    return request


@router.get("/{listing_id}/match-candidates", response_model=list[MatchCandidateOut])
def match_candidates(
    listing_id: int,
    current_user: User = Depends(require_roles("donor", "admin")),
    db: Session = Depends(get_db),
):
    listing = (
        db.query(FoodListing)
        .options(joinedload(FoodListing.donor).joinedload(DonorProfile.user, innerjoin=False))
        .filter(FoodListing.listing_id == listing_id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
    if current_user.role.role_name == "donor" and listing.donor_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    requests = (
        db.query(PickupRequest)
        .options(joinedload(PickupRequest.receiver).joinedload(ReceiverProfile.user))
        .filter(
            PickupRequest.listing_id == listing_id,
            PickupRequest.request_status == "Pending",
        )
        .all()
    )

    donor_city = _get_city(listing.donor.address if listing.donor else None)
    now = utc_now()
    urgency_hours = max((listing.expiry_time - now).total_seconds() / 3600, 0.0)

    result = []
    for req in requests:
        receiver_city = _get_city(req.receiver.address if req.receiver else None)
        proximity_score = 1 if donor_city and donor_city == receiver_city else 0
        result.append(
            MatchCandidateOut(
                request_id=req.request_id,
                receiver_id=req.receiver_id,
                receiver_name=req.receiver.user.full_name if req.receiver and req.receiver.user else "Unknown",
                receiver_org=req.receiver.organization_name if req.receiver else "Unknown",
                requested_qty=req.requested_qty,
                requested_at=req.requested_at,
                proximity_score=proximity_score,
                urgency_hours_left=round(urgency_hours, 2),
            )
        )

    result.sort(key=lambda item: (-item.proximity_score, item.urgency_hours_left, -item.requested_qty, item.requested_at))
    return result
