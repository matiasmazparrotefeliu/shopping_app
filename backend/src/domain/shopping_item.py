"""Dominio puro de ítems de lista de compras (sin dependencias de infraestructura)."""

from dataclasses import dataclass
from typing import Literal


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


class ItemNotFoundError(Exception):
    """Raised when an item does not exist for the given list or household."""


@dataclass
class ShoppingItem:
    id: int | None
    shopping_list_id: int
    name: str
    normalized_name: str
    category: ItemCategory = "otros"
    quantity: float | None = None
    unit: ItemUnit | None = None
    notes: str | None = None
    supply_id: str | None = None
    is_purchased: bool = False
    purchased_at: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
