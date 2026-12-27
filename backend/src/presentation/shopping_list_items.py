from fastapi import APIRouter, HTTPException, Response

from src.application.shopping_item_service import ShoppingItemService
from src.presentation.shopping_item_schemas import (
    ShoppingListItemCreateRequest,
    ShoppingListItemUpdateRequest,
    ShoppingListItemResponse,
    SetPurchasedRequest,
    ShoppingModeResponse,
    ShoppingModeGroupResponse,
    to_response,
)

router = APIRouter(prefix="/api/v1/shopping-lists", tags=["shopping-list-items"])


@router.post(
    "/{list_id}/items",
    response_model=ShoppingListItemResponse,
)
def create_or_consolidate_item(
    list_id: int,
    payload: ShoppingListItemCreateRequest,
    response: Response,
) -> ShoppingListItemResponse:
    service = ShoppingItemService()
    item, created = service.add_or_consolidate_item(
        list_id=list_id,
        name=payload.name,
        category=payload.category or "otros",
        quantity=payload.quantity,
        unit=payload.unit,
        notes=payload.notes,
    )
    response.status_code = 201 if created else 200
    return to_response(item)


@router.get("/{list_id}/items", response_model=list[ShoppingListItemResponse])
def list_items(list_id: int) -> list[ShoppingListItemResponse]:
    service = ShoppingItemService()
    items = service.list_items(list_id)
    return [to_response(item) for item in items]


@router.patch("/{list_id}/items/{item_id}", response_model=ShoppingListItemResponse)
def update_item(
    list_id: int, item_id: int, payload: ShoppingListItemUpdateRequest
) -> ShoppingListItemResponse:
    service = ShoppingItemService()
    item = service.edit_item(
        list_id=list_id,
        item_id=item_id,
        **payload.model_dump(exclude_unset=True),
    )
    if item is None:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return to_response(item)


@router.delete("/{list_id}/items/{item_id}", status_code=204)
def delete_item(list_id: int, item_id: int) -> None:
    service = ShoppingItemService()
    deleted = service.delete_item(list_id, item_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")


@router.patch(
    "/{list_id}/items/{item_id}/purchased",
    response_model=ShoppingListItemResponse,
)
def set_purchased_state(
    list_id: int, item_id: int, payload: SetPurchasedRequest
) -> ShoppingListItemResponse:
    service = ShoppingItemService()
    item = service.set_item_purchased_state(
        list_id=list_id, item_id=item_id, is_purchased=payload.is_purchased
    )
    if item is None:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return to_response(item)


@router.get("/{list_id}/shopping-mode", response_model=ShoppingModeResponse)
def get_shopping_mode(list_id: int) -> ShoppingModeResponse:
    service = ShoppingItemService()
    view = service.get_shopping_mode_view(list_id)

    return ShoppingModeResponse(
        total_items=view["total_items"],
        purchased_items=view["purchased_items"],
        pending_items=view["pending_items"],
        pending_groups=[
            ShoppingModeGroupResponse(
                category=category,
                items=[to_response(item) for item in items_in_category],
            )
            for category, items_in_category in view["pending_groups"]
        ],
        purchased_items_list=[
            to_response(item) for item in view["purchased_items_list"]
        ],
    )
