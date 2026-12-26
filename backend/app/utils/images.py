"""Image validation and conversion. Every uploaded image is decoded and re-encoded before use."""

from __future__ import annotations

import io
import warnings
from dataclasses import dataclass

from fastapi import UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import get_settings
from app.core.exceptions import InvalidInputError

ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP")
MAX_PIXELS = 50_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


@dataclass(frozen=True, slots=True)
class CleanImage:
    data: bytes
    width: int
    height: int


def read_upload(upload: UploadFile) -> bytes:
    """Read at most the allowed size, whatever Content-Length claims."""
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = upload.file.read(limit + 1)
    if not data:
        raise InvalidInputError("The uploaded file is empty.", code="empty_file")
    if len(data) > limit:
        raise InvalidInputError(
            f"Images can be up to {get_settings().max_upload_mb} MB. Choose a smaller file.", code="file_too_large"
        )
    return data


def open_image(data: bytes) -> Image.Image:
    """Decode by content (never by extension or declared type) and apply the camera orientation."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(io.BytesIO(data), formats=ALLOWED_FORMATS)
            image.load()
        return ImageOps.exif_transpose(image)
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise InvalidInputError(
            "This image has too many pixels. Choose a smaller one.", code="image_too_large"
        ) from exc
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise InvalidInputError(
            "This file is not a readable JPG, PNG or WebP image.", code="unsupported_image"
        ) from exc


def flatten(image: Image.Image, background: str = "#ffffff") -> Image.Image:
    if image.mode in ("RGBA", "LA", "P", "PA"):
        image = image.convert("RGBA")
        canvas = Image.new("RGBA", image.size, background)
        canvas.alpha_composite(image)
        image = canvas
    return image.convert("RGB")


def to_jpeg(image: Image.Image, quality: int = 92) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality, optimize=True)
    return buffer.getvalue()


def clean_photo(data: bytes, min_size: tuple[int, int], max_side: int = 1600) -> CleanImage:
    """Validate a photo and return it as a new JPEG with all metadata (including GPS) removed."""
    image = open_image(data)
    if image.width < min_size[0] or image.height < min_size[1]:
        raise InvalidInputError(
            f"This image is {image.width} x {image.height} pixels. It needs to be at least {min_size[0]} x {min_size[1]}.",
            code="image_too_small",
        )
    image = flatten(image)
    image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return CleanImage(to_jpeg(image), image.width, image.height)


def fit_jpeg(data: bytes, box: tuple[int, int], max_bytes: int) -> bytes:
    """Shrink a JPEG into `box` and lower quality until it fits in `max_bytes`."""
    image = Image.open(io.BytesIO(data)).convert("RGB")
    image.thumbnail(box, Image.Resampling.LANCZOS)
    for quality in (90, 82, 74, 66, 58, 50, 40):
        encoded = to_jpeg(image, quality)
        if len(encoded) <= max_bytes:
            break
    return encoded


def garment_for_model(data: bytes, size: tuple[int, int] = (768, 1024)) -> bytes:
    """Place a product image on a white 3:4 canvas, the framing try-on models expect."""
    image = flatten(open_image(data))
    fitted = ImageOps.pad(image, size, Image.Resampling.LANCZOS, color="#ffffff")
    return to_jpeg(fitted, 94)


def product_webp(data: bytes, size: tuple[int, int] = (900, 1200)) -> bytes:
    """Normalise an admin product upload to a 3:4 WebP, keeping transparency."""
    image = open_image(data)
    image = image.convert("RGBA" if image.mode in ("RGBA", "LA", "P", "PA") else "RGB")
    if image.width < 450 or image.height < 600:
        raise InvalidInputError("Product images need to be at least 450 x 600 pixels.", code="image_too_small")
    image = ImageOps.pad(
        image, size, Image.Resampling.LANCZOS, color=(0, 0, 0, 0) if image.mode == "RGBA" else image.getpixel((2, 2))
    )
    buffer = io.BytesIO()
    image.save(buffer, "WEBP", quality=86, method=5)
    return buffer.getvalue()
