from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user, require_roles
from app.db.session import get_db
from app.models.entities import FoodCategory, User
from app.schemas.category import CategoryCreate, CategoryOut
from app.services.activity import log_action

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=list[CategoryOut])
def get_categories(
    _: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    return db.query(FoodCategory).order_by(FoodCategory.category_name.asc()).all()


@router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    existing = db.query(FoodCategory).filter(FoodCategory.category_name == payload.category_name).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Category already exists")

    category = FoodCategory(category_name=payload.category_name, is_active=True)
    db.add(category)
    db.flush()

    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="Category created",
        entity_name="food_categories",
        entity_id=category.category_id,
    )
    db.commit()
    db.refresh(category)
    return category


@router.patch("/{category_id}/toggle", response_model=CategoryOut)
def toggle_category(
    category_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    category = db.query(FoodCategory).filter(FoodCategory.category_id == category_id).first()
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")

    category.is_active = not category.is_active
    log_action(
        db,
        actor_user_id=current_user.user_id,
        action="Category toggled",
        entity_name="food_categories",
        entity_id=category.category_id,
    )
    db.commit()
    db.refresh(category)
    return category
