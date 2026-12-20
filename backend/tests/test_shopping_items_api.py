"""Tests de API para ítems de lista de compras (SHOP-102)."""

ITEMS_URL = "/api/v1/shopping-lists/{}/items"
LISTS_URL = "/api/v1/shopping-lists"


def _create_list(client, name="Lista"):
    return client.post(LISTS_URL, json={"name": name})


def _add_item(client, list_id, payload):
    return client.post(ITEMS_URL.format(list_id), json=payload)


# --- CA-01: Alta mínima ---

def test_post_minimal_item_defaults(client):
    _create_list(client)
    response = _add_item(client, 1, {"name": "Desodorante"})

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Desodorante"
    assert body["normalized_name"] == "desodorante"
    assert body["category"] == "otros"
    assert body["quantity"] is None
    assert body["unit"] is None
    assert body["notes"] is None
    assert body["supply_id"] is None
    assert body["is_purchased"] is False
    assert body["purchased_at"] is None


# --- CA-02: Normalización y consolidación por nombre ---

def test_post_same_normalized_name_consolidates(client):
    _create_list(client)
    _add_item(client, 1, {"name": "  Leche  "})
    response = _add_item(client, 1, {"name": "leche"})

    assert response.status_code == 200  # consolidó, no creó línea nueva
    body = response.json()
    assert body["name"] == "Leche"  # el ítem existente conserva su nombre
    assert body["normalized_name"] == "leche"

    items = client.get(ITEMS_URL.format(1)).json()
    assert len(items) == 1  # una sola línea


# --- CA-03: Suma y conversión de unidades compatibles ---

def test_post_sum_converts_units(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche", "quantity": 500, "unit": "ml"})
    response = _add_item(client, 1, {"name": "leche", "quantity": 0.5, "unit": "l"})

    assert response.status_code == 200
    body = response.json()
    assert body["quantity"] == 1.0
    assert body["unit"] == "l"


# --- CA-04: Separación por nota distinta ---

def test_post_different_notes_separate_lines(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    response = _add_item(client, 1, {"name": "Leche", "notes": "deslactosada"})

    assert response.status_code == 201
    items = client.get(ITEMS_URL.format(1)).json()
    assert len(items) == 2
    notes = {item["notes"] for item in items}
    assert notes == {None, "deslactosada"}


# --- CA-05: Unidades incompatibles mantienen líneas separadas ---

def test_post_incompatible_units_separate_lines(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Queso", "quantity": 1, "unit": "u"})
    response = _add_item(client, 1, {"name": "Queso", "quantity": 250, "unit": "g"})

    assert response.status_code == 201
    items = client.get(ITEMS_URL.format(1)).json()
    assert len(items) == 2
    units = {item["unit"] for item in items}
    assert units == {"u", "g"}


# --- CA-06: Edición recalcula normalized_name y limpia quantity/unit ---

def test_patch_rename_recalculates_normalized_name(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]

    response = client.patch(
        f"{LISTS_URL}/1/items/{item_id}", json={"name": "Leche descremada"}
    )
    assert response.status_code == 200
    assert response.json()["normalized_name"] == "leche descremada"


def test_patch_clear_quantity_clears_unit(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche", "quantity": 500, "unit": "ml"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]

    response = client.patch(
        f"{LISTS_URL}/1/items/{item_id}", json={"quantity": None}
    )
    assert response.status_code == 200
    assert response.json()["quantity"] is None
    assert response.json()["unit"] is None


# --- CA-07: Eliminación ---

def test_delete_removes_item(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]

    response = client.delete(f"{LISTS_URL}/1/items/{item_id}")
    assert response.status_code == 204

    items = client.get(ITEMS_URL.format(1)).json()
    assert items == []


# --- CA-08: Inmutabilidad en completed/canceled ---

def test_post_on_canceled_list_returns_409(client):
    _create_list(client)
    client.patch(f"{LISTS_URL}/1", json={"status": "canceled"})

    response = _add_item(client, 1, {"name": "Leche"})
    assert response.status_code == 409


def test_patch_on_canceled_list_returns_409(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]
    client.patch(f"{LISTS_URL}/1", json={"status": "canceled"})

    response = client.patch(
        f"{LISTS_URL}/1/items/{item_id}", json={"name": "Leche modificada"}
    )
    assert response.status_code == 409


def test_delete_on_canceled_list_returns_409(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]
    client.patch(f"{LISTS_URL}/1", json={"status": "canceled"})

    response = client.delete(f"{LISTS_URL}/1/items/{item_id}")
    assert response.status_code == 409


# --- CA-09: Validaciones 422 ---

def test_post_quantity_zero_returns_422(client):
    _create_list(client)
    response = _add_item(client, 1, {"name": "Leche", "quantity": 0, "unit": "ml"})
    assert response.status_code == 422


def test_post_unit_without_quantity_returns_422(client):
    _create_list(client)
    response = _add_item(client, 1, {"name": "Leche", "unit": "ml"})
    assert response.status_code == 422


def test_post_blank_name_returns_422(client):
    _create_list(client)
    response = _add_item(client, 1, {"name": "   "})
    assert response.status_code == 422


def test_post_invalid_category_returns_422(client):
    _create_list(client)
    response = _add_item(
        client, 1, {"name": "Leche", "category": "electronica"}
    )
    assert response.status_code == 422


def test_post_notes_too_long_returns_422(client):
    _create_list(client)
    response = _add_item(client, 1, {"name": "Leche", "notes": "x" * 141})
    assert response.status_code == 422


def test_patch_unit_without_quantity_returns_422(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche", "quantity": 500, "unit": "ml"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]

    response = client.patch(
        f"{LISTS_URL}/1/items/{item_id}", json={"unit": "l"}
    )
    assert response.status_code == 422


# --- 404: existencia y aislamiento por hogar ---

def test_post_unknown_list_returns_404(client):
    response = _add_item(client, 999, {"name": "Leche"})
    assert response.status_code == 404


def test_patch_unknown_item_returns_404(client):
    _create_list(client)
    response = client.patch(f"{LISTS_URL}/1/items/999", json={"name": "Ghost"})
    assert response.status_code == 404


def test_patch_item_from_other_list_returns_404(client):
    _create_list(client, "Lista 1")
    _create_list(client, "Lista 2")
    _add_item(client, 1, {"name": "Leche"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]

    response = client.patch(
        f"{LISTS_URL}/2/items/{item_id}", json={"name": "Leche modificada"}
    )
    assert response.status_code == 404


def test_delete_unknown_item_returns_404(client):
    _create_list(client)
    response = client.delete(f"{LISTS_URL}/1/items/999")
    assert response.status_code == 404


# --- GET listado ---

def test_get_items_returns_list(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    _add_item(client, 1, {"name": "Pan"})

    response = client.get(ITEMS_URL.format(1))
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_items_unknown_list_returns_404(client):
    response = client.get(ITEMS_URL.format(999))
    assert response.status_code == 404


def test_patch_name_null_returns_422(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche", "quantity": 500, "unit": "ml"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]
    response = client.patch(f"{LISTS_URL}/1/items/{item_id}", json={"name": None})
    assert response.status_code == 422


def test_patch_category_null_returns_422(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche", "quantity": 500, "unit": "ml"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]
    response = client.patch(f"{LISTS_URL}/1/items/{item_id}", json={"category": None})
    assert response.status_code == 422


def test_patch_quantity_without_unit_defaults_to_u(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Desodorante"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]
    response = client.patch(f"{LISTS_URL}/1/items/{item_id}", json={"quantity": 2})
    assert response.status_code == 200
    assert response.json()["unit"] == "u"


def test_patch_quantity_without_unit_keeps_existing_unit(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche", "quantity": 500, "unit": "ml"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]
    response = client.patch(f"{LISTS_URL}/1/items/{item_id}", json={"quantity": 4})
    assert response.status_code == 200
    assert response.json()["unit"] == "ml"

def test_patch_category_updates(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = client.get(ITEMS_URL.format(1)).json()[0]["id"]
    response = client.patch(
        f"{LISTS_URL}/1/items/{item_id}",
        json={"name": "Leche descremada", "category": "lacteos_frescos"},
    )
    assert response.status_code == 200
    assert response.json()["category"] == "lacteos_frescos"
    assert response.json()["normalized_name"] == "leche descremada"