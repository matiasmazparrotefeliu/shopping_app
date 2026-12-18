from datetime import date

from src.domain.shopping_list import (
    ListNotOpenError,
    ShoppingList,
    ShoppingListStatus,
)
from src.infrastructure.db.repositories import ShoppingListRepository
from src.shared.text_rules import resolve_new_list_name, resolve_store_type


class ShoppingListNotFoundError(Exception):
    """Raised when a shopping list does not exist for the household."""


class ShoppingListService:
    def __init__(self, repository: ShoppingListRepository | None = None) -> None:
        self._repository = repository or ShoppingListRepository()

    def get_lists(
        self, status: ShoppingListStatus | None = None
    ) -> list[ShoppingList]:
        return self._repository.get_by_household(status=status)

    def get_primary(self) -> ShoppingList:
        return self._repository.ensure_primary()

    def create(
        self, name: str | None = None, store_type: str | None = None
    ) -> ShoppingList:
        return self._repository.create(
            name=resolve_new_list_name(name, date.today()),
            store_type=resolve_store_type(store_type),
        )

    def _get_or_raise(self, list_id: int) -> ShoppingList:
        shopping_list = self._repository.get_by_household_and_id(list_id)
        if shopping_list is None:
            raise ShoppingListNotFoundError(f"Shopping list {list_id} not found")
        return shopping_list

    def update(
        self,
        list_id: int,
        *,
        name: str | None = None,
        store_type: str | None = None,
        is_primary: bool | None = None,
    ) -> ShoppingList:
        shopping_list = self._get_or_raise(list_id)
        shopping_list.assert_mutable()
        clean_name = name.strip() if name is not None else None
        clean_store_type = resolve_store_type(store_type)
        if clean_name is not None or clean_store_type is not None:
            updated = self._repository.update(
                list_id, name=clean_name, store_type=clean_store_type
            )
            shopping_list = updated if updated is not None else shopping_list
        if is_primary is True:
            promoted = self._repository.set_primary(list_id)
            if promoted is None:
                raise ListNotOpenError(f"Shopping list {list_id} is not open")
            shopping_list = promoted
        elif is_primary is False:
            shopping_list = self._repository.update(list_id, is_primary=False)
        return shopping_list

    def mark_canceled(self, list_id: int) -> ShoppingList:
        shopping_list = self._get_or_raise(list_id)
        shopping_list.assert_mutable()
        return self._repository.mark_canceled(list_id)
