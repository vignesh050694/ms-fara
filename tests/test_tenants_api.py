from httpx import AsyncClient


async def _create_tenant(
    client: AsyncClient,
    *,
    code: str = "ACME",
    name: str = "Acme Corp",
    tier: str | None = None,
    is_active: bool | None = None,
) -> dict:
    payload: dict = {"code": code, "name": name}
    if tier is not None:
        payload["tier"] = tier
    if is_active is not None:
        payload["is_active"] = is_active
    response = await client.post("/api/v1/tenants", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


async def test_create_tenant_returns_created_resource_with_defaults(client: AsyncClient) -> None:
    tenant = await _create_tenant(client)

    assert tenant["id"] > 0
    assert tenant["code"] == "ACME"
    assert tenant["name"] == "Acme Corp"
    assert tenant["tier"] == "FREE"
    assert tenant["is_active"] is True
    assert tenant["is_deleted"] is False
    assert tenant["created_by"] == "system"
    assert tenant["updated_by"] == "system"


async def test_create_tenant_normalizes_code_to_uppercase(client: AsyncClient) -> None:
    tenant = await _create_tenant(client, code="  acme  ")

    assert tenant["code"] == "ACME"


async def test_create_tenant_rejects_duplicate_code(client: AsyncClient) -> None:
    await _create_tenant(client, code="ACME")

    response = await client.post("/api/v1/tenants", json={"code": "acme", "name": "Other"})

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


async def test_create_tenant_rejects_invalid_tier(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/tenants", json={"code": "BAD", "name": "Bad", "tier": "DIAMOND"}
    )

    assert response.status_code == 422


async def test_list_tenants_paginates_and_reports_total(client: AsyncClient) -> None:
    await _create_tenant(client, code="FIRST", name="First")
    await _create_tenant(client, code="SECOND", name="Second")

    response = await client.get("/api/v1/tenants", params={"limit": 1, "offset": 1})

    assert response.status_code == 200
    assert [tenant["code"] for tenant in response.json()] == ["SECOND"]
    assert response.headers["x-total-count"] == "2"


async def test_list_tenants_excludes_soft_deleted(client: AsyncClient) -> None:
    kept = await _create_tenant(client, code="KEEP")
    deleted = await _create_tenant(client, code="GONE")
    await client.delete(f"/api/v1/tenants/{deleted['id']}")

    response = await client.get("/api/v1/tenants")

    assert response.status_code == 200
    codes = [tenant["code"] for tenant in response.json()]
    assert codes == ["KEEP"]
    assert response.headers["x-total-count"] == "1"
    assert kept["id"] == response.json()[0]["id"]


async def test_read_missing_tenant_returns_404(client: AsyncClient) -> None:
    response = await client.get("/api/v1/tenants/999")

    assert response.status_code == 404


async def test_read_soft_deleted_tenant_returns_404(client: AsyncClient) -> None:
    tenant = await _create_tenant(client)
    await client.delete(f"/api/v1/tenants/{tenant['id']}")

    response = await client.get(f"/api/v1/tenants/{tenant['id']}")

    assert response.status_code == 404


async def test_update_tenant_applies_partial_changes(client: AsyncClient) -> None:
    tenant = await _create_tenant(client)

    response = await client.patch(
        f"/api/v1/tenants/{tenant['id']}",
        json={"name": "Renamed", "is_active": False},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Renamed"
    assert body["is_active"] is False
    assert body["code"] == "ACME"
    assert body["updated_by"] == "system"


async def test_inactive_tenant_still_listed_and_readable(client: AsyncClient) -> None:
    tenant = await _create_tenant(client)
    await client.patch(f"/api/v1/tenants/{tenant['id']}", json={"is_active": False})

    get_response = await client.get(f"/api/v1/tenants/{tenant['id']}")
    list_response = await client.get("/api/v1/tenants")

    assert get_response.status_code == 200
    assert get_response.json()["is_active"] is False
    assert list_response.status_code == 200
    assert any(item["id"] == tenant["id"] for item in list_response.json())


async def test_update_tenant_rejects_code_taken_by_another_tenant(client: AsyncClient) -> None:
    await _create_tenant(client, code="FIRST")
    second = await _create_tenant(client, code="SECOND")

    response = await client.patch(f"/api/v1/tenants/{second['id']}", json={"code": "FIRST"})

    assert response.status_code == 409


async def test_delete_tenant_soft_deletes(client: AsyncClient) -> None:
    tenant = await _create_tenant(client)

    delete_response = await client.delete(f"/api/v1/tenants/{tenant['id']}")
    read_response = await client.get(f"/api/v1/tenants/{tenant['id']}")
    list_response = await client.get("/api/v1/tenants")

    assert delete_response.status_code == 204
    assert read_response.status_code == 404
    assert list_response.headers["x-total-count"] == "0"


async def test_delete_missing_tenant_returns_404(client: AsyncClient) -> None:
    response = await client.delete("/api/v1/tenants/999")

    assert response.status_code == 404


async def test_create_rejects_code_of_soft_deleted_tenant(client: AsyncClient) -> None:
    tenant = await _create_tenant(client, code="REUSE")
    await client.delete(f"/api/v1/tenants/{tenant['id']}")

    response = await client.post("/api/v1/tenants", json={"code": "REUSE", "name": "Again"})

    assert response.status_code == 409
