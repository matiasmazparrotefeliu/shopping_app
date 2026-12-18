from fastapi import APIRouter, HTTPException

from src.application.shopping_list_service import (
    ShoppingListNotFoundError,
    ShoppingListService,
)
from src.domain.shopping_list import ListNotOpenError, ShoppingListStatus
from src.presentation.shopping_list_schemas import (
    ShoppingListCreateRequest,
    ShoppingListResponse,
    ShoppingListUpdateRequest,
    to_response,
)

router = APIRouter(prefix="/api/v1/shopping-lists", tags=["shopping-lists"])


@router.get("", response_model=list[ShoppingListResponse])
def list_shopping_lists(
    status: ShoppingListStatus | None = None,
) -> list[ShoppingListResponse]:
    shopping_lists = ShoppingListService().get_lists(status=status)
    return [to_response(item) for item in shopping_lists]


@router.get("/primary", response_model=ShoppingListResponse)
def get_primary_shopping_list() -> ShoppingListResponse:
    return to_response(ShoppingListService().get_primary())


@router.post("", response_model=ShoppingListResponse, status_code=201)
def create_shopping_list(payload: ShoppingListCreateRequest) -> ShoppingListResponse:
    shopping_list = ShoppingListService().create(
        name=payload.name, store_type=payload.store_type
    )
    return to_response(shopping_list)


@router.patch("/{list_id}", response_model=ShoppingListResponse)
def update_shopping_list(
    list_id: int, payload: ShoppingListUpdateRequest
) -> ShoppingListResponse:
    service = ShoppingListService()
    has_field_updates = (
        payload.name is not None
        or payload.store_type is not None
        or payload.is_primary is not None
    )
    try:
        shopping_list = None
        if has_field_updates:
            shopping_list = service.update(
                list_id,
                name=payload.name,
                store_type=payload.store_type,
                is_primary=payload.is_primary,
            )
        if payload.status is not None:
            shopping_list = service.mark_canceled(list_id)
    except ShoppingListNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ListNotOpenError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return to_response(shopping_list)
