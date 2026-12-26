"""Tests de aceptación para SHOP-104: cierre, historial y duplicación de listas."""

LIST_URL = "/api/v1/shopping-lists"


def complete_url(list_id: int) -> str:
    return f"{LIST_URL}/{list_id}/complete"


def duplicate_url(list_id: int) -> str:
    return f"{LIST_URL}/{list_id}/duplicate"


def items_url(list_id: int) -> str:
    return f"{LIST_URL}/{list_id}/items"


def purchased_url(list_id: int, item_id: int) -> str:
    return f"{LIST_URL}/{list_id}/items/{item_id}/purchased"


def create_list(client, name: str) -> dict:
    return client.post(LIST_URL, json={"name": name}).json()


def add_item(client, list_id: int, name: str, quantity=None, unit=None) -> dict:
    payload: dict = {"name": name}
    if quantity is not None:
        payload["quantity"] = quantity
    if unit is not None:
        payload["unit"] = unit
    return client.post(items_url(list_id), json=payload).json()


def mark_purchased(client, list_id: int, item_id: int):
    return client.patch(
        purchased_url(list_id, item_id), json={"is_purchased": True}
    )


def close_list(client, list_id: int, move_unpurchased_to_next: bool = True):
    return client.post(
        complete_url(list_id),
        json={"move_unpurchased_to_next": move_unpurchased_to_next},
    )


def test_ca01_complete_valid_list(client):
    lst = create_list(client, "Compra semanal")
    item = add_item(client, lst["id"], "Pan", quantity=2, unit="u")
    mark_purchased(client, lst["id"], item["id"])

    resp = close_list(client, lst["id"], move_unpurchased_to_next=False)
    assert resp.status_code == 200
    body = resp.json()
    assert body["list"]["status"] == "completed"
    assert body["list"]["is_primary"] is False
    assert body["list"]["completed_at"] is not None
    assert body["moved_items_count"] == 0
    assert body["next_list_id"] is None


def test_ca02_complete_without_purchased_returns_422(client):
    lst = create_list(client, "Solo pendientes")
    add_item(client, lst["id"], "Leche", quantity=1, unit="u")

    resp = close_list(client, lst["id"], move_unpurchased_to_next=False)
    assert resp.status_code == 422

    # Estado sin cambios: la lista sigue open
    lists = client.get(LIST_URL).json()
    assert any(l["id"] == lst["id"] and l["status"] == "open" for l in lists)


def test_ca03_move_pending_with_consolidation(client):
    # Lista primaria destino con un ítem pendiente equivalente
    primary = client.get(f"{LIST_URL}/primary").json()
    add_item(client, primary["id"], "Manzanas", quantity=1, unit="u")

    origen = create_list(client, "Origen")
    pan = add_item(client, origen["id"], "Pan", quantity=1, unit="u")
    mark_purchased(client, origen["id"], pan["id"])  # al menos un comprado
    add_item(client, origen["id"], "Manzanas", quantity=2, unit="u")

    resp = close_list(client, origen["id"])
    assert resp.status_code == 200
    body = resp.json()
    assert body["moved_items_count"] == 1
    assert body["next_list_id"] == primary["id"]

    # Consolidación en la destino: 1 + 2 = 3
    dest_items = client.get(items_url(primary["id"])).json()
    manzanas = [it for it in dest_items if it["normalized_name"] == "manzanas"]
    assert len(manzanas) == 1
    assert manzanas[0]["quantity"] == 3

    # La lista cerrada conserva solo lo comprado (el pendiente se movió)
    origin_items = client.get(items_url(origen["id"])).json()
    assert len(origin_items) == 1
    assert origin_items[0]["name"] == "Pan"
    assert origin_items[0]["is_purchased"] is True


def test_ca04_complete_without_move_creates_no_list(client):
    lst = create_list(client, "Sin traslado")
    item = add_item(client, lst["id"], "Pan", quantity=1, unit="u")
    mark_purchased(client, lst["id"], item["id"])

    resp = close_list(client, lst["id"], move_unpurchased_to_next=False)
    assert resp.status_code == 200
    body = resp.json()
    assert body["moved_items_count"] == 0
    assert body["next_list_id"] is None

    # No se creó ninguna lista nueva
    lists = client.get(LIST_URL).json()
    assert len(lists) == 1


def test_ca05_reclose_returns_409(client):
    lst = create_list(client, "Para cerrar")
    item = add_item(client, lst["id"], "Pan", quantity=1, unit="u")
    mark_purchased(client, lst["id"], item["id"])
    close_list(client, lst["id"])

    resp = close_list(client, lst["id"])
    assert resp.status_code == 409

    # Una lista canceled tampoco se puede cerrar
    canceled = create_list(client, "Para cancelar")
    client.patch(f"{LIST_URL}/{canceled['id']}", json={"status": "canceled"})
    resp = close_list(client, canceled["id"])
    assert resp.status_code == 409


def test_ca06_history_ordered_desc(client):
    l1 = create_list(client, "A")
    i1 = add_item(client, l1["id"], "Pan", quantity=1, unit="u")
    mark_purchased(client, l1["id"], i1["id"])
    close_list(client, l1["id"])

    l2 = create_list(client, "B")
    i2 = add_item(client, l2["id"], "Leche", quantity=1, unit="u")
    mark_purchased(client, l2["id"], i2["id"])
    close_list(client, l2["id"])

    create_list(client, "C")  # open, no debe aparecer en historial

    resp = client.get(f"{LIST_URL}/history")
    assert resp.status_code == 200
    history = resp.json()
    assert len(history) == 2
    assert [h["status"] for h in history] == ["completed", "completed"]
    assert [h["id"] for h in history] == [l2["id"], l1["id"]]
    for h in history:
        assert set(h.keys()) >= {
            "id", "name", "store_type", "status", "completed_at",
            "purchased_items", "total_items",
        }
        assert h["completed_at"] is not None
        assert h["purchased_items"] == 1
        assert h["total_items"] == 1


def test_ca07_duplicate_to_new_list(client):
    src = create_list(client, "Origen cerrado")
    i1 = add_item(client, src["id"], "Pan", quantity=1, unit="u")
    mark_purchased(client, src["id"], i1["id"])
    add_item(client, src["id"], "Leche", quantity=2, unit="u")  # pendiente
    close_list(client, src["id"], move_unpurchased_to_next=False)

    resp = client.post(duplicate_url(src["id"]), json={"name": "Copia"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "open"
    assert body["name"] == "Copia"
    assert body["is_primary"] is False

    items = client.get(items_url(body["id"])).json()
    assert len(items) == 2
    for it in items:
        assert it["is_purchased"] is False
        assert it["purchased_at"] is None

    # Origen intacto
    origin_items = client.get(items_url(src["id"])).json()
    assert len(origin_items) == 2
    assert sum(1 for it in origin_items if it["is_purchased"]) == 1


def test_ca08_duplicate_to_existing_list(client):
    dst = create_list(client, "Destino")
    add_item(client, dst["id"], "Leche", quantity=1, unit="u")

    src = create_list(client, "Origen")
    i = add_item(client, src["id"], "Leche", quantity=2, unit="u")
    mark_purchased(client, src["id"], i["id"])
    close_list(client, src["id"], move_unpurchased_to_next=False)

    resp = client.post(
        duplicate_url(src["id"]), json={"target_list_id": dst["id"]}
    )
    assert resp.status_code == 200

    items = client.get(items_url(dst["id"])).json()
    leches = [it for it in items if it["normalized_name"] == "leche"]
    assert len(leches) == 1
    assert leches[0]["quantity"] == 3

    # Destino cerrado no puede recibir duplicados
    cerrado = create_list(client, "Cerrado")
    ci = add_item(client, cerrado["id"], "X", quantity=1, unit="u")
    mark_purchased(client, cerrado["id"], ci["id"])
    close_list(client, cerrado["id"])
    resp = client.post(
        duplicate_url(src["id"]), json={"target_list_id": cerrado["id"]}
    )
    assert resp.status_code == 409


def test_ca09_isolation_returns_404(client):
    assert client.post(complete_url(99999)).status_code == 404

    src = create_list(client, "O")
    i = add_item(client, src["id"], "X", quantity=1, unit="u")
    mark_purchased(client, src["id"], i["id"])
    close_list(client, src["id"])

    assert client.post(
        duplicate_url(src["id"]), json={"target_list_id": 99999}
    ).status_code == 404
