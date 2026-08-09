from httpx import AsyncClient


async def _create_item(client: AsyncClient, name: str = "widget", quantity: int = 3) -> dict:
    response = await client.post("/api/v1/items", json={"name": name, "quantity": quantity})
    assert response.status_code == 201
    return response.json()


async def test_create_item_returns_created_resource(client: AsyncClient) -> None:
    item = await _create_item(client)

    assert item["id"] > 0
    assert item["name"] == "widget"
    assert item["quantity"] == 3


async def test_create_item_rejects_duplicate_name(client: AsyncClient) -> None:
    await _create_item(client)

    response = await client.post("/api/v1/items", json={"name": "widget"})

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


async def test_create_item_rejects_negative_quantity(client: AsyncClient) -> None:
    response = await client.post("/api/v1/items", json={"name": "bad", "quantity": -1})

    assert response.status_code == 422


async def test_list_items_paginates_and_reports_total(client: AsyncClient) -> None:
    await _create_item(client, name="first")
    await _create_item(client, name="second")

    response = await client.get("/api/v1/items", params={"limit": 1, "offset": 1})

    assert response.status_code == 200
    assert [item["name"] for item in response.json()] == ["second"]
    assert response.headers["x-total-count"] == "2"


async def test_read_missing_item_returns_404(client: AsyncClient) -> None:
    response = await client.get("/api/v1/items/999")

    assert response.status_code == 404


async def test_update_item_applies_partial_changes(client: AsyncClient) -> None:
    item = await _create_item(client)

    response = await client.patch(f"/api/v1/items/{item['id']}", json={"quantity": 10})

    assert response.status_code == 200
    assert response.json()["quantity"] == 10
    assert response.json()["name"] == "widget"


async def test_update_item_rejects_name_taken_by_another_item(client: AsyncClient) -> None:
    await _create_item(client, name="first")
    second = await _create_item(client, name="second")

    response = await client.patch(f"/api/v1/items/{second['id']}", json={"name": "first"})

    assert response.status_code == 409


async def test_delete_item_removes_it(client: AsyncClient) -> None:
    item = await _create_item(client)

    delete_response = await client.delete(f"/api/v1/items/{item['id']}")
    read_response = await client.get(f"/api/v1/items/{item['id']}")

    assert delete_response.status_code == 204
    assert read_response.status_code == 404
