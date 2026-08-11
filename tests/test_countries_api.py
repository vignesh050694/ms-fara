from httpx import AsyncClient


async def _create_country(client: AsyncClient, name: str = "India") -> dict:
    response = await client.post("/api/v1/countries", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()


async def test_create_country_returns_created_resource(client: AsyncClient) -> None:
    country = await _create_country(client)

    assert country["id"] > 0
    assert country["name"] == "India"
    assert "created_at" in country
    assert "updated_at" in country


async def test_create_country_rejects_duplicate_name(client: AsyncClient) -> None:
    await _create_country(client)

    response = await client.post("/api/v1/countries", json={"name": "India"})

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


async def test_create_country_rejects_empty_name(client: AsyncClient) -> None:
    response = await client.post("/api/v1/countries", json={"name": ""})

    assert response.status_code == 422


async def test_list_countries_paginates_and_reports_total(client: AsyncClient) -> None:
    await _create_country(client, name="first")
    await _create_country(client, name="second")

    response = await client.get("/api/v1/countries", params={"limit": 1, "offset": 1})

    assert response.status_code == 200
    assert [country["name"] for country in response.json()] == ["second"]
    assert response.headers["x-total-count"] == "2"


async def test_read_missing_country_returns_404(client: AsyncClient) -> None:
    response = await client.get("/api/v1/countries/999")

    assert response.status_code == 404


async def test_update_country_applies_partial_changes(client: AsyncClient) -> None:
    country = await _create_country(client)

    response = await client.patch(f"/api/v1/countries/{country['id']}", json={"name": "Bharat"})

    assert response.status_code == 200
    assert response.json()["name"] == "Bharat"
    assert response.json()["id"] == country["id"]


async def test_update_country_rejects_name_taken_by_another_country(client: AsyncClient) -> None:
    await _create_country(client, name="first")
    second = await _create_country(client, name="second")

    response = await client.patch(f"/api/v1/countries/{second['id']}", json={"name": "first"})

    assert response.status_code == 409


async def test_delete_country_removes_it(client: AsyncClient) -> None:
    country = await _create_country(client)

    delete_response = await client.delete(f"/api/v1/countries/{country['id']}")
    read_response = await client.get(f"/api/v1/countries/{country['id']}")

    assert delete_response.status_code == 204
    assert read_response.status_code == 404


async def test_delete_missing_country_returns_404(client: AsyncClient) -> None:
    response = await client.delete("/api/v1/countries/999")

    assert response.status_code == 404


async def test_create_after_hard_delete_reuses_name(client: AsyncClient) -> None:
    country = await _create_country(client, name="Reuse")
    await client.delete(f"/api/v1/countries/{country['id']}")

    response = await client.post("/api/v1/countries", json={"name": "Reuse"})

    assert response.status_code == 201
    assert response.json()["name"] == "Reuse"
