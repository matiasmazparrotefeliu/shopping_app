import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.domain.shopping_list import ShoppingList, ShoppingListStatus


class ShoppingListCreateRequest(BaseModel):
    name: str | None = None
    store_type: str | None = None


class ShoppingListUpdateRequest(BaseModel):
    name: str | None = None
    store_type: str | None = None
    is_primary: bool | None = None
    status: Literal["canceled"] | None = None

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("name cannot be blank")
        return value

    @model_validator(mode="after")
    def must_change_something(self) -> "ShoppingListUpdateRequest":
        if (
            self.name is None
            and self.store_type is None
            and self.is_primary is None
            and self.status is None
        ):
            raise ValueError("at least one field must be provided")
        return self


class ShoppingListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    household_id: uuid.UUID
    name: str
    store_type: str | None
    status: ShoppingListStatus
    is_primary: bool
    created_at: datetime
    completed_at: datetime | None


def to_response(shopping_list: ShoppingList) -> ShoppingListResponse:
    return ShoppingListResponse.model_validate(shopping_list)
