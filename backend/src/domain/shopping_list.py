import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ShoppingListStatus(str, Enum):
    open = "open"
    completed = "completed"
    canceled = "canceled"


class ListNotOpenError(Exception):
    """Raised when a list that is not open is mutated or transitioned."""


class EmptyCompletedListError(Exception):
    """Raised when attempting to complete a list with no purchased items."""


@dataclass
class ShoppingList:
    id: int | None
    household_id: uuid.UUID
    name: str
    store_type: str | None
    status: ShoppingListStatus
    is_primary: bool
    created_at: datetime
    completed_at: datetime | None = None

    def assert_mutable(self) -> None:
        if self.status is not ShoppingListStatus.open:
            raise ListNotOpenError(
                f"Shopping list {self.id} is {self.status.value} and cannot be modified"
            )

