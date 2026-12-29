"""圖片的解碼與轉檔。只處理記憶體裡的內容, 不碰資料庫與磁碟。"""

import warnings
from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

from .errors import PHOTO_INVALID
from .schema import PhotoSize

SIZES: tuple[PhotoSize, ...] = ("full", "128", "320", "640")
DISPLAY_MAX_EDGE = 2048
#: Pillow 認出的格式 → 副檔名與媒體類型。
_FORMATS = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
    "HEIF": ("heic", "image/heic"),
}

register_heif_opener()
# 像素多到會吃光記憶體的圖, Pillow 預設只警告; 這裡一律當成無效的照片。
warnings.simplefilter("error", Image.DecompressionBombWarning)


@dataclass(frozen=True)
class PreparedPhoto:
    original: bytes
    filename: str
    extension: str
    media_type: str
    #: 每個瀏覽尺寸的 WebP。
    rendered: dict[PhotoSize, bytes]


def _webp(image: Image.Image) -> bytes:
    output = BytesIO()
    image.save(output, "WEBP", quality=85, exact=True, method=4)
    return output.getvalue()


def _fit(image: Image.Image, edge: int) -> Image.Image:
    ratio = edge / max(image.size)
    dimensions = (max(1, round(image.width * ratio)), max(1, round(image.height * ratio)))
    # 分開縮放色彩與 alpha: 預乘 alpha 的整數往返會改變半透明區域的顏色。
    return Image.merge(
        "RGBA",
        tuple(channel.resize(dimensions, Image.Resampling.LANCZOS) for channel in image.split()),
    )


def _render(image: Image.Image, size: PhotoSize) -> bytes:
    if size == "full":
        return _webp(
            image if max(image.size) <= DISPLAY_MAX_EDGE else _fit(image, DISPLAY_MAX_EDGE)
        )
    edge = int(size)
    fitted = _fit(image, edge)
    canvas = Image.new("RGBA", (edge, edge), (0, 0, 0, 0))
    canvas.paste(fitted, ((edge - fitted.width) // 2, (edge - fitted.height) // 2))
    return _webp(canvas)


def _decode(data: bytes) -> tuple[Image.Image, str, str]:
    """依內容判斷格式 (不看檔名), 並照 EXIF 轉正。"""
    try:
        with Image.open(BytesIO(data)) as source:
            extension, media_type = _FORMATS[source.format or ""]
            image = ImageOps.exif_transpose(source).convert("RGBA")
    except (
        KeyError,
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as error:
        raise PHOTO_INVALID() from error
    return image, extension, media_type


def _clean_filename(filename: str | None, extension: str) -> str:
    """只留檔名本身: 有些瀏覽器會帶路徑, 控制字元會破壞下載的標頭。"""
    fallback = f"photo.{extension}"
    name = (filename or fallback).replace("\\", "/").rsplit("/", 1)[-1]
    return "".join(char for char in name if ord(char) >= 32 and ord(char) != 127)[:255] or fallback


def render_photo(data: bytes, size: PhotoSize) -> bytes:
    image, _, _ = _decode(data)
    with image:
        return _render(image, size)


def prepare_photo(data: bytes, filename: str | None) -> PreparedPhoto:
    image, extension, media_type = _decode(data)
    with image:
        rendered = {size: _render(image, size) for size in SIZES}
    return PreparedPhoto(
        original=data,
        filename=_clean_filename(filename, extension),
        extension=extension,
        media_type=media_type,
        rendered=rendered,
    )
