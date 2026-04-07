from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.entities import FoodCategory, Role, User


def seed_reference_data(db: Session) -> None:
    role_map = {
        "admin": "Platform administrator",
        "donor": "Food donor",
        "receiver": "NGO/shelter receiver",
        "volunteer": "Pickup and delivery volunteer",
    }

    existing_roles = {role.role_name for role in db.query(Role).all()}
    for role_name, description in role_map.items():
        if role_name not in existing_roles:
            db.add(Role(role_name=role_name, description=description))
    db.commit()

    default_categories = [
        "Cooked Meals",
        "Packed Food",
        "Bakery",
        "Fruits",
        "Vegetables",
    ]
    existing_categories = {cat.category_name for cat in db.query(FoodCategory).all()}
    for category_name in default_categories:
        if category_name not in existing_categories:
            db.add(FoodCategory(category_name=category_name, is_active=True))
    db.commit()

    admin_role = db.query(Role).filter(Role.role_name == "admin").first()
    if not admin_role:
        return

    default_admin_email = "admin@foodshare.com"
    legacy_admin_email = "admin@foodshare.local"

    admin_user = db.query(User).filter(User.email == default_admin_email).first()
    legacy_admin_user = db.query(User).filter(User.email == legacy_admin_email).first()

    if not admin_user and legacy_admin_user:
        legacy_admin_user.email = default_admin_email
        legacy_admin_user.status = "Active"
        admin_user = legacy_admin_user
        db.commit()

    if not admin_user:
        db.add(
            User(
                role_id=admin_role.role_id,
                full_name="System Admin",
                email=default_admin_email,
                phone="9999999999",
                password_hash=get_password_hash("Admin@123"),
                status="Active",
            )
        )
        db.commit()
