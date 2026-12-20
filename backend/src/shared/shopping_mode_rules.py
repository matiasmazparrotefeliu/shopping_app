"""Reglas puras para la vista de Modo Compra (sin estado ni dependencias de infraestructura)."""

from typing import get_args

from src.domain.shopping_item import ItemCategory, ShoppingItem

PendingGroup = tuple[ItemCategory, list[ShoppingItem]]


def group_pending_items(items: list[ShoppingItem]) -> list[PendingGroup]:
    """Agrupa ítems pendientes por categoría en orden del catálogo.

    Solo incluye categorías con al menos un ítem pendiente. Dentro de cada
    categoría los ítems se ordenan alfabéticamente por normalized_name.
    """
    category_order = list(get_args(ItemCategory))

    pending_by_category: dict[str, list[ShoppingItem]] = {}
    for item in items:
        if not item.is_purchased:
            pending_by_category.setdefault(item.category, []).append(item)

    grouped: list[PendingGroup] = []
    for category in category_order:
        items_in_category = pending_by_category.get(category)
        if not items_in_category:
            continue
        grouped.append(
            (category, sorted(items_in_category, key=lambda it: it.normalized_name))
        )
    return grouped


def sort_purchased_latest_first(items: list[ShoppingItem]) -> list[ShoppingItem]:
    """Devuelve ítems comprados ordenados por purchased_at descendente."""
    return sorted(
        [item for item in items if item.is_purchased],
        key=lambda it: it.purchased_at or "",
        reverse=True,
    )


def summarize_progress(items: list[ShoppingItem]) -> tuple[int, int, int]:
    """Calcula (total_items, purchased_items, pending_items)."""
    total = len(items)
    purchased = sum(1 for item in items if item.is_purchased)
    pending = total - purchased
    return total, purchased, pending
