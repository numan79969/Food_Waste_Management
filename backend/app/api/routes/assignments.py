from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import (
    Delivery,
    DonorProfile,
    FoodListing,
    PickupAssignment,
    PickupRequest,
    ReceiverProfile,
    User,
)
from app.schemas.assignment import AssignmentOut, AssignmentStatusUpdate, DeliveryOut
from app.services.activity import create_notifications, log_action

router = APIRouter(prefix="/assignments", tags=["Assignments"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@router.get("/mine", response_model=list[AssignmentOut])
def my_assignments(
    current_user: User = Depends(require_roles("volunteer")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(PickupAssignment)
        .options(
            joinedload(PickupAssignment.request)
            .joinedload(PickupRequest.listing)
            .joinedload(FoodListing.donor)
            .joinedload(DonorProfile.user),
            joinedload(PickupAssignment.request)
            .joinedload(PickupRequest.receiver)
            .joinedload(ReceiverProfile.user),
        )
        .filter(PickupAssignment.volunteer_id == current_user.user_id)
        .order_by(PickupAssignment.assignment_id.desc())
        .all()
    )
    results = []
    for a in rows:
        data = AssignmentOut.model_validate(a).model_dump()
        req = a.request
        listing = req.listing if req else None
        donor = listing.donor if listing else None
        receiver = req.receiver if req else None
        data["food_title"] = listing.food_title if listing else None
        data["quantity"] = listing.quantity if listing else None
        data["quantity_unit"] = listing.quantity_unit if listing else None
        data["donor_name"] = donor.user.full_name if donor and donor.user else None
        data["donor_address"] = donor.address if donor else None
        data["donor_phone"] = donor.user.phone if donor and donor.user else None
        data["receiver_name"] = receiver.user.full_name if receiver and receiver.user else None
        data["receiver_address"] = receiver.address if receiver else None
        data["receiver_phone"] = receiver.user.phone if receiver and receiver.user else None
        results.append(data)
    return results


@router.get("/{assignment_id}/delivery", response_model=DeliveryOut)
def get_delivery(
    assignment_id: int,
    current_user: User = Depends(require_roles("volunteer", "admin")),
    db: Session = Depends(get_db),
):
    assignment = (
        db.query(PickupAssignment)
        .options(joinedload(PickupAssignment.delivery))
        .filter(PickupAssignment.assignment_id == assignment_id)
        .first()
    )
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    if current_user.role.role_name == "volunteer" and assignment.volunteer_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    if not assignment.delivery:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Delivery record not found")
    return assignment.delivery


@router.patch("/{assignment_id}/status", response_model=AssignmentOut)
def update_assignment_status(
    assignment_id: int,
    payload: AssignmentStatusUpdate,
    current_user: User = Depends(require_roles("volunteer")),
    db: Session = Depends(get_db),
):
    assignment = (
        db.query(PickupAssignment)
        .options(
            joinedload(PickupAssignment.request).joinedload(PickupRequest.listing),
            joinedload(PickupAssignment.delivery),
            joinedload(PickupAssignment.volunteer),
        )
        .filter(PickupAssignment.assignment_id == assignment_id)
        .first()
    )
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    if assignment.volunteer_id != current_user.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only update your own assignment")

    valid_transitions = {
        "Assigned": {"Picked", "Failed"},
        "Picked": {"Delivered", "Failed"},
        "Delivered": set(),
        "Failed": set(),
    }

    if payload.assignment_status not in valid_transitions.get(assignment.assignment_status, set()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid transition from {assignment.assignment_status} to {payload.assignment_status}",
        )

    assignment.assignment_status = payload.assignment_status
    delivery = assignment.delivery
    if not delivery:
        delivery = Delivery(assignment_id=assignment.assignment_id, delivery_status="InTransit")
        db.add(delivery)

    now = utc_now()
    listing = assignment.request.listing

    if payload.assignment_status == "Picked":
        delivery.pickup_time = now
        delivery.delivery_status = "InTransit"
        listing.listing_status = "Picked"
    elif payload.assignment_status == "Delivered":
        delivery.drop_time = now
        delivery.delivery_status = "Delivered"
        assignment.volunteer.is_available = True
    elif payload.assignment_status == "Failed":
        delivery.drop_time = now
        delivery.delivery_status = "Failed"
        assignment.volunteer.is_available = True
        if listing.listing_status != "Cancelled":
            listing.listing_status = "Open"

    if payload.proof_image_url:
        delivery.proof_image_url = payload.proof_image_url

    create_notifications(
        db,
        user_ids=[listing.donor_id, assignment.request.receiver_id],
        title="Assignment status updated",
        message=f"Assignment #{assignment.assignment_id} is now {payload.assignment_status}.",
    )
    log_action(
        db,
        actor_user_id=current_user.user_id,
        action=f"Assignment marked {payload.assignment_status}",
        entity_name="pickup_assignments",
        entity_id=assignment.assignment_id,
    )

    db.commit()
    db.refresh(assignment)
    return assignment


@router.patch("/availability/{is_available}")
def set_availability(
    is_available: bool,
    current_user: User = Depends(require_roles("volunteer")),
    db: Session = Depends(get_db),
):
    if not current_user.volunteer_profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Volunteer profile not found")

    current_user.volunteer_profile.is_available = is_available
    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="Volunteer availability changed",
        entity_name="volunteer_profiles",
        entity_id=current_user.user_id,
    )
    db.commit()
    return {"message": "Availability updated", "is_available": is_available}
