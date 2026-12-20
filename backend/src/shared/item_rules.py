"""Reglas puras para ítems de lista de compras (sin estado ni dependencias de infraestructura)."""

from typing import Literal


ItemCategoryLiteral = Literal[
    "almacen",
    "lacteos_frescos",
    "fiambres_quesos",
    "carniceria",
    "verduleria",
    "panaderia",
    "bebidas",
    "limpieza",
    "cuidado_personal",
    "otros",
]

ItemUnitLiteral = Literal["u", "g", "kg", "ml", "l"]

UNIT_GROUPS = {
    "u": {"u"},
    "g": {"g", "kg"},
    "kg": {"g", "kg"},
    "ml": {"ml", "l"},
    "l": {"ml", "l"},
}

PREFERRED_UNIT = {
    ("g", "kg"): "kg",
    ("kg", "g"): "kg",
    ("ml", "l"): "l",
    ("l", "ml"): "l",
}


def normalize_item_name(name: str) -> str:
    """Devuelve el nombre en minúsculas, con extremos y espacios internos colapsados."""
    return " ".join(name.strip().lower().split())


def normalize_notes(notes: str | None) -> str | None:
    """Recorta espacios; si queda vacía, devuelve None."""
    if notes is None:
        return None
    cleaned = notes.strip()
    return cleaned if cleaned else None


def resolve_quantity_unit(
    quantity: float | None, unit: str | None
) -> tuple[float | None, str | None]:
    """Resuelve la pareja (quantity, unit) aplicando los defaults del ticket.

    - Si no hay quantity, unit queda en None aunque se envíe una unidad.
    - Si hay quantity sin unit, se asume "u".
    """
    if quantity is None:
        return None, None
    if unit is None:
        return quantity, "u"
    return quantity, unit


def units_compatible(unit_a: str, unit_b: str) -> bool:
    """Indica si dos unidades pertenecen al mismo grupo convertible."""
    return unit_a in UNIT_GROUPS.get(unit_b, set())


def to_base_unit(quantity: float, unit: str) -> tuple[float, str]:
    """Convierte una cantidad a la unidad base de su grupo (g, ml, u)."""
    if unit == "kg":
        return quantity * 1000.0, "g"
    if unit == "l":
        return quantity * 1000.0, "ml"
    return quantity, unit


def from_base_to_preferred(quantity: float, base_unit: str, unit_a: str, unit_b: str) -> str:
    """Elige la unidad más legible para expresar el resultado de una suma."""
    if base_unit == "g" and units_compatible(unit_a, unit_b):
        return "kg" if quantity >= 1000.0 else "g"
    if base_unit == "ml" and units_compatible(unit_a, unit_b):
        return "l" if quantity >= 1000.0 else "ml"
    return "u"


def sum_quantities(
    q1: float | None, u1: str | None, q2: float | None, u2: str | None
) -> tuple[float | None, str | None]:
    """Suma dos cantidades normalizando unidades compatibles.

    Retorna (None, None) cuando ninguno tiene cantidad. Cuando solo uno tiene,
    conserva su cantidad y unidad. Cuando ambos tienen cantidades compatibles,
    suma en la unidad base y expresa el resultado en la unidad más legible.
    """
    if q1 is None and q2 is None:
        return None, None
    if q1 is None:
        return q2, u2
    if q2 is None:
        return q1, u1

    base_q1, base_u1 = to_base_unit(q1, u1)  # type: ignore[arg-type]
    base_q2, base_u2 = to_base_unit(q2, u2)  # type: ignore[arg-type]
    total = base_q1 + base_q2
    preferred = from_base_to_preferred(total, base_u1, u1, u2)
    if preferred == "kg":
        return round(total / 1000.0, 3), "kg"
    if preferred == "l":
        return round(total / 1000.0, 3), "l"
    return round(total, 3), preferred


def resolve_category_on_merge(existing_category: str, new_category: str) -> str:
    """Si el ítem existente es 'otros' y el nuevo aporta una categoría específica,
    se actualiza a esa categoría específica; de lo contrario se mantiene la existente."""
    if existing_category == "otros" and new_category != "otros":
        return new_category
    return existing_category
