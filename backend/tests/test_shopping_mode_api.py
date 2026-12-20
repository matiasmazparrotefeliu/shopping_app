"""Tests de API para Modo Compra y marcado de compra (SHOP-103)."""

import time


ITEMS_URL = "/api/v1/shopping-lists/{}/items"
LISTS_URL = "/api/v1/shopping-lists"
PURCHASED_URL = LISTS_URL + "/{}/items/{}/purchased"
SHOPPING_MODE_URL = LISTS_URL + "/{}/shopping-mode"


def _create_list(client, name="Lista"):
    return client.post(LISTS_URL, json={"name": name})


def _add_item(client, list_id, payload):
    return client.post(ITEMS_URL.format(list_id), json=payload)


def _item_id(client, list_id):
    return client.get(ITEMS_URL.format(list_id)).json()[0]["id"]


def _set_list_completed(list_id):
    from src.infrastructure.db.session import SessionLocal
    from src.infrastructure.db.models import ShoppingList
    from src.domain.shopping_list import ShoppingListStatus

    with SessionLocal() as db:
        db.query(ShoppingList).filter(ShoppingList.id == list_id).update(
            {ShoppingList.status: ShoppingListStatus.completed.value}
        )
        db.commit()


# --- CA-01: Marcar comprado ---

def test_mark_purchased_sets_flags(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = _item_id(client, 1)

    response = client.patch(PURCHASED_URL.format(1, item_id), json={"is_purchased": True})
    assert response.status_code == 200
    body = response.json()
    assert body["is_purchased"] is True
    assert body["purchased_at"] is not None


# --- CA-02: Idempotencia al marcar ---

def test_mark_purchased_idempotent_keeps_purchased_at(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = _item_id(client, 1)

    first = client.patch(PURCHASED_URL.format(1, item_id), json={"is_purchased": True})
    first_at = first.json()["purchased_at"]

    second = client.patch(PURCHASED_URL.format(1, item_id), json={"is_purchased": True})
    assert second.status_code == 200
    assert second.json()["purchased_at"] == first_at


# --- CA-03: Desmarcar ---

def test_unmark_purchased_clears_purchased_at(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = _item_id(client, 1)

    client.patch(PURCHASED_URL.format(1, item_id), json={"is_purchased": True})
    response = client.patch(PURCHASED_URL.format(1, item_id), json={"is_purchased": False})
    assert response.status_code == 200
    body = response.json()
    assert body["is_purchased"] is False
    assert body["purchased_at"] is None


# --- CA-04: Agrupamiento por rubro ---

def test_shopping_mode_groups_pending_by_category(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Arroz", "category": "almacen"})
    _add_item(client, 1, {"name": "Azúcar", "category": "almacen"})
    _add_item(client, 1, {"name": "Leche", "category": "lacteos_frescos"})
    _add_item(client, 1, {"name": "Pan", "category": "panaderia"})
    _add_item(client, 1, {"name": "Detergente", "category": "limpieza"})

    response = client.get(SHOPPING_MODE_URL.format(1))
    assert response.status_code == 200
    body = response.json()

    groups = body["pending_groups"]
    categories = [g["category"] for g in groups]
    assert categories == ["almacen", "lacteos_frescos", "panaderia", "limpieza"]

    almacen_items = groups[0]["items"]
    assert [it["normalized_name"] for it in almacen_items] == ["arroz", "azúcar"]


def test_shopping_mode_excludes_categories_without_pending(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Arroz", "category": "almacen"})
    _add_item(client, 1, {"name": "Jabon", "category": "limpieza"})
    items = client.get(ITEMS_URL.format(1)).json()
    item_limpieza = items[1]["id"]
    client.patch(PURCHASED_URL.format(1, item_limpieza), json={"is_purchased": True})

    response = client.get(SHOPPING_MODE_URL.format(1))
    assert response.status_code == 200
    body = response.json()

    categories = [g["category"] for g in body["pending_groups"]]
    assert categories == ["almacen"]
    assert "limpieza" not in categories


# --- CA-05: Bloque de comprados y progreso ---

def test_shopping_mode_progress_and_purchased_block(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    _add_item(client, 1, {"name": "Pan"})
    items = client.get(ITEMS_URL.format(1)).json()
    item_a = items[0]["id"]
    item_b = items[1]["id"]

    client.patch(PURCHASED_URL.format(1, item_a), json={"is_purchased": True})
    time.sleep(0.001)
    client.patch(PURCHASED_URL.format(1, item_b), json={"is_purchased": True})

    response = client.get(SHOPPING_MODE_URL.format(1))
    assert response.status_code == 200
    body = response.json()

    assert body["total_items"] == 2
    assert body["purchased_items"] == 2
    assert body["pending_items"] == 0
    assert body["pending_groups"] == []

    purchased_ids = [it["id"] for it in body["purchased_items_list"]]
    assert purchased_ids == [item_b, item_a]  # ultimo marcado primero (purchased_at desc)


# --- CA-06: Bloqueo en listas cerradas ---

def test_mark_purchased_on_canceled_list_returns_409(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = _item_id(client, 1)
    client.patch(f"{LISTS_URL}/1", json={"status": "canceled"})

    response = client.patch(PURCHASED_URL.format(1, item_id), json={"is_purchased": True})
    assert response.status_code == 409

    response = client.patch(PURCHASED_URL.format(1, item_id), json={"is_purchased": False})
    assert response.status_code == 409


def test_mark_purchased_on_completed_list_returns_409(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = _item_id(client, 1)
    _set_list_completed(1)

    response = client.patch(PURCHASED_URL.format(1, item_id), json={"is_purchased": True})
    assert response.status_code == 409


# --- CA-07: Lectura en listas cerradas ---

def test_shopping_mode_on_closed_lists(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    _set_list_completed(1)

    response = client.get(SHOPPING_MODE_URL.format(1))
    assert response.status_code == 200
    body = response.json()
    assert body["total_items"] == 1

    client.patch(f"{LISTS_URL}/1", json={"status": "canceled"})
    response = client.get(SHOPPING_MODE_URL.format(1))
    assert response.status_code == 200


# --- CA-08: Aislamiento y 404 ---

def test_mark_purchased_unknown_list_returns_404(client):
    response = client.patch(PURCHASED_URL.format(999, 1), json={"is_purchased": True})
    assert response.status_code == 404


def test_mark_purchased_unknown_item_returns_404(client):
    _create_list(client)
    response = client.patch(PURCHASED_URL.format(1, 999), json={"is_purchased": True})
    assert response.status_code == 404


def test_mark_purchased_item_from_other_list_returns_404(client):
    _create_list(client, "Lista 1")
    _create_list(client, "Lista 2")
    _add_item(client, 1, {"name": "Leche"})
    item_id = _item_id(client, 1)

    response = client.patch(PURCHASED_URL.format(2, item_id), json={"is_purchased": True})
    assert response.status_code == 404


def test_shopping_mode_unknown_list_returns_404(client):
    response = client.get(SHOPPING_MODE_URL.format(999))
    assert response.status_code == 404


# --- 422: payload invalido ---

def test_mark_purchased_missing_is_purchased_returns_422(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = _item_id(client, 1)

    response = client.patch(PURCHASED_URL.format(1, item_id), json={})
    assert response.status_code == 422


def test_mark_purchased_non_boolean_is_purchased_returns_422(client):
    _create_list(client)
    _add_item(client, 1, {"name": "Leche"})
    item_id = _item_id(client, 1)

    response = client.patch(PURCHASED_URL.format(1, item_id), json={"is_purchased": "true"})
    assert response.status_code == 422
