import uuid

from src.domain.identity import DefaultHouseholdProvider
from src.infrastructure.db.models import ShoppingList
from src.infrastructure.db.session import SessionLocal


class ShoppingListRepository:
    def __init__(
        self, provider: DefaultHouseholdProvider | None = None
    ) -> None:
        self._provider = provider or DefaultHouseholdProvider()

    def create(self, name: str) -> ShoppingList:
        household_id = self._provider.get_household_id()
        with SessionLocal() as db:
            shopping_list = ShoppingList(name=name, household_id=household_id)
            db.add(shopping_list)
            db.commit()
            db.refresh(shopping_list)
            return shopping_list

    def get_by_household(
        self, household_id: uuid.UUID | None = None
    ) -> list[ShoppingList]:
        if household_id is None:
            household_id = self._provider.get_household_id()
        with SessionLocal() as db:
            return (
                db.query(ShoppingList)
                .filter(ShoppingList.household_id == household_id)
                .all()
            )
