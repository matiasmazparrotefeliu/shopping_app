"""Casos de uso de cierre, historial y duplicación de listas de compras (SHOP-104)."""

from datetime import date, datetime, timezone

from src.application.shopping_item_service import ShoppingItemService
from src.application.shopping_list_service import ShoppingListNotFoundError
from src.domain.shopping_list import (
    EmptyCompletedListError,
    ListNotOpenError,
    ShoppingList,
    ShoppingListStatus,
)
from src.infrastructure.db.item_repositories import ShoppingListItemRepository
from src.infrastructure.db.repositories import ShoppingListRepository
from src.shared.shopping_mode_rules import summarize_progress
from src.shared.text_rules import resolve_new_list_name, resolve_store_type


class ShoppingListLifecycleService:
    def __init__(
        self,
        list_repository: ShoppingListRepository | None = None,
        item_repository: ShoppingListItemRepository | None = None,
        item_service: ShoppingItemService | None = None,
    ) -> None:
        self._list_repository = list_repository or ShoppingListRepository()
        self._item_repository = item_repository or ShoppingListItemRepository()
        self._item_service = item_service or ShoppingItemService()

    def _get_or_raise(self, list_id: int) -> ShoppingList:
        shopping_list = self._list_repository.get_by_household_and_id(list_id)
        if shopping_list is None:
            raise ShoppingListNotFoundError(f"Shopping list {list_id} not found")
        return shopping_list

    def complete_list(
        self, list_id: int, move_unpurchased_to_next: bool = True
    ) -> tuple[ShoppingList, int, int | None]:
        """Close an open list, optionally moving pending items to the next primary list."""
        shopping_list = self._get_or_raise(list_id)
        shopping_list.assert_mutable()

        items = self._item_repository.list_items(list_id)
        purchased_count = sum(1 for item in items if item.is_purchased)
        if purchased_count == 0:
            raise EmptyCompletedListError(
                f"Shopping list {list_id} has no purchased items to complete"
            )

        moved_items_count = 0
        next_list_id: int | None = None
        if move_unpurchased_to_next:
            pending = [item for item in items if not item.is_purchased]
            if pending:
                target = self._list_repository.get_or_create_move_target(list_id)
                next_list_id = target.id
                for item in pending:
                    self._item_service.add_or_consolidate_item(
                        list_id=target.id,
                        name=item.name,
                        category=item.category,
                        quantity=item.quantity,
                        unit=item.unit,
                        notes=item.notes,
                    )
                moved_items_count = len(pending)
                self._item_repository.delete_items(
                    list_id,
                    [item.id for item in pending if item.id is not None],
                )

        now_utc = datetime.now(timezone.utc)
        closed = self._list_repository.mark_completed(list_id, now_utc)
        if closed is None:
            raise ShoppingListNotFoundError(f"Shopping list {list_id} not found")
        return closed, moved_items_count, next_list_id

    def get_history(self) -> list[tuple[ShoppingList, int, int]]:
        """Return closed lists with progress summary, newest completed first."""
        history: list[tuple[ShoppingList, int, int]] = []
        for shopping_list in self._list_repository.get_completed_history():
            items = self._item_repository.list_items(shopping_list.id)
            total_items, purchased_items, _pending = summarize_progress(items)
            history.append((shopping_list, total_items, purchased_items))
        return history

    def duplicate_list(
        self,
        source_list_id: int,
        name: str | None = None,
        store_type: str | None = None,
        target_list_id: int | None = None,
    ) -> ShoppingList:
        """Duplicate items from a closed list into a new or existing open list."""
        source = self._get_or_raise(source_list_id)
        if source.status is ShoppingListStatus.open:
            raise ListNotOpenError(
                f"Shopping list {source_list_id} is open and cannot be duplicated"
            )

        items = self._item_repository.list_items(source_list_id)

        if target_list_id is not None:
            target = self._list_repository.get_by_household_and_id(target_list_id)
            if target is None:
                raise ShoppingListNotFoundError(
                    f"Shopping list {target_list_id} not found"
                )
            if target.status is not ShoppingListStatus.open:
                raise ListNotOpenError(
                    f"Shopping list {target_list_id} is {target.status.value} and cannot receive duplicates"
                )
            target_id = target.id
        else:
            effective_name = resolve_new_list_name(name, date.today())
            effective_store_type = (
                resolve_store_type(store_type)
                if store_type is not None
                else source.store_type
            )
            target = self._list_repository.create(
                name=effective_name, store_type=effective_store_type
            )
            target_id = target.id

        for item in items:
            self._item_service.add_or_consolidate_item(
                list_id=target_id,
                name=item.name,
                category=item.category,
                quantity=item.quantity,
                unit=item.unit,
                notes=item.notes,
            )

        return self._list_repository.get_by_household_and_id(target_id)
