"""Repositorio de ítems de lista de compras (capa de infraestructura)."""

from sqlalchemy.orm import Session

from src.domain.shopping_item import ShoppingItem as ShoppingItemEntity
from src.infrastructure.db.models import ShoppingListItem
from src.infrastructure.db.session import SessionLocal


class ShoppingListItemRepository:
    def __init__(self) -> None:
        pass

    @staticmethod
    def _to_domain(model: ShoppingListItem) -> ShoppingItemEntity:
        return ShoppingItemEntity(
            id=model.id,
            shopping_list_id=model.shopping_list_id,
            name=model.name,
            normalized_name=model.normalized_name,
            category=model.category,
            quantity=model.quantity,
            unit=model.unit,
            notes=model.notes,
            supply_id=str(model.supply_id) if model.supply_id else None,
            is_purchased=model.is_purchased,
            purchased_at=model.purchased_at.isoformat() if model.purchased_at else None,
            created_at=model.created_at.isoformat() if model.created_at else None,
            updated_at=model.updated_at.isoformat() if model.updated_at else None,
        )

    def find_pending_item(
        self,
        list_id: int,
        normalized_name: str,
        notes: str | None,
    ) -> ShoppingItemEntity | None:
        with SessionLocal() as db:
            model = (
                db.query(ShoppingListItem)
                .filter(
                    ShoppingListItem.shopping_list_id == list_id,
                    ShoppingListItem.normalized_name == normalized_name,
                    ShoppingListItem.notes == notes,
                    ShoppingListItem.is_purchased.is_(False),
                )
                .first()
            )
            if model is None:
                return None
            return self._to_domain(model)

    def create_item(
        self,
        list_id: int,
        name: str,
        normalized_name: str,
        category: str,
        quantity: float | None,
        unit: str | None,
        notes: str | None,
    ) -> ShoppingItemEntity:
        with SessionLocal() as db:
            model = ShoppingListItem(
                shopping_list_id=list_id,
                name=name,
                normalized_name=normalized_name,
                category=category,
                quantity=quantity,
                unit=unit,
                notes=notes,
                supply_id=None,
                is_purchased=False,
            )
            db.add(model)
            db.commit()
            db.refresh(model)
            return self._to_domain(model)

    def get_item(self, list_id: int, item_id: int) -> ShoppingItemEntity | None:
        with SessionLocal() as db:
            model = (
                db.query(ShoppingListItem)
                .filter(
                    ShoppingListItem.id == item_id,
                    ShoppingListItem.shopping_list_id == list_id,
                )
                .first()
            )
            if model is None:
                return None
            return self._to_domain(model)

    def update_item(
        self, list_id: int, item_id: int, **fields
    ) -> ShoppingItemEntity | None:
        with SessionLocal() as db:
            model = (
                db.query(ShoppingListItem)
                .filter(
                    ShoppingListItem.id == item_id,
                    ShoppingListItem.shopping_list_id == list_id,
                )
                .first()
            )
            if model is None:
                return None
            for field, value in fields.items():
                setattr(model, field, value)
            db.commit()
            db.refresh(model)
            return self._to_domain(model)

    def delete_item(self, list_id: int, item_id: int) -> bool:
        with SessionLocal() as db:
            model = (
                db.query(ShoppingListItem)
                .filter(
                    ShoppingListItem.id == item_id,
                    ShoppingListItem.shopping_list_id == list_id,
                )
                .first()
            )
            if model is None:
                return False
            db.delete(model)
            db.commit()
            return True

    def delete_items(self, list_id: int, item_ids: list[int]) -> int:
        """Delete several items from a list in a single session. Returns count deleted."""
        if not item_ids:
            return 0
        with SessionLocal() as db:
            deleted = (
                db.query(ShoppingListItem)
                .filter(
                    ShoppingListItem.id.in_(item_ids),
                    ShoppingListItem.shopping_list_id == list_id,
                )
                .delete(synchronize_session=False)
            )
            db.commit()
            return deleted

    def list_items(self, list_id: int) -> list[ShoppingItemEntity]:
        with SessionLocal() as db:
            models = (
                db.query(ShoppingListItem)
                .filter(ShoppingListItem.shopping_list_id == list_id)
                .order_by(ShoppingListItem.created_at, ShoppingListItem.id)
                .all()
            )
            return [self._to_domain(m) for m in models]
