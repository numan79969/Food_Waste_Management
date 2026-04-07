from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import Feedback, FoodListing, PickupAssignment, PickupRequest, User
from app.schemas.request import FeedbackCreate, PickupRequestCreate, PickupRequestOut, ReceiptConfirm
from app.services.activity import create_notification, create_notifications, log_action

router = APIRouter(prefix="/requests", tags=["Pickup Requests"])


def _ensure_verified_receiver(user: User) -> None:
    if not user.receiver_profile:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Receiver profile not found")
    if not user.receiver_profile.is_verified or user.status != "Active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Receiver account must be active and verified",
        )


@router.post("", response_model=PickupRequestOut, status_code=status.HTTP_201_CREATED)
def create_pickup_request(
    payload: PickupRequestCreate,
    current_user: User = Depends(require_roles("receiver")),
    db: Session = Depends(get_db),
):
    _ensure_verified_receiver(current_user)

    listing = db.query(FoodListing).filter(FoodListing.listing_id == payload.listing_id).first()
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
    if listing.listing_status != "Open":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Listing is not open")
    if payload.requested_qty > listing.quantity:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Requested quantity exceeds listing quantity")

    existing = (
        db.query(PickupRequest)
        .filter(
            PickupRequest.listing_id == payload.listing_id,
            PickupRequest.receiver_id == current_user.user_id,
            PickupRequest.request_status.in_(["Pending", "Approved"]),
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You already have an active request")

    request = PickupRequest(
        listing_id=payload.listing_id,
        receiver_id=current_user.user_id,
        requested_qty=payload.requested_qty,
        request_status="Pending",
    )
    db.add(request)
    db.flush()

    create_notification(
        db,
        user_id=listing.donor_id,
        title="New pickup request",
        message=f"A receiver requested listing #{listing.listing_id}.",
    )
    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="Pickup request created",
        entity_name="pickup_requests",
        entity_id=request.request_id,
    )

    db.commit()
    db.refresh(request)
    return request


@router.get("/mine", response_model=list[PickupRequestOut])
def my_requests(
    current_user: User = Depends(require_roles("receiver")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(PickupRequest)
        .options(
            joinedload(PickupRequest.assignment).joinedload(PickupAssignment.delivery)
        )
        .filter(PickupRequest.receiver_id == current_user.user_id)
        .order_by(PickupRequest.request_id.desc())
        .all()
    )
    results = []
    for r in rows:
        data = PickupRequestOut.model_validate(r).model_dump()
        if r.assignment and r.assignment.delivery:
            data["delivery_status"] = r.assignment.delivery.delivery_status
        results.append(data)
    return results


@router.patch("/{request_id}/cancel", response_model=PickupRequestOut)
def cancel_request(
    request_id: int,
    current_user: User = Depends(require_roles("receiver")),
    db: Session = Depends(get_db),
):
    request = db.query(PickupRequest).filter(PickupRequest.request_id == request_id).first()
    if not request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    if request.receiver_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    if request.request_status != "Pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending requests can be cancelled")

    request.request_status = "Cancelled"
    listing = db.query(FoodListing).filter(FoodListing.listing_id == request.listing_id).first()
    if listing:
        create_notification(
            db,
            user_id=listing.donor_id,
            title="Pickup request cancelled",
            message=f"Receiver cancelled request #{request.request_id}.",
        )

    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="Pickup request cancelled",
        entity_name="pickup_requests",
        entity_id=request.request_id,
    )
    db.commit()
    db.refresh(request)
    return request


@router.post("/{request_id}/confirm-receipt")
def confirm_receipt(
    request_id: int,
    payload: ReceiptConfirm,
    current_user: User = Depends(require_roles("receiver")),
    db: Session = Depends(get_db),
):
    request = (
        db.query(PickupRequest)
        .options(
            joinedload(PickupRequest.assignment).joinedload(PickupAssignment.delivery),
            joinedload(PickupRequest.listing),
        )
        .filter(PickupRequest.request_id == request_id)
        .first()
    )
    if not request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    if request.receiver_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    if not request.assignment or not request.assignment.delivery:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Delivery not found for this request")
    if request.assignment.delivery.delivery_status != "Delivered":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Delivery is not marked delivered yet")

    request.request_status = "Completed"

    create_notifications(
        db,
        user_ids=[request.listing.donor_id, request.assignment.volunteer_id],
        title="Receiver confirmation",
        message=f"Receiver confirmed receipt for request #{request.request_id}.",
    )

    if payload.comments:
        create_notification(
            db,
            user_id=request.listing.donor_id,
            title="Receiver note",
            message=f"Receiver note for request #{request.request_id}: {payload.comments}",
        )

    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="Delivery receipt confirmed",
        entity_name="pickup_requests",
        entity_id=request.request_id,
    )
    db.commit()
    return {"message": "Receipt confirmed"}


@router.post("/{request_id}/feedback")
def submit_feedback(
    request_id: int,
    payload: FeedbackCreate,
    current_user: User = Depends(require_roles("receiver")),
    db: Session = Depends(get_db),
):
    request = (
        db.query(PickupRequest)
        .options(joinedload(PickupRequest.assignment).joinedload(PickupAssignment.delivery))
        .filter(PickupRequest.request_id == request_id)
        .first()
    )
    if not request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    if request.receiver_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    if not request.assignment or not request.assignment.delivery:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No delivery record found")
    if request.assignment.delivery.delivery_status != "Delivered":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Feedback allowed only after delivery")

    existing_feedback = db.query(Feedback).filter(Feedback.request_id == request_id).first()
    if existing_feedback:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Feedback already submitted")

    feedback = Feedback(request_id=request_id, rating=payload.rating, comments=payload.comments)
    db.add(feedback)

    create_notification(
        db,
        user_id=request.assignment.volunteer_id,
        title="New feedback received",
        message=f"Feedback submitted for request #{request.request_id}. Rating: {payload.rating}/5",
    )
    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="Feedback submitted",
        entity_name="feedback",
        entity_id=request.request_id,
    )

    db.commit()
    return {"message": "Feedback submitted successfully"}
