"""Taxonomía central de errores de dominio y aplicación (módulo hoja sin imports de src)."""


class AppError(Exception):
    """Base class for all application and domain errors."""


class ListNotOpenError(AppError):
    """Raised when a list that is not open is mutated or transitioned."""


class EmptyCompletedListError(AppError):
    """Raised when attempting to complete a list with no purchased items."""


class ItemNotFoundError(AppError):
    """Raised when an item does not exist for the given list or household."""


class ShoppingListNotFoundError(AppError):
    """Raised when a shopping list does not exist for the household."""


class ShoppingListItemNotFoundError(AppError):
    """Raised when an item does not exist for the given list or household."""
