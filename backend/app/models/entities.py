from datetime import datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    role_id = Column(Integer, primary_key=True, index=True)
    role_name = Column(String(40), unique=True, nullable=False)
    description = Column(String(150), nullable=True)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)
    role_id = Column(Integer, ForeignKey("roles.role_id"), nullable=False)
    full_name = Column(String(120), nullable=False)
    email = Column(String(120), unique=True, nullable=False, index=True)
    phone = Column(String(20), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    status = Column(String(20), nullable=False, default="Pending Verification")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    role = relationship("Role", back_populates="users")
    donor_profile = relationship("DonorProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    receiver_profile = relationship(
        "ReceiverProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    volunteer_profile = relationship(
        "VolunteerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    notifications = relationship("Notification", back_populates="user")
    audit_actions = relationship("AuditLog", back_populates="actor")


class DonorProfile(Base):
    __tablename__ = "donor_profiles"

    donor_id = Column(Integer, ForeignKey("users.user_id"), primary_key=True)
    organization_name = Column(String(150), nullable=True)
    donor_type = Column(String(40), nullable=False)
    address = Column(String(255), nullable=False)
    is_verified = Column(Boolean, nullable=False, default=False)

    user = relationship("User", back_populates="donor_profile")
    listings = relationship("FoodListing", back_populates="donor")


class ReceiverProfile(Base):
    __tablename__ = "receiver_profiles"

    receiver_id = Column(Integer, ForeignKey("users.user_id"), primary_key=True)
    organization_name = Column(String(150), nullable=False)
    registration_no = Column(String(80), unique=True, nullable=True)
    capacity_people = Column(Integer, nullable=False)
    address = Column(String(255), nullable=False)
    is_verified = Column(Boolean, nullable=False, default=False)

    user = relationship("User", back_populates="receiver_profile")
    requests = relationship("PickupRequest", back_populates="receiver")


class VolunteerProfile(Base):
    __tablename__ = "volunteer_profiles"

    volunteer_id = Column(Integer, ForeignKey("users.user_id"), primary_key=True)
    vehicle_type = Column(String(30), nullable=False)
    license_no = Column(String(50), nullable=True)
    is_available = Column(Boolean, nullable=False, default=True)
    service_area = Column(String(120), nullable=True)

    user = relationship("User", back_populates="volunteer_profile")
    assignments = relationship("PickupAssignment", back_populates="volunteer")


class FoodCategory(Base):
    __tablename__ = "food_categories"

    category_id = Column(Integer, primary_key=True, index=True)
    category_name = Column(String(80), unique=True, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)

    listings = relationship("FoodListing", back_populates="category")


class FoodListing(Base):
    __tablename__ = "food_listings"

    listing_id = Column(Integer, primary_key=True, index=True)
    donor_id = Column(Integer, ForeignKey("donor_profiles.donor_id"), nullable=False)
    category_id = Column(Integer, ForeignKey("food_categories.category_id"), nullable=False)
    food_title = Column(String(150), nullable=False)
    quantity = Column(Integer, nullable=False)
    quantity_unit = Column(String(20), nullable=False)
    prepared_time = Column(DateTime(timezone=True), nullable=True)
    expiry_time = Column(DateTime(timezone=True), nullable=False)
    pickup_window_start = Column(DateTime(timezone=True), nullable=False)
    pickup_window_end = Column(DateTime(timezone=True), nullable=False)
    listing_status = Column(String(25), nullable=False, default="Open")

    donor = relationship("DonorProfile", back_populates="listings")
    category = relationship("FoodCategory", back_populates="listings")
    requests = relationship("PickupRequest", back_populates="listing")


class PickupRequest(Base):
    __tablename__ = "pickup_requests"

    request_id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("food_listings.listing_id"), nullable=False)
    receiver_id = Column(Integer, ForeignKey("receiver_profiles.receiver_id"), nullable=False)
    requested_qty = Column(Integer, nullable=False)
    request_status = Column(String(25), nullable=False, default="Pending")
    requested_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    listing = relationship("FoodListing", back_populates="requests")
    receiver = relationship("ReceiverProfile", back_populates="requests")
    assignment = relationship("PickupAssignment", back_populates="request", uselist=False)
    feedback = relationship("Feedback", back_populates="request", uselist=False)


class PickupAssignment(Base):
    __tablename__ = "pickup_assignments"

    assignment_id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("pickup_requests.request_id"), nullable=False, unique=True)
    volunteer_id = Column(Integer, ForeignKey("volunteer_profiles.volunteer_id"), nullable=False)
    assigned_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    assignment_status = Column(String(30), nullable=False, default="Assigned")

    request = relationship("PickupRequest", back_populates="assignment")
    volunteer = relationship("VolunteerProfile", back_populates="assignments")
    delivery = relationship("Delivery", back_populates="assignment", uselist=False)


class Delivery(Base):
    __tablename__ = "deliveries"

    delivery_id = Column(Integer, primary_key=True, index=True)
    assignment_id = Column(Integer, ForeignKey("pickup_assignments.assignment_id"), nullable=False, unique=True)
    pickup_time = Column(DateTime(timezone=True), nullable=True)
    drop_time = Column(DateTime(timezone=True), nullable=True)
    delivery_status = Column(String(25), nullable=False, default="InTransit")
    proof_image_url = Column(String(255), nullable=True)

    assignment = relationship("PickupAssignment", back_populates="delivery")


class Notification(Base):
    __tablename__ = "notifications"

    notification_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    title = Column(String(120), nullable=False)
    message = Column(Text, nullable=False)
    channel = Column(String(20), nullable=False, default="App")
    is_read = Column(Boolean, nullable=False, default=False)
    sent_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    user = relationship("User", back_populates="notifications")


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (CheckConstraint("rating BETWEEN 1 AND 5", name="ck_feedback_rating"),)

    feedback_id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("pickup_requests.request_id"), nullable=False, unique=True)
    rating = Column(Integer, nullable=False)
    comments = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    request = relationship("PickupRequest", back_populates="feedback")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    log_id = Column(Integer, primary_key=True, index=True)
    actor_user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    action = Column(String(120), nullable=False)
    entity_name = Column(String(80), nullable=False)
    entity_id = Column(Integer, nullable=True)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    actor = relationship("User", back_populates="audit_actions")
