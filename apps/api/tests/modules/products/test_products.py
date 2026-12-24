import re
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import text

from modules.products import service
from shared.db.session import engine
from tests.helpers import admin_headers, user_with

pytestmark = pytest.mark.integration


async def execute(sql: str, **params: Any) -> None:
    async with engine().begin() as connection:
        await connection.execute(text(sql), params)


async def create_brand(client, headers, name: str = "CHANEL") -> str:
    response = await client.post("/api/brands", headers=headers, json={"name": name})
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def form(brand_id: str, **fields: Any) -> dict[str, Any]:
    return {"name": "手袋", "brand_id": brand_id, "category": "包包", "cost_price": 3000, **fields}


async def create(client, headers, brand_id: str, **fields: Any) -> dict[str, Any]:
    response = await client.post("/api/products", headers=headers, json=form(brand_id, **fields))
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def find(client, headers, **params: Any) -> dict[str, Any]:
    response = await client.get("/api/products", headers=headers, params=params)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


async def suggest(client, headers, field: str, q: str = "") -> list[str]:
    params = {"field": field, "q": q}
    response = await client.get("/api/products/suggestions", headers=headers, params=params)
    return list(response.json()["values"])


async def test_creating_a_product_assigns_a_sku_and_records_who_did_it(client):
    admin = await admin_headers(client)
    brand = await create_brand(client, admin)
    user, headers = await user_with(client, admin, "mei", ["products:write"])

    # 流程欄位由系統決定, 呼叫端帶了也不採用。
    product = await create(client, headers, brand, status="sold", sku="injected")

    assert re.fullmatch(r"LX\d{8}[A-Z0-9]{5}", product["sku"])
    assert (product["status"], product["brand"]) == ("not_acquired", "CHANEL")
    assert (product["created_by"], product["updated_by"]) == (user["id"], None)
    # 還沒修改過的商品沒有最後修改日期。
    assert product["updated_at"] is None
    history = await client.get(f"/api/products/{product['id']}/history", headers=headers)
    [entry] = history.json()["items"]
    assert (entry["from_status"], entry["to_status"]) == (None, "not_acquired")
    assert (entry["action"], entry["reason"]) == ("create", None)
    assert (entry["changed_by"], entry["operator_name"]) == (user["id"], "mei")


def test_sku_uses_the_date_in_taipei(monkeypatch):
    monkeypatch.setattr(service, "utc_now", lambda: datetime(2026, 10, 27, 16, 1, tzinfo=UTC))
    monkeypatch.setattr(service.secrets, "choice", lambda _: "A")
    assert service.generate_sku() == "LX20261028AAAAA"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "  "),
        ("brand_id", "bad"),
        ("category", "未知"),
        ("cost_price", -1),
        ("cost_price", 1.5),
        ("cost_price", 2147483648),
        ("year", 0),
        ("year", 10000),
    ],
)
async def test_invalid_fields_are_rejected(client, field, value):
    headers = await admin_headers(client)
    brand = await create_brand(client, headers)

    response = await client.post(
        "/api/products", headers=headers, json=form(brand, **{field: value})
    )

    assert response.status_code == 422
    assert [item["field"] for item in response.json()["fields"]] == [field]


async def test_filters_can_be_combined_and_serial_numbers_may_repeat(client):
    headers = await admin_headers(client)
    brand = await create_brand(client, headers)
    other = await create_brand(client, headers, "Dior")
    await create(client, headers, other, serial_number="SAME")
    shoes = await create(
        client,
        headers,
        brand,
        name="鞋子",
        category="鞋子",
        serial_number="SAME",
        color="Dark Black",
        year=2026,
    )

    combined = await find(
        client,
        headers,
        keyword="鞋",
        brand_id=brand,
        category="鞋子",
        status="not_acquired",
        color="black",
        year=2026,
    )

    assert [item["id"] for item in combined["items"]] == [shoes["id"]]
    assert (await find(client, headers, keyword="same"))["total"] == 2
    assert (await find(client, headers, keyword=shoes["sku"].lower()))["total"] == 1
    assert (await find(client, headers, status="sold"))["total"] == 0
    # `%` 與 `_` 是一般文字, 不是萬用字元。
    assert (await find(client, headers, keyword="%"))["total"] == 0


async def test_products_are_listed_newest_first_without_gaps_between_pages(client):
    headers = await admin_headers(client)
    brand = await create_brand(client, headers)
    ids = [(await create(client, headers, brand))["id"] for _ in range(4)]
    await execute("UPDATE products SET created_at = '2026-01-01T00:00:00Z'")
    await execute(
        "UPDATE products SET created_at = '2026-01-02T00:00:00Z' WHERE id = CAST(:id AS uuid)",
        id=ids[0],
    )
    expected = [ids[0], *sorted(ids[1:], reverse=True)]

    first = await find(client, headers, limit=2)
    second = await find(client, headers, limit=2, cursor=first["next_cursor"])

    assert [item["id"] for item in first["items"] + second["items"]] == expected
    assert (first["total"], second["total"], second["next_cursor"]) == (4, 4, None)
    back = await find(client, headers, limit=2, cursor=second["prev_cursor"], direction="prev")
    assert [item["id"] for item in back["items"]] == expected[:2]


async def test_an_inactive_brand_is_only_allowed_on_products_that_already_use_it(client):
    headers = await admin_headers(client)
    brand = await create_brand(client, headers)
    other = await create_brand(client, headers, "Dior")
    product = await create(client, headers, brand)
    another = await create(client, headers, other)
    inactive = {"name": "CHANEL", "is_active": False}
    await client.put(f"/api/brands/{brand}", headers=headers, json=inactive)

    created = await client.post("/api/products", headers=headers, json=form(brand))
    switched = await client.put(
        f"/api/products/{another['id']}", headers=headers, json=form(brand)
    )
    kept = await client.put(
        f"/api/products/{product['id']}", headers=headers, json=form(brand, name="Updated")
    )

    assert (created.status_code, created.json()["code"]) == (409, "brands.inactive")
    assert (switched.status_code, switched.json()["code"]) == (409, "brands.inactive")
    assert (kept.json()["name"], kept.json()["sku"]) == ("Updated", product["sku"])
    assert kept.json()["updated_at"] is not None


async def test_a_brand_that_does_not_exist_is_rejected(client):
    headers = await admin_headers(client)
    missing = "11111111-1111-4111-8111-111111111111"

    response = await client.post("/api/products", headers=headers, json=form(missing))

    assert (response.status_code, response.json()["code"]) == (404, "brands.not_found")


async def test_a_sold_product_cannot_be_edited_or_deleted(client):
    headers = await admin_headers(client)
    brand = await create_brand(client, headers)
    product = await create(client, headers, brand)
    await execute("UPDATE products SET status = 'sold'")
    url = f"/api/products/{product['id']}"

    edited = await client.put(url, headers=headers, json=form(brand, name="Changed"))
    deleted = await client.delete(url, headers=headers)

    assert (edited.status_code, edited.json()["code"]) == (409, "products.sold_locked")
    assert (deleted.status_code, deleted.json()["code"]) == (409, "products.sold_locked")
    assert (await client.get(url, headers=headers)).json()["name"] == "手袋"


async def test_a_deleted_product_is_hidden_but_still_counts_as_using_its_brand(client):
    headers = await admin_headers(client)
    brand = await create_brand(client, headers)
    product = await create(client, headers, brand)
    url = f"/api/products/{product['id']}"

    assert (await client.delete(url, headers=headers)).status_code == 204

    for path in (url, f"{url}/history"):
        assert (await client.get(path, headers=headers)).status_code == 404
    assert (await client.put(url, headers=headers, json=form(brand))).status_code == 404
    assert (await find(client, headers))["total"] == 0
    removed = (await client.delete(f"/api/brands/{brand}", headers=headers)).json()
    assert (removed["in_use"], removed["is_active"]) == (True, False)


async def test_suggestions_match_part_of_the_value_and_rank_by_use(client):
    headers = await admin_headers(client)
    chanel = await create_brand(client, headers)
    dior = await create_brand(client, headers, "Dior")
    for brand, color in ((chanel, "Red"), (dior, "Blue"), (chanel, "Blue"), (dior, "Dark blue")):
        await create(client, headers, brand, color=color)

    assert (await suggest(client, headers, "color"))[0] == "Blue"
    assert sorted(await suggest(client, headers, "color", "BLUE")) == ["Blue", "Dark blue"]


async def test_suggestions_used_equally_often_put_the_most_recent_first(client):
    headers = await admin_headers(client)
    brand = await create_brand(client, headers)
    await create(client, headers, brand, model_name="Classic 25")
    await create(client, headers, brand, model_name="Classic 30")
    await execute(
        "UPDATE products SET updated_at = CASE model_name WHEN 'Classic 25'"
        " THEN timestamptz '2026-06-01' ELSE timestamptz '2026-01-01' END"
    )

    assert await suggest(client, headers, "model_name") == ["Classic 25", "Classic 30"]


async def test_suggestions_skip_deleted_products_blanks_and_anything_past_ten(client):
    headers = await admin_headers(client)
    brand = await create_brand(client, headers)
    removed = await create(client, headers, brand, color="Gone", model_name="")
    await client.delete(f"/api/products/{removed['id']}", headers=headers)
    for index in range(12):
        await create(client, headers, brand, serial_number=f"SN_{index:02d}", model_name=" ")

    assert await suggest(client, headers, "color") == []
    assert await suggest(client, headers, "model_name") == []
    assert len(await suggest(client, headers, "serial_number", "SN_")) == 10
    assert await suggest(client, headers, "serial_number", "S__0") == []


@pytest.mark.parametrize("query", ["field=cost_price", "field=name&q=" + "x" * 101])
async def test_suggestions_reject_other_fields_and_overlong_keywords(client, query):
    headers = await admin_headers(client)
    response = await client.get(f"/api/products/suggestions?{query}", headers=headers)
    assert response.status_code == 422
