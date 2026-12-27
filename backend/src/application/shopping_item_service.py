"""Casos de uso de ítems de lista de compras (capa de aplicación)."""

from datetime import datetime, timezone

from src.domain.shopping_item import ShoppingItem
from src.domain.shopping_list import ShoppingListStatus
from src.domain.shopping_mode_rules import (
    group_pending_items,
    sort_purchased_latest_first,
    summarize_progress,
)
from src.infrastructure.db.repositories import ShoppingListRepository
from src.infrastructure.db.item_repositories import ShoppingListItemRepository
from src.shared.errors import ShoppingListItemNotFoundError
from src.shared.item_rules import (
    normalize_item_name,
    normalize_notes,
    resolve_category_on_merge,
    resolve_quantity_unit,
    sum_quantities,
    units_compatible,
)


def _parse_iso(value: str | None) -> datetime | None:
    """Convierte una cadena ISO a datetime para persistencia en SQLAlchemy."""
    if value is None:
        return None
    return datetime.fromisoformat(value)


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
            from src.shared.errors import ListNotOpenError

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
        existing = self._item_repository.find_pending_item(
            list_id, normalized_name, clean_notes
        )
        if existing is not None:
            # Unidades incompatibles con cantidad en ambos: no se consolidan,
            # se crea una línea nueva para no perder información.
            incompatible_units = (
                existing.quantity is not None
                and clean_quantity is not None
                and existing.unit is not None
                and clean_unit is not None
                and not units_compatible(existing.unit, clean_unit)
            )
            if not incompatible_units:
                new_q, new_u = sum_quantities(
                    existing.quantity, existing.unit, clean_quantity, clean_unit
                )
                if new_q is None:
                    # Ambos sin cantidad: no se duplica la línea.
                    return existing, False

                if existing.id is None:
                    raise ShoppingListItemNotFoundError("Item not found")
                updated = self._item_repository.update_item(
                    list_id,
                    existing.id,
                    quantity=new_q,
                    unit=new_u,
                    category=resolve_category_on_merge(existing.category, category),
                )
                if updated is None:
                    raise ShoppingListItemNotFoundError(
                        f"Item {existing.id} not found"
                    )
                return updated, False

        item = self._item_repository.create_item(
            list_id,
            name,
            normalized_name,
            category,
            clean_quantity,
            clean_unit,
            clean_notes,
        )
        return item, True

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

    def set_item_purchased_state(
        self, list_id: int, item_id: int, is_purchased: bool
    ) -> ShoppingItem | None:
        """Marca o desmarca un ítem como comprado en una lista open."""
        self._ensure_list_open(list_id)
        existing = self._item_repository.get_item(list_id, item_id)
        if existing is None:
            raise ShoppingListItemNotFoundError(f"Item {item_id} not found")

        was_purchased = existing.is_purchased
        was_purchased_at = existing.purchased_at

        now_utc = datetime.now(timezone.utc)
        if is_purchased:
            existing.mark_purchased(now_utc)
        else:
            existing.unmark_purchased()

        # Idempotencia: si el estado ya coincidía, no se persiste (conserva
        # purchased_at original y no toca updated_at).
        if existing.is_purchased == was_purchased and existing.purchased_at == was_purchased_at:
            return existing

        return self._item_repository.update_item(
            list_id,
            item_id,
            is_purchased=existing.is_purchased,
            purchased_at=_parse_iso(existing.purchased_at),
        )

    def get_shopping_mode_view(self, list_id: int) -> dict:
        """Devuelve la vista agrupada de Modo Compra de una lista.

        Permite lectura en cualquier estado (open, completed, canceled).
        """
        shopping_list = self._list_repository.get_by_household_and_id(list_id)
        if shopping_list is None:
            raise ShoppingListItemNotFoundError(
                f"Shopping list {list_id} not found"
            )

        items = self._item_repository.list_items(list_id)
        pending_groups = group_pending_items(items)
        purchased_list = sort_purchased_latest_first(items)
        total, purchased, pending = summarize_progress(items)

        return {
            "total_items": total,
            "purchased_items": purchased,
            "pending_items": pending,
            "pending_groups": pending_groups,
            "purchased_items_list": purchased_list,
        }
