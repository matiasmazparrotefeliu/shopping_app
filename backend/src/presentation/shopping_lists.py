from fastapi import APIRouter, Body, HTTPException, Response

from src.application.shopping_item_service import ShoppingItemService
from src.application.shopping_list_service import (
    ShoppingListNotFoundError,
    ShoppingListService,
)
from src.application.shopping_list_lifecycle_service import (
    ShoppingListLifecycleService,
)
from src.domain.shopping_list import (
    EmptyCompletedListError,
    ListNotOpenError,
    ShoppingListStatus,
)
from src.shared.shopping_mode_rules import summarize_progress
from src.presentation.shopping_list_schemas import (
    CompleteListRequest,
    CompleteListResponse,
    DuplicateListRequest,
    HistoryListSummaryResponse,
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


@router.post("/{list_id}/complete", response_model=CompleteListResponse)
def complete_shopping_list(
    list_id: int,
    payload: CompleteListRequest | None = Body(default=None),
) -> CompleteListResponse:
    move_unpurchased_to_next = (
        payload.move_unpurchased_to_next if payload is not None else True
    )
    service = ShoppingListLifecycleService()
    try:
        closed, moved_items_count, next_list_id = service.complete_list(
            list_id, move_unpurchased_to_next=move_unpurchased_to_next
        )
    except ShoppingListNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ListNotOpenError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except EmptyCompletedListError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return CompleteListResponse(
        list=to_response(closed),
        moved_items_count=moved_items_count,
        next_list_id=next_list_id,
    )


@router.get("/history", response_model=list[HistoryListSummaryResponse])
def get_shopping_history() -> list[HistoryListSummaryResponse]:
    service = ShoppingListLifecycleService()
    item_service = ShoppingItemService()
    result: list[HistoryListSummaryResponse] = []
    for shopping_list in service.get_history():
        items = item_service.list_items(shopping_list.id)
        total, purchased, _pending = summarize_progress(items)
        result.append(
            HistoryListSummaryResponse(
                id=shopping_list.id,
                name=shopping_list.name,
                store_type=shopping_list.store_type,
                status=shopping_list.status,
                completed_at=shopping_list.completed_at,
                purchased_items=purchased,
                total_items=total,
            )
        )
    return result


@router.post("/{list_id}/duplicate", response_model=ShoppingListResponse)
def duplicate_shopping_list(
    list_id: int,
    response: Response,
    payload: DuplicateListRequest | None = Body(default=None),
) -> ShoppingListResponse:
    if payload is None:
        payload = DuplicateListRequest()
    service = ShoppingListLifecycleService()
    try:
        target = service.duplicate_list(
            list_id,
            name=payload.name,
            store_type=payload.store_type,
            target_list_id=payload.target_list_id,
        )
        response.status_code = 201 if payload.target_list_id is None else 200
    except ShoppingListNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ListNotOpenError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return to_response(target)
