from io import BytesIO
from typing import Any

import pytest
from PIL import Image

from modules.products.images import SIZES, prepare_photo, render_photo
from modules.products.schema import PhotoSize
from shared.errors import AppError

BLUE = (23, 100, 201)


def picture(image: Image.Image, format: str = "PNG", **options: Any) -> bytes:
    output = BytesIO()
    image.save(output, format, **options)
    return output.getvalue()


def opened(content: bytes) -> Image.Image:
    image = Image.open(BytesIO(content))
    assert image.format == "WEBP"
    assert not image.getexif()
    return image.convert("RGBA")


def close(actual: Any, expected: tuple[int, ...]) -> bool:
    return all(abs(a - b) <= 6 for a, b in zip(actual, expected, strict=True))


@pytest.mark.parametrize(
    ("format", "extension", "media_type"),
    [
        ("JPEG", "jpg", "image/jpeg"),
        ("PNG", "png", "image/png"),
        ("WEBP", "webp", "image/webp"),
        ("HEIF", "heic", "image/heic"),
    ],
)
def test_the_original_is_untouched_and_its_format_comes_from_the_content(
    format, extension, media_type
):
    data = picture(Image.new("RGB", (16, 12), "red"), format)
    photo = prepare_photo(data, "misleading.gif")
    assert (photo.original, photo.filename) == (data, "misleading.gif")
    assert (photo.extension, photo.media_type) == (extension, media_type)
    assert opened(photo.rendered["full"]).size == (16, 12)


@pytest.mark.parametrize("size", [(16, 8), (8, 16), (5120, 2560), (12, 12)])
def test_the_display_photo_limits_the_long_edge_without_enlarging_or_cropping(size):
    image = opened(prepare_photo(picture(Image.new("RGB", size, BLUE)), None).rendered["full"])
    ratio = min(1, 2048 / max(size))
    expected = tuple(max(1, round(edge * ratio)) for edge in size)
    assert image.size == expected
    assert image.getchannel("A").getbbox() == (0, 0, *expected)
    assert close(image.getpixel((expected[0] // 2, expected[1] // 2)), (*BLUE, 255))


@pytest.mark.parametrize("size", ["128", "320", "640"])
def test_a_preview_is_a_square_padded_with_transparency(size):
    image = opened(prepare_photo(picture(Image.new("RGB", (400, 200), BLUE)), None).rendered[size])
    edge = int(size)
    assert image.size == (edge, edge)
    assert image.getchannel("A").getbbox() == (0, edge // 4, edge, edge // 4 + edge // 2)
    assert close(image.getpixel((edge // 2, edge // 2)), (*BLUE, 255))


def test_a_rotated_phone_photo_is_shown_upright():
    exif = Image.Exif()
    exif[274] = 6
    data = picture(Image.new("RGB", (16, 8), "blue"), "JPEG", exif=exif)
    assert opened(prepare_photo(data, None).rendered["full"]).size == (8, 16)


def test_transparency_is_kept():
    source = Image.new("RGBA", (640, 320), (0, 0, 0, 0))
    source.paste((*BLUE, 128), (160, 80, 480, 240))
    image = opened(prepare_photo(picture(source), None).rendered["full"])
    pixel: Any = image.getpixel((320, 160))
    corner: Any = image.getpixel((0, 0))
    assert (pixel[3], corner[3]) == (128, 0)
    assert close(pixel[:3], BLUE)


def test_a_single_size_rendered_later_equals_the_one_made_at_upload():
    data = picture(Image.linear_gradient("L").resize((900, 300)))
    prepared = prepare_photo(data, None)
    sizes: tuple[PhotoSize, ...] = SIZES
    assert {size: render_photo(data, size) for size in sizes} == prepared.rendered


@pytest.mark.parametrize("data", [b"", b"fake.jpg", b"<svg></svg>"])
def test_content_that_is_not_a_photo_is_refused(data):
    with pytest.raises(AppError, match="photo_invalid"):
        prepare_photo(data, "photo.jpg")


def test_an_unsupported_image_format_is_refused():
    with pytest.raises(AppError, match="photo_invalid"):
        prepare_photo(picture(Image.new("RGB", (8, 8)), "GIF"), "photo.gif")


def test_a_photo_with_too_many_pixels_is_refused_before_decoding(monkeypatch):
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 100)
    with pytest.raises(AppError, match="photo_invalid"):
        prepare_photo(picture(Image.new("RGB", (11, 11))), None)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("C:\\fakepath\\photo.png\r\n", "photo.png"),
        ("../../photo.png", "photo.png"),
        ("原始　照片.png", "原始　照片.png"),
        (None, "photo.png"),
        ("\r\n", "photo.png"),
    ],
)
def test_the_download_name_has_no_path_or_control_characters(name, expected):
    assert prepare_photo(picture(Image.new("RGB", (4, 4))), name).filename == expected
