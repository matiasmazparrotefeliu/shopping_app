import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from src.shared.errors import EmptyCompletedListError, ListNotOpenError


class ShoppingListStatus(str, Enum):
    open = "open"
    completed = "completed"
    canceled = "canceled"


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

