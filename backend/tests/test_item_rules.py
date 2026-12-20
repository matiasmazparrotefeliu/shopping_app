"""Tests unitarios de reglas puras de ítems (shared/item_rules)."""

from src.shared.item_rules import (
    normalize_item_name,
    normalize_notes,
    resolve_quantity_unit,
    units_compatible,
    sum_quantities,
    resolve_category_on_merge,
)


def test_normalize_item_name_lower_trim_collapse():
    assert normalize_item_name("  Leche  ") == "leche"
    assert normalize_item_name("LECHE   descremada") == "leche descremada"
    assert normalize_item_name("   ") == ""


def test_normalize_notes_trim_and_empty_to_none():
    assert normalize_notes("  descremada  ") == "descremada"
    assert normalize_notes("   ") is None
    assert normalize_notes(None) is None


def test_resolve_quantity_unit_defaults():
    assert resolve_quantity_unit(None, None) == (None, None)
    assert resolve_quantity_unit(2.0, None) == (2.0, "u")
    assert resolve_quantity_unit(2.0, "kg") == (2.0, "kg")
    assert resolve_quantity_unit(None, "kg") == (None, None)


def test_units_compatible_groups():
    assert units_compatible("g", "kg") is True
    assert units_compatible("kg", "g") is True
    assert units_compatible("ml", "l") is True
    assert units_compatible("l", "ml") is True
    assert units_compatible("u", "u") is True
    assert units_compatible("g", "ml") is False
    assert units_compatible("u", "g") is False


def test_sum_quantities_convert_to_preferred():
    q, u = sum_quantities(500.0, "g", 1.0, "kg")
    assert q == 1.5 and u == "kg"

    q, u = sum_quantities(500.0, "ml", 500.0, "ml")
    assert q == 1.0 and u == "l"

    q, u = sum_quantities(200.0, "g", 300.0, "g")
    assert q == 500.0 and u == "g"


def test_sum_quantities_only_one_has_quantity():
    assert sum_quantities(None, None, 3.0, "kg") == (3.0, "kg")
    assert sum_quantities(2.0, "u", None, None) == (2.0, "u")
    assert sum_quantities(None, None, None, None) == (None, None)


def test_resolve_category_on_merge():
    assert resolve_category_on_merge("otros", "lacteos_frescos") == "lacteos_frescos"
    assert resolve_category_on_merge("lacteos_frescos", "otros") == "lacteos_frescos"
    assert resolve_category_on_merge("otros", "otros") == "otros"
