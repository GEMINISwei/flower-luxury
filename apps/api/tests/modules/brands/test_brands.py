import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from sqlalchemy import Column, ForeignKey, Integer, Table, Uuid, insert

from shared.db.base import Base
from shared.db.session import engine
from tests.helpers import admin_headers

pytestmark = pytest.mark.integration


async def create(client, headers, name: str) -> dict[str, Any]:
    response = await client.post("/api/brands", headers=headers, json={"name": name})
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def names(client, headers, **params) -> list[str]:
    response = await client.get("/api/brands", headers=headers, params=params)
    return [item["name"] for item in response.json()["items"]]


@pytest.fixture
async def references(client) -> AsyncIterator[Table]:
    """一張參照品牌的資料表: 品牌模組不認得它, 規則一樣要成立。"""
    table = Table(
        "test_brand_references",
        Base.metadata,
        Column("id", Integer, primary_key=True),
        Column("brand_id", Uuid, ForeignKey("brands.id", ondelete="RESTRICT")),
    )
    async with engine().begin() as connection:
        await connection.run_sync(table.create)
    yield table
    async with engine().begin() as connection:
        await connection.run_sync(table.drop)
    Base.metadata.remove(table)


async def test_names_are_trimmed_unique_ignoring_case_and_sorted(client):
    headers = await admin_headers(client)
    await create(client, headers, " Dior ")
    chanel = await create(client, headers, "CHANEL")

    duplicate = await client.post("/api/brands", headers=headers, json={"name": "dior"})
    renamed = await client.put(
        f"/api/brands/{chanel['id']}", headers=headers, json={"name": "DIOR", "is_active": True}
    )

    assert (duplicate.status_code, duplicate.json()["code"]) == (409, "brands.name_exists")
    assert (renamed.status_code, renamed.json()["code"]) == (409, "brands.name_exists")
    assert await names(client, headers) == ["CHANEL", "Dior"]


async def test_blank_names_are_rejected(client):
    headers = await admin_headers(client)

    response = await client.post("/api/brands", headers=headers, json={"name": "  "})

    assert response.status_code == 422


async def test_inactive_brands_are_listed_only_on_request(client):
    headers = await admin_headers(client)
    brand = await create(client, headers, "Dior")
    await client.put(
        f"/api/brands/{brand['id']}", headers=headers, json={"name": "Dior", "is_active": False}
    )

    assert await names(client, headers) == []
    assert await names(client, headers, include_inactive=True) == ["Dior"]


async def test_an_unused_brand_is_deleted(client):
    headers = await admin_headers(client)
    brand = await create(client, headers, "Dior")

    response = await client.delete(f"/api/brands/{brand['id']}", headers=headers)

    assert response.json()["in_use"] is False
    assert await names(client, headers, include_inactive=True) == []
    again = await client.delete(f"/api/brands/{brand['id']}", headers=headers)
    assert (again.status_code, again.json()["code"]) == (404, "brands.not_found")


async def test_deleting_a_referenced_brand_deactivates_it(client, references):
    headers = await admin_headers(client)
    brand = await create(client, headers, "Dior")
    async with engine().begin() as connection:
        await connection.execute(insert(references).values(id=1, brand_id=uuid.UUID(brand["id"])))
    listed = (await client.get("/api/brands", headers=headers)).json()["items"]
    assert listed[0]["in_use"] is True

    removed = await client.delete(f"/api/brands/{brand['id']}", headers=headers)

    assert removed.status_code == 200
    assert (removed.json()["in_use"], removed.json()["is_active"]) == (True, False)
    assert await names(client, headers, include_inactive=True) == ["Dior"]
    restored = await client.put(
        f"/api/brands/{brand['id']}", headers=headers, json={"name": "Dior", "is_active": True}
    )
    assert (restored.json()["in_use"], restored.json()["is_active"]) == (True, True)
