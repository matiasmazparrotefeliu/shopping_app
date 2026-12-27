from collections.abc import Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.shared.errors import (
    EmptyCompletedListError,
    ListNotOpenError,
    ShoppingListItemNotFoundError,
    ShoppingListNotFoundError,
)

_STATUS_BY_ERROR: list[tuple[type[Exception], int]] = [
    (ShoppingListNotFoundError, 404),
    (ShoppingListItemNotFoundError, 404),
    (ListNotOpenError, 409),
    (EmptyCompletedListError, 422),
]


def _make_handler(
    status_code: int,
) -> Callable[[Request, Exception], JSONResponse]:
    def handler(_request: Request, error: Exception) -> JSONResponse:
        return JSONResponse(status_code=status_code, content={"detail": str(error)})

    return handler


def register_domain_error_handlers(app: FastAPI) -> None:
    for error_class, status_code in _STATUS_BY_ERROR:
        app.add_exception_handler(error_class, _make_handler(status_code))
