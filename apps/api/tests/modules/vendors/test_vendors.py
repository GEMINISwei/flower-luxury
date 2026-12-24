from typing import Any

import pytest
from sqlalchemy import text

from shared.db.session import engine
from tests.helpers import admin_headers

pytestmark = pytest.mark.integration


async def create(client, headers, name: str, note: str | None = None) -> dict[str, Any]:
    response = await client.post("/api/vendors", headers=headers, json={"name": name, "note": note})
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def items(client, headers, **params) -> list[dict[str, Any]]:
    response = await client.get("/api/vendors", headers=headers, params=params)
    found: list[dict[str, Any]] = response.json()["items"]
    return found


async def test_names_are_trimmed_unique_ignoring_case_and_sorted(client):
    headers = await admin_headers(client)
    await create(client, headers, " Zebra ", "note")
    buyer = await create(client, headers, "Buyer")

    duplicate = await client.post("/api/vendors", headers=headers, json={"name": "zebra"})
    renamed = await client.put(
        f"/api/vendors/{buyer['id']}",
        headers=headers,
        json={"name": "ZEBRA", "note": None, "is_active": True},
    )

    assert (duplicate.status_code, duplicate.json()["code"]) == (409, "vendors.name_exists")
    assert (renamed.status_code, renamed.json()["code"]) == (409, "vendors.name_exists")
    assert [(item["name"], item["note"]) for item in await items(client, headers)] == [
        ("Buyer", None),
        ("Zebra", "note"),
    ]


async def test_a_vendor_without_quotes_is_deleted(client):
    headers = await admin_headers(client)
    vendor = await create(client, headers, "Buyer")

    response = await client.delete(f"/api/vendors/{vendor['id']}", headers=headers)

    assert response.status_code == 200
    assert await items(client, headers, include_inactive=True) == []
    again = await client.delete(f"/api/vendors/{vendor['id']}", headers=headers)
    assert (again.status_code, again.json()["code"]) == (404, "vendors.not_found")


async def test_deleting_a_vendor_that_was_ever_quoted_deactivates_it(client):
    headers = await admin_headers(client)
    vendor = await create(client, headers, "Buyer")
    async with engine().begin() as connection:
        await connection.execute(text("UPDATE vendors SET has_quotes = true"))
    updated = await client.put(
        f"/api/vendors/{vendor['id']}",
        headers=headers,
        json={"name": "Renamed", "note": "new note", "is_active": True},
    )
    assert (updated.json()["has_quotes"], updated.json()["note"]) == (True, "new note")

    await client.delete(f"/api/vendors/{vendor['id']}", headers=headers)

    assert await items(client, headers) == []
    kept = await items(client, headers, include_inactive=True)
    assert [(item["name"], item["is_active"], item["has_quotes"]) for item in kept] == [
        ("Renamed", False, True)
    ]
