from fastapi import APIRouter, HTTPException, Response

from src.application.shopping_item_service import (
    ShoppingItemService,
    ShoppingListItemNotFoundError,
)
from src.domain.shopping_list import ListNotOpenError
from src.presentation.shopping_item_schemas import (
    ShoppingListItemCreateRequest,
    ShoppingListItemUpdateRequest,
    ShoppingListItemResponse,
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
    try:
        item, created = service.add_or_consolidate_item(
            list_id=list_id,
            name=payload.name,
            category=payload.category or "otros",
            quantity=payload.quantity,
            unit=payload.unit,
            notes=payload.notes,
        )
    except ShoppingListItemNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ListNotOpenError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    response.status_code = 201 if created else 200
    return to_response(item)


@router.get("/{list_id}/items", response_model=list[ShoppingListItemResponse])
def list_items(list_id: int) -> list[ShoppingListItemResponse]:
    service = ShoppingItemService()
    try:
        items = service.list_items(list_id)
    except ShoppingListItemNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    return [to_response(item) for item in items]


@router.patch("/{list_id}/items/{item_id}", response_model=ShoppingListItemResponse)
def update_item(
    list_id: int, item_id: int, payload: ShoppingListItemUpdateRequest
) -> ShoppingListItemResponse:
    service = ShoppingItemService()
    try:
        item = service.edit_item(
            list_id=list_id,
            item_id=item_id,
            **payload.model_dump(exclude_unset=True),
        )
    except ShoppingListItemNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ListNotOpenError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if item is None:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return to_response(item)


@router.delete("/{list_id}/items/{item_id}", status_code=204)
def delete_item(list_id: int, item_id: int) -> None:
    service = ShoppingItemService()
    try:
        deleted = service.delete_item(list_id, item_id)
    except ShoppingListItemNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ListNotOpenError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
