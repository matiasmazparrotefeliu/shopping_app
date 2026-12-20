"""Casos de uso de ítems de lista de compras (capa de aplicación)."""

from src.domain.shopping_item import ShoppingItem, ItemNotFoundError
from src.domain.shopping_list import ShoppingListStatus
from src.infrastructure.db.repositories import ShoppingListRepository
from src.infrastructure.db.item_repositories import ShoppingListItemRepository
from src.shared.item_rules import (
    normalize_item_name,
    normalize_notes,
    resolve_quantity_unit,
)


class ShoppingListItemNotFoundError(Exception):
    """Raised when an item does not exist for the given list or household."""


class ShoppingItemService:
    def __init__(
        self,
        item_repository: ShoppingListItemRepository | None = None,
        list_repository: ShoppingListRepository | None = None,
    ) -> None:
        self._item_repository = item_repository or ShoppingListItemRepository()
        self._list_repository = list_repository or ShoppingListRepository()

    def _ensure_list_open(self, list_id: int) -> ShoppingItem:
        shopping_list = self._list_repository.get_by_household_and_id(list_id)
        if shopping_list is None:
            raise ShoppingListItemNotFoundError(
                f"Shopping list {list_id} not found"
            )
        if shopping_list.status is not ShoppingListStatus.open:
            from src.domain.shopping_list import ListNotOpenError

            raise ListNotOpenError(
                f"Shopping list {list_id} is {shopping_list.status.value} and cannot be modified"
            )
        return shopping_list

    def add_or_consolidate_item(
        self,
        list_id: int,
        name: str,
        category: str,
        quantity: float | None,
        unit: str | None,
        notes: str | None,
    ) -> tuple[ShoppingItem, bool]:
        """Crea o consolida un ítem en una lista open."""
        self._ensure_list_open(list_id)
        normalized_name = normalize_item_name(name)
        clean_notes = normalize_notes(notes)
        clean_quantity, clean_unit = resolve_quantity_unit(quantity, unit)
        return self._item_repository.add_or_consolidate(
            list_id,
            name,
            normalized_name,
            category,
            clean_quantity,
            clean_unit,
            clean_notes,
        )

    def edit_item(
        self, list_id: int, item_id: int, **fields
    ) -> ShoppingItem | None:
        """Edita atributos de un ítem en una lista open.

        Sólo se actualizan los campos recibidos (los omitidos se ignoran).
        """
        self._ensure_list_open(list_id)
        if "name" in fields:
            clean_name = fields["name"].strip() if fields["name"] is not None else None
            fields["name"] = clean_name
            fields["normalized_name"] = (
                normalize_item_name(clean_name) if clean_name is not None else None
            )
        if "notes" in fields:
            fields["notes"] = normalize_notes(fields["notes"])
        # Si se limpia quantity, se limpia también unit (a menos que se envíe explícitamente).
        if (
            "quantity" in fields
            and fields["quantity"] is None
            and "unit" not in fields
        ):
            fields["unit"] = None
        elif (
            "quantity" in fields
            and fields["quantity"] is not None
            and "unit" not in fields
        ):
            existing = self._item_repository.get_item(list_id, item_id)
            if existing is None:
                raise ShoppingListItemNotFoundError(f"Item {item_id} not found")
            if existing.unit is None:
                fields["unit"] = "u"
        return self._item_repository.update_item(list_id, item_id, **fields)

    def delete_item(self, list_id: int, item_id: int) -> bool:
        """Elimina un ítem de una lista open."""
        self._ensure_list_open(list_id)
        return self._item_repository.delete_item(list_id, item_id)

    def list_items(self, list_id: int) -> list[ShoppingItem]:
        """Lista los ítems de una lista (solo lectura, sin restricción de open)."""
        shopping_list = self._list_repository.get_by_household_and_id(list_id)
        if shopping_list is None:
            raise ShoppingListItemNotFoundError(
                f"Shopping list {list_id} not found"
            )
        return self._item_repository.list_items(list_id)
