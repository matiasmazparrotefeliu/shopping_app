"""Schemas de entrada/salida para ítems de lista de compras."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.domain.shopping_item import ShoppingItem

ItemCategory = Literal[
    "almacen",
    "lacteos_frescos",
    "fiambres_quesos",
    "carniceria",
    "verduleria",
    "panaderia",
    "bebidas",
    "limpieza",
    "cuidado_personal",
    "otros",
]

ItemUnit = Literal["u", "g", "kg", "ml", "l"]


class ShoppingListItemCreateRequest(BaseModel):
    name: str
    category: ItemCategory | None = None
    quantity: float | None = None
    unit: ItemUnit | None = None
    notes: str | None = None

    @field_validator("name")
    @classmethod
    def name_must_be_valid(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name cannot be blank")
        if len(cleaned) > 100:
            raise ValueError("name must be at most 100 characters")
        return cleaned

    @field_validator("notes")
    @classmethod
    def notes_must_be_short(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) > 140:
            raise ValueError("notes must be at most 140 characters")
        return cleaned

    @model_validator(mode="after")
    def unit_requires_quantity(self) -> "ShoppingListItemCreateRequest":
        if self.unit is not None and self.quantity is None:
            raise ValueError("unit requires quantity")
        return self

    @model_validator(mode="after")
    def quantity_must_be_positive(self) -> "ShoppingListItemCreateRequest":
        if self.quantity is not None and self.quantity <= 0:
            raise ValueError("quantity must be greater than 0")
        return self


class ShoppingListItemUpdateRequest(BaseModel):
    name: str | None = None
    category: ItemCategory | None = None
    quantity: float | None = None
    unit: ItemUnit | None = None
    notes: str | None = None

    @field_validator("name")
    @classmethod
    def name_must_be_valid(cls, value: str | None) -> str | None:
        if value is not None:
            cleaned = value.strip()
            if not cleaned:
                raise ValueError("name cannot be blank")
            if len(cleaned) > 100:
                raise ValueError("name must be at most 100 characters")
            return cleaned
        return None

    @field_validator("notes")
    @classmethod
    def notes_must_be_short(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) > 140:
            raise ValueError("notes must be at most 140 characters")
        return cleaned

    @model_validator(mode="after")
    def at_least_one_field(self) -> "ShoppingListItemUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("at least one field must be provided")
        return self

    @model_validator(mode="after")
    def unit_requires_quantity(self) -> "ShoppingListItemUpdateRequest":
        if self.unit is not None and self.quantity is None:
            raise ValueError("unit requires quantity")
        return self

    @model_validator(mode="after")
    def quantity_must_be_positive(self) -> "ShoppingListItemUpdateRequest":
        if self.quantity is not None and self.quantity <= 0:
            raise ValueError("quantity must be greater than 0")
        return self

    @model_validator(mode="after")
    def obligatory_fields_must_not_be_cleared(self) -> "ShoppingListItemUpdateRequest":
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name cannot be cleared")
        if "category" in self.model_fields_set and self.category is None:
            raise ValueError("category cannot be cleared")
        return self


class ShoppingListItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shopping_list_id: int
    name: str
    normalized_name: str
    category: ItemCategory
    quantity: float | None
    unit: ItemUnit | None
    notes: str | None
    supply_id: str | None
    is_purchased: bool
    purchased_at: str | None
    created_at: str | None
    updated_at: str | None


def to_response(item: ShoppingItem) -> ShoppingListItemResponse:
    return ShoppingListItemResponse.model_validate(item)


class SetPurchasedRequest(BaseModel):
    is_purchased: bool

    @field_validator("is_purchased", mode="before")
    @classmethod
    def is_purchased_must_be_bool(cls, value: object) -> bool:
        if not isinstance(value, bool):
            raise ValueError("is_purchased must be a boolean")
        return value


class ShoppingModeGroupResponse(BaseModel):
    category: ItemCategory
    items: list[ShoppingListItemResponse]


class ShoppingModeResponse(BaseModel):
    total_items: int
    purchased_items: int
    pending_items: int
    pending_groups: list[ShoppingModeGroupResponse]
    purchased_items_list: list[ShoppingListItemResponse]
