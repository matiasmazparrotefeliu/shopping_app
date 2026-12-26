import uuid
from datetime import date, datetime
from sqlalchemy.orm import Session

from src.domain.identity import DefaultHouseholdProvider
from src.domain.shopping_list import ShoppingList as ShoppingListEntity
from src.domain.shopping_list import ShoppingListStatus
from src.infrastructure.db.models import ShoppingList
from src.infrastructure.db.session import SessionLocal
from src.shared.text_rules import generate_default_name


class ShoppingListRepository:
    def __init__(
        self, provider: DefaultHouseholdProvider | None = None
    ) -> None:
        self._provider = provider or DefaultHouseholdProvider()

    @staticmethod
    def _to_domain(shopping_list: ShoppingList) -> ShoppingListEntity:
        return ShoppingListEntity(
            id=shopping_list.id,
            household_id=shopping_list.household_id,
            name=shopping_list.name,
            store_type=shopping_list.store_type,
            status=ShoppingListStatus(shopping_list.status),
            is_primary=shopping_list.is_primary,
            created_at=shopping_list.created_at,
            completed_at=shopping_list.completed_at,
        )

    def _household_id(self) -> uuid.UUID:
        return self._provider.get_household_id()

    def _find_model(
        self, db: Session, list_id: int, household_id: uuid.UUID | None = None
    ) -> ShoppingList | None:
        if household_id is None:
            household_id = self._household_id()
        return (
            db.query(ShoppingList)
            .filter(
                ShoppingList.household_id == household_id,
                ShoppingList.id == list_id,
            )
            .first()
        )

    def create(
        self,
        name: str,
        store_type: str | None = None,
        is_primary: bool = False,
    ) -> ShoppingListEntity:
        with SessionLocal() as db:
            shopping_list = ShoppingList(
                name=name,
                store_type=store_type,
                household_id=self._household_id(),
                status=ShoppingListStatus.open.value,
                is_primary=is_primary,
            )
            db.add(shopping_list)
            db.commit()
            db.refresh(shopping_list)
            return self._to_domain(shopping_list)

    def get_by_household(
        self,
        household_id: uuid.UUID | None = None,
        status: ShoppingListStatus | None = None,
    ) -> list[ShoppingListEntity]:
        if household_id is None:
            household_id = self._household_id()
        with SessionLocal() as db:
            query = db.query(ShoppingList).filter(
                ShoppingList.household_id == household_id
            )
            if status is not None:
                query = query.filter(ShoppingList.status == status.value)
            shopping_lists = query.order_by(
                ShoppingList.created_at, ShoppingList.id
            ).all()
            return [self._to_domain(item) for item in shopping_lists]

    def get_by_household_and_id(
        self,
        list_id: int,
        household_id: uuid.UUID | None = None,
    ) -> ShoppingListEntity | None:
        with SessionLocal() as db:
            shopping_list = self._find_model(db, list_id, household_id)
            if shopping_list is None:
                return None
            return self._to_domain(shopping_list)

    def update(
        self,
        list_id: int,
        *,
        name: str | None = None,
        store_type: str | None = None,
        is_primary: bool | None = None,
    ) -> ShoppingListEntity | None:
        with SessionLocal() as db:
            shopping_list = self._find_model(db, list_id)
            if shopping_list is None:
                return None
            if name is not None:
                shopping_list.name = name
            if store_type is not None:
                shopping_list.store_type = store_type
            if is_primary is not None:
                shopping_list.is_primary = is_primary
            db.commit()
            db.refresh(shopping_list)
            return self._to_domain(shopping_list)

    def set_primary(self, list_id: int) -> ShoppingListEntity | None:
        """Promote an open list to primary, demoting the other open lists.

        Runs inside a single transaction so at most one is_primary is true.
        """
        household_id = self._household_id()
        with SessionLocal() as db:
            open_lists = (
                db.query(ShoppingList)
                .filter(
                    ShoppingList.household_id == household_id,
                    ShoppingList.status == ShoppingListStatus.open.value,
                )
                .order_by(ShoppingList.created_at, ShoppingList.id)
                .all()
            )
            target = next((item for item in open_lists if item.id == list_id), None)
            if target is None:
                return None
            for open_list in open_lists:
                open_list.is_primary = open_list.id == list_id
            db.commit()
            db.refresh(target)
            return self._to_domain(target)

    def mark_canceled(self, list_id: int) -> ShoppingListEntity | None:
        with SessionLocal() as db:
            shopping_list = self._find_model(db, list_id)
            if shopping_list is None:
                return None
            shopping_list.status = ShoppingListStatus.canceled.value
            shopping_list.is_primary = False
            db.commit()
            db.refresh(shopping_list)
            return self._to_domain(shopping_list)

    def ensure_primary(self) -> ShoppingListEntity:
        """Guarantee an open primary list for the household.

        Creates one when no open list exists, otherwise promotes the oldest
        open list; all inside a single transaction.
        """
        household_id = self._household_id()
        with SessionLocal() as db:
            open_lists = (
                db.query(ShoppingList)
                .filter(
                    ShoppingList.household_id == household_id,
                    ShoppingList.status == ShoppingListStatus.open.value,
                )
                .order_by(ShoppingList.created_at, ShoppingList.id)
                .all()
            )
            primary = next((item for item in open_lists if item.is_primary), None)
            if primary is None:
                if open_lists:
                    primary = open_lists[0]
                    for open_list in open_lists:
                        open_list.is_primary = open_list.id == primary.id
                else:
                    primary = ShoppingList(
                        name=generate_default_name(date.today()),
                        household_id=household_id,
                        status=ShoppingListStatus.open.value,
                        is_primary=True,
                    )
                    db.add(primary)
                    db.flush()
            db.commit()
            db.refresh(primary)
            return self._to_domain(primary)

    def mark_completed(
        self, list_id: int, completed_at: datetime
    ) -> ShoppingListEntity | None:
        """Close an open list: status=completed, is_primary=false, completed_at=at."""
        household_id = self._household_id()
        with SessionLocal() as db:
            shopping_list = self._find_model(db, list_id, household_id)
            if shopping_list is None:
                return None
            shopping_list.status = ShoppingListStatus.completed.value
            shopping_list.is_primary = False
            shopping_list.completed_at = completed_at
            db.commit()
            db.refresh(shopping_list)
            return self._to_domain(shopping_list)

    def get_completed_history(self) -> list[ShoppingListEntity]:
        """Return closed lists for the household, newest completed first."""
        household_id = self._household_id()
        with SessionLocal() as db:
            shopping_lists = (
                db.query(ShoppingList)
                .filter(
                    ShoppingList.household_id == household_id,
                    ShoppingList.status == ShoppingListStatus.completed.value,
                )
                .order_by(ShoppingList.completed_at.desc(), ShoppingList.id.desc())
                .all()
            )
            return [self._to_domain(item) for item in shopping_lists]

    def get_or_create_move_target(self, exclude_list_id: int) -> ShoppingListEntity:
        """Resolve/create the open primary list to move pending items into.

        Prefers an existing open primary list different from exclude_list_id;
        otherwise promotes the oldest open list (excluding it); if no open list
        exists, creates a new one with is_primary=True and an autogenerated name.
        """
        household_id = self._household_id()
        with SessionLocal() as db:
            open_lists = (
                db.query(ShoppingList)
                .filter(
                    ShoppingList.household_id == household_id,
                    ShoppingList.status == ShoppingListStatus.open.value,
                    ShoppingList.id != exclude_list_id,
                )
                .order_by(ShoppingList.created_at, ShoppingList.id)
                .all()
            )
            primary = next(
                (item for item in open_lists if item.is_primary), None
            )
            if primary is not None:
                return self._to_domain(primary)
            if open_lists:
                target = open_lists[0]
                for open_list in open_lists:
                    open_list.is_primary = open_list.id == target.id
                db.commit()
                db.refresh(target)
                return self._to_domain(target)
            target = ShoppingList(
                name=generate_default_name(date.today()),
                household_id=household_id,
                status=ShoppingListStatus.open.value,
                is_primary=True,
            )
            db.add(target)
            db.flush()
            db.commit()
            db.refresh(target)
            return self._to_domain(target)
