import datetime

NEW_LIST_URL = "/api/v1/shopping-lists"


def test_post_creates_open_list_with_custom_name(client):
    response = client.post(
        NEW_LIST_URL, json={"name": "Super", "store_type": "Verduleria"}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Super"
    assert body["store_type"] == "Verduleria"
    assert body["status"] == "open"
    assert body["is_primary"] is False
    assert body["completed_at"] is None


def test_post_blank_name_autogenerates_date_name(client):
    today = datetime.date.today()

    response = client.post(NEW_LIST_URL, json={"name": "   "})

    assert response.status_code == 201
    assert response.json()["name"] == f"Compra {today.day:02d}/{today.month:02d}"


def test_get_lists_filters_by_status(client):
    client.post(NEW_LIST_URL, json={"name": "Super"})
    client.patch(f"{NEW_LIST_URL}/1", json={"status": "canceled"})
    client.post(NEW_LIST_URL, json={"name": "Verduleria"})

    all_lists = client.get(NEW_LIST_URL).json()
    assert len(all_lists) == 2

    open_lists = client.get(NEW_LIST_URL, params={"status": "open"}).json()
    assert [item["name"] for item in open_lists] == ["Verduleria"]

    canceled = client.get(NEW_LIST_URL, params={"status": "canceled"}).json()
    assert [item["name"] for item in canceled] == ["Super"]


def test_get_primary_creates_open_primary_when_household_empty(client):
    response = client.get(f"{NEW_LIST_URL}/primary")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "open"
    assert body["is_primary"] is True
    assert body["completed_at"] is None

    again = client.get(f"{NEW_LIST_URL}/primary")
    assert again.json()["id"] == body["id"]


def test_get_primary_promotes_oldest_open_without_primary(client):
    client.post(NEW_LIST_URL, json={"name": "First"})
    client.post(NEW_LIST_URL, json={"name": "Second"})

    response = client.get(f"{NEW_LIST_URL}/primary")

    assert response.json()["is_primary"] is True
    lists = {item["name"]: item for item in client.get(NEW_LIST_URL).json()}
    assert lists["First"]["is_primary"] is True
    assert lists["Second"]["is_primary"] is False


def test_patch_is_primary_true_demotes_previous_primary(client):
    client.post(NEW_LIST_URL, json={"name": "First"})
    client.post(NEW_LIST_URL, json={"name": "Second"})
    assert client.get(f"{NEW_LIST_URL}/primary").json()["name"] == "First"

    response = client.patch(f"{NEW_LIST_URL}/2", json={"is_primary": True})

    assert response.status_code == 200
    assert response.json()["is_primary"] is True
    lists = {item["name"]: item for item in client.get(NEW_LIST_URL).json()}
    assert lists["First"]["is_primary"] is False
    assert lists["Second"]["is_primary"] is True


def test_patch_renames_and_updates_store_type(client):
    client.post(NEW_LIST_URL, json={"name": "Super"})

    response = client.patch(
        f"{NEW_LIST_URL}/1", json={"name": "Super weekend", "store_type": "Farmacia"}
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Super weekend"
    assert response.json()["store_type"] == "Farmacia"


def test_patch_trims_name_and_treats_blank_store_type_as_omitted(client):
    client.post(NEW_LIST_URL, json={"name": "Super", "store_type": "Verduleria"})

    response = client.patch(
        f"{NEW_LIST_URL}/1", json={"name": "  Super 2  ", "store_type": "   "}
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Super 2"
    assert response.json()["store_type"] == "Verduleria"


def test_patch_blank_name_returns_422(client):
    client.post(NEW_LIST_URL, json={"name": "Super"})

    response = client.patch(f"{NEW_LIST_URL}/1", json={"name": "   "})

    assert response.status_code == 422


def test_patch_status_open_returns_422(client):
    client.post(NEW_LIST_URL, json={"name": "Super"})

    response = client.patch(f"{NEW_LIST_URL}/1", json={"status": "open"})

    assert response.status_code == 422


def test_patch_on_canceled_list_returns_409(client):
    client.post(NEW_LIST_URL, json={"name": "Super"})
    client.patch(f"{NEW_LIST_URL}/1", json={"status": "canceled"})

    renamed = client.patch(f"{NEW_LIST_URL}/1", json={"name": "New name"})
    marked = client.patch(f"{NEW_LIST_URL}/1", json={"is_primary": True})
    recanceled = client.patch(f"{NEW_LIST_URL}/1", json={"status": "canceled"})

    assert renamed.status_code == 409
    assert marked.status_code == 409
    assert recanceled.status_code == 409
    assert client.get(NEW_LIST_URL).json()[0]["name"] == "Super"


def test_cancel_primary_clears_is_primary_and_hides_from_open(client):
    client.post(NEW_LIST_URL, json={"name": "Target"})
    assert client.get(f"{NEW_LIST_URL}/primary").json()["is_primary"] is True

    response = client.patch(f"{NEW_LIST_URL}/1", json={"status": "canceled"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "canceled"
    assert body["is_primary"] is False
    assert body["completed_at"] is None
    open_lists = client.get(NEW_LIST_URL, params={"status": "open"}).json()
    assert open_lists == []


def test_patch_unknown_list_returns_404(client):
    response = client.patch(f"{NEW_LIST_URL}/999", json={"name": "Ghost"})

    assert response.status_code == 404
