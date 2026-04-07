from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    category_name: str = Field(min_length=2, max_length=80)


class CategoryOut(BaseModel):
    category_id: int
    category_name: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
