from httpx import AsyncClient


async def test_root_health_returns_ok(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "env": "test"}


async def test_versioned_health_returns_ok(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


async def test_readiness_reports_database_reachable(client: AsyncClient) -> None:
    response = await client.get("/api/v1/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "reachable"}


async def test_response_carries_request_id_header(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"x-request-id": "fixed-id"})

    assert response.headers["x-request-id"] == "fixed-id"
