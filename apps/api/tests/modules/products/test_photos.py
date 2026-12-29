import asyncio
from io import BytesIO
from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from sqlalchemy import text

from modules.products import photos
from shared import uploads
from shared.db.session import engine
from tests.helpers import admin_headers, scalar, user_with

pytestmark = pytest.mark.integration

MISSING = "11111111-1111-4111-8111-111111111111"


@pytest.fixture(autouse=True)
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(uploads, "ROOT", tmp_path)
    return tmp_path


def picture(format: str = "PNG", size: tuple[int, int] = (16, 8), color: str = "red") -> bytes:
    output = BytesIO()
    Image.new("RGB", size, color).save(output, format)
    return output.getvalue()


async def execute(sql: str, **params: Any) -> None:
    async with engine().begin() as connection:
        await connection.execute(text(sql), params)


async def create_product(client, headers) -> str:
    brand = await client.post("/api/brands", headers=headers, json={"name": "CHANEL"})
    form = {
        "name": "手袋",
        "brand_id": brand.json()["id"],
        "category": "包包",
        "cost_price": 3000,
    }
    response = await client.post("/api/products", headers=headers, json=form)
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def url(product: str, suffix: str = "") -> str:
    return f"/api/products/{product}/photos{suffix}"


async def upload(client, headers, product: str, *files: tuple[str, bytes]) -> Any:
    return await client.post(
        url(product), headers=headers, files=[("files", file) for file in files]
    )


async def uploaded(client, headers, product: str, *files: tuple[str, bytes]) -> list[Any]:
    response = await upload(client, headers, product, *files)
    assert response.status_code == 201, response.text
    items: list[Any] = response.json()["items"]
    return items


async def read(client, headers, photo: str, size: str) -> Any:
    return await client.get(
        f"/api/products/photos/{photo}/file", headers=headers, params={"size": size}
    )


def stored(root: Path) -> list[Path]:
    return [path for path in root.rglob("*") if path.is_file()]


@pytest.mark.parametrize(
    ("format", "filename", "media_type"),
    [
        ("PNG", "原始照片.png", "image/png"),
        ("JPEG", "phone.jpg", "image/jpeg"),
        ("WEBP", "phone.webp", "image/webp"),
        ("HEIF", "phone.heic", "image/heic"),
    ],
)
async def test_the_original_can_be_downloaded_byte_for_byte(client, format, filename, media_type):
    headers = await admin_headers(client)
    product = await create_product(client, headers)
    data = picture(format)

    [photo] = await uploaded(client, headers, product, (filename, data))

    assert (photo["is_main"], photo["has_original"]) == (True, True)
    download = await client.get(f"/api/products/photos/{photo['id']}/download", headers=headers)
    assert download.content == data
    assert download.headers["content-type"] == media_type
    assert download.headers["content-disposition"].startswith("attachment;")
    assert download.headers["cache-control"] == "private, no-store"
    assert download.headers["vary"] == "Cookie"


async def test_each_size_is_served_as_webp_and_not_cached(client, root):
    headers = await admin_headers(client)
    product = await create_product(client, headers)
    [photo] = await uploaded(client, headers, product, ("large.png", picture(size=(3000, 1500))))
    assert len(stored(root)) == 5

    for size, expected in [("full", (2048, 1024)), ("128", (128, 128)), ("640", (640, 640))]:
        response = await read(client, headers, photo["id"], size)
        assert response.headers["content-type"] == "image/webp"
        assert response.headers["cache-control"] == "private, no-store"
        assert Image.open(BytesIO(response.content)).size == expected
    assert (await read(client, headers, photo["id"], "256")).status_code == 422


async def test_photos_keep_the_upload_order_and_the_first_one_becomes_the_main(client):
    admin = await admin_headers(client)
    product = await create_product(client, admin)
    user, headers = await user_with(client, admin, "mei", ["products:write"])

    await uploaded(client, headers, product, ("a.png", picture()), ("b.png", picture()))
    items = await uploaded(client, headers, product, ("c.png", picture()))

    assert [(item["sort_order"], item["is_main"]) for item in items] == [
        (1, True),
        (2, False),
        (3, False),
    ]
    info = (await client.get(f"/api/products/{product}", headers=headers)).json()
    assert (info["main_photo_id"], info["updated_by"]) == (items[0]["id"], user["id"])
    assert (await client.get(url(product), headers=headers)).json()["items"] == items


async def test_choosing_another_main_photo_and_deleting_it(client):
    headers = await admin_headers(client)
    product = await create_product(client, headers)
    first, second, third = await uploaded(
        client, headers, product, *((f"{name}.png", picture()) for name in "abc")
    )

    chosen = await client.put(
        url(product, "/main"), headers=headers, json={"photo_id": third["id"]}
    )
    assert [item["is_main"] for item in chosen.json()["items"]] == [False, False, True]

    left = await client.delete(url(product, f"/{third['id']}"), headers=headers)
    assert [(item["id"], item["is_main"]) for item in left.json()["items"]] == [
        (first["id"], True),
        (second["id"], False),
    ]
    assert (await read(client, headers, third["id"], "full")).status_code == 404

    for photo in (first, second):
        left = await client.delete(url(product, f"/{photo['id']}"), headers=headers)
    assert left.json()["items"] == []
    assert await scalar("SELECT main_photo_id FROM products") is None


@pytest.mark.parametrize(
    ("files", "code"),
    [
        ([("empty.png", b"")], "products.photo_batch_size"),
        ([("a.png", picture()), ("b.png", b"not a photo")], "products.photo_invalid"),
        ([("big.png", b"x" * (photos.MAX_BATCH_BYTES + 1))], "products.photo_batch_size"),
        (
            [("a.png", b"x" * photos.MAX_BATCH_BYTES), ("b.png", b"x")],
            "products.photo_batch_size",
        ),
    ],
)
async def test_an_invalid_photo_rejects_the_whole_batch(client, root, files, code):
    headers = await admin_headers(client)
    product = await create_product(client, headers)

    response = await upload(client, headers, product, *files)

    assert (response.status_code, response.json()["code"]) == (422, code)
    assert (await client.get(url(product), headers=headers)).json()["items"] == []
    assert stored(root) == []


async def test_a_photo_of_another_product_cannot_be_changed(client):
    headers = await admin_headers(client)
    product = await create_product(client, headers)
    [photo] = await uploaded(client, headers, product, ("a.png", picture()))
    brand = await scalar("SELECT brand_id FROM products")
    form = {"name": "鞋", "brand_id": str(brand), "category": "鞋子", "cost_price": 1}
    other = (await client.post("/api/products", headers=headers, json=form)).json()["id"]

    choose = await client.put(url(other, "/main"), headers=headers, json={"photo_id": photo["id"]})
    delete = await client.delete(url(other, f"/{photo['id']}"), headers=headers)

    assert (choose.status_code, delete.status_code) == (404, 404)
    assert (await client.get(url(MISSING), headers=headers)).status_code == 404


async def test_photos_of_a_sold_product_can_only_be_viewed(client):
    headers = await admin_headers(client)
    product = await create_product(client, headers)
    first, second = await uploaded(
        client, headers, product, ("a.png", picture()), ("b.png", picture())
    )
    await execute("UPDATE products SET status = 'sold'")

    changes = [
        await upload(client, headers, product, ("c.png", picture())),
        await client.put(url(product, "/main"), headers=headers, json={"photo_id": second["id"]}),
        await client.delete(url(product, f"/{second['id']}"), headers=headers),
    ]

    assert [change.status_code for change in changes] == [409, 409, 409]
    assert (await read(client, headers, first["id"], "320")).status_code == 200
    download = await client.get(f"/api/products/photos/{first['id']}/download", headers=headers)
    assert download.status_code == 200


async def test_photos_of_a_deleted_product_cannot_be_read(client):
    headers = await admin_headers(client)
    product = await create_product(client, headers)
    [photo] = await uploaded(client, headers, product, ("a.png", picture()))
    await client.delete(f"/api/products/{product}", headers=headers)

    assert (await read(client, headers, photo["id"], "full")).status_code == 404
    download = await client.get(f"/api/products/photos/{photo['id']}/download", headers=headers)
    assert download.status_code == 404
    assert (await client.get(url(product), headers=headers)).status_code == 404


async def test_viewing_needs_read_and_changing_needs_write(client):
    admin = await admin_headers(client)
    product = await create_product(client, admin)
    [photo] = await uploaded(client, admin, product, ("a.png", picture()))
    _, outsider = await user_with(client, admin, "outsider", ["brands:read"])
    _, reader = await user_with(client, admin, "reader", ["products:read"])
    view: list[Any] = [
        ("GET", url(product), {}),
        ("GET", f"/api/products/photos/{photo['id']}/file", {}),
        ("GET", f"/api/products/photos/{photo['id']}/download", {}),
    ]
    change: list[Any] = [
        ("POST", url(product), {"files": [("files", ("a.png", picture()))]}),
        ("PUT", url(product, "/main"), {"json": {"photo_id": photo["id"]}}),
        ("DELETE", url(product, f"/{photo['id']}"), {}),
    ]

    async def statuses(headers: dict[str, str], calls: list[Any]) -> list[int]:
        return [
            (await client.request(method, path, headers=headers, **options)).status_code
            for method, path, options in calls
        ]

    assert await statuses({}, view + change) == [401] * 6
    assert await statuses(outsider, view + change) == [403] * 6
    assert await statuses(reader, view + change) == [200] * 3 + [403] * 3


async def test_a_missing_size_is_made_once_from_the_original(client, root):
    headers = await admin_headers(client)
    product = await create_product(client, headers)
    [photo] = await uploaded(client, headers, product, ("a.png", picture(size=(3000, 1500))))
    expected = {
        size: (await read(client, headers, photo["id"], size)).content for size in ("full", "128")
    }
    await execute(
        "UPDATE product_photos SET display_id = NULL, preview_128_id = NULL,"
        " preview_320_id = NULL, preview_640_id = NULL"
    )
    before = len(stored(root))

    responses = await asyncio.gather(*(read(client, headers, photo["id"], "128") for _ in range(4)))
    assert {response.content for response in responses} == {expected["128"]}
    assert len(stored(root)) == before + 1

    assert (await read(client, headers, photo["id"], "full")).content == expected["full"]
    assert len(stored(root)) == before + 2


async def test_an_old_photo_without_an_original_can_be_viewed_but_not_downloaded(client):
    headers = await admin_headers(client)
    product = await create_product(client, headers)
    [photo] = await uploaded(client, headers, product, ("a.png", picture(size=(600, 300))))
    await execute(
        "UPDATE product_photos SET original_id = NULL, original_filename = NULL,"
        " original_media_type = NULL, preview_320_id = NULL"
    )

    [listed] = (await client.get(url(product), headers=headers)).json()["items"]
    assert listed["has_original"] is False
    preview = await read(client, headers, photo["id"], "320")
    assert Image.open(BytesIO(preview.content)).size == (320, 320)
    download = await client.get(f"/api/products/photos/{photo['id']}/download", headers=headers)
    assert download.json()["code"] == "products.photo_original_unavailable"


async def test_a_photo_with_no_file_left_is_not_found(client, root):
    headers = await admin_headers(client)
    product = await create_product(client, headers)
    [photo] = await uploaded(client, headers, product, ("a.png", picture()))
    for path in stored(root):
        path.unlink()

    assert (await read(client, headers, photo["id"], "128")).status_code == 404
    download = await client.get(f"/api/products/photos/{photo['id']}/download", headers=headers)
    assert download.status_code == 404
