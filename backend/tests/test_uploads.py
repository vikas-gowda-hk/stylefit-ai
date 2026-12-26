"""Upload validation and image handling."""

import io

import pytest
from PIL import Image

from app.ai import photo_checks
from app.core.exceptions import InvalidInputError
from app.models import GarmentArea
from app.utils import images
from tests.conftest import picture


@pytest.fixture
def validate(client, auth):
    def _validate(data: bytes, name="me.jpg", mime="image/jpeg"):
        return client.post(
            "/api/tryon/validate-photo",
            headers=auth,
            data={"garment_area": "upper_body"},
            files={"photo": (name, data, mime)},
        )

    return _validate


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_supported_formats(validate, fmt):
    body = validate(picture(fmt=fmt)).json()
    assert body == {"ok": True, "width": 768, "height": 1024, "checks": []}


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"", "empty_file"),
        (b"MZ\x90\x00 pretending to be a photo", "unsupported_image"),
        (b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>", "unsupported_image"),
        (picture()[:2000], "unsupported_image"),
        (picture(fmt="GIF"), "unsupported_image"),
        (picture(200, 300), "image_too_small"),
        (b"\xff\xd8" + b"0" * (10 * 1024 * 1024 + 1), "file_too_large"),
    ],
    ids=["empty", "executable", "svg", "truncated", "gif", "tiny", "huge"],
)
def test_invalid_uploads(validate, data, code):
    response = validate(data)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == code


def test_pixel_bombs_are_refused():
    buffer = io.BytesIO()
    Image.new("1", (12_000, 12_000)).save(buffer, "PNG")
    assert len(buffer.getvalue()) < 200_000
    with pytest.raises(InvalidInputError) as error:
        images.open_image(buffer.getvalue())
    assert error.value.code == "image_too_large"


def test_dark_photo_blocks_and_landscape_only_warns(validate):
    dark = validate(picture(brightness=5)).json()
    assert dark["ok"] is False and dark["checks"][0]["code"] == "too_dark"
    wide = validate(picture(1024, 768)).json()
    assert wide["ok"] is True and [c["code"] for c in wide["checks"]] == ["landscape"]


def test_blurry_photo_warns():
    buffer = io.BytesIO()
    Image.linear_gradient("L").resize((768, 1024)).save(buffer, "JPEG")
    assert [c.code for c in photo_checks.check_quality(buffer.getvalue())] == ["blurry"]


def test_metadata_is_removed_and_orientation_applied():
    exif = Image.Exif()
    exif[0x0112] = 6  # rotate 90 degrees
    exif[0x010F] = "SecretPhone"
    exif.get_ifd(0x8825)[1] = "N"  # GPS
    photo = images.clean_photo(picture(1024, 768, exif=exif), (384, 512))
    assert (photo.width, photo.height) == (768, 1024)
    assert b"SecretPhone" not in photo.data
    assert not Image.open(io.BytesIO(photo.data)).getexif()


def test_garment_is_centred_on_white_at_model_size():
    garment = Image.new("RGBA", (900, 1200), (0, 0, 0, 0))
    garment.paste((200, 0, 0, 255), (300, 300, 600, 900))
    buffer = io.BytesIO()
    garment.save(buffer, "WEBP", lossless=True)
    result = Image.open(io.BytesIO(images.garment_for_model(buffer.getvalue())))
    assert result.size == (768, 1024) and result.mode == "RGB"
    assert min(result.getpixel((5, 5))) > 250 and result.getpixel((384, 512))[0] > 180


def test_fit_jpeg_meets_the_byte_limit():
    fitted = images.fit_jpeg(picture(1600, 1600), (768, 1024), 120_000)
    assert len(fitted) <= 120_000


def test_pose_rules_name_the_missing_parts():
    visibility = [0.9] * 33
    assert photo_checks.missing_parts(visibility, GarmentArea.LOWER_BODY) == []
    visibility[27] = visibility[25] = 0.1
    assert photo_checks.missing_parts(visibility, GarmentArea.LOWER_BODY) == ["knees", "ankles"]
    assert photo_checks.missing_parts(visibility, GarmentArea.UPPER_BODY) == []


def test_pose_check_is_skipped_without_a_model():
    assert photo_checks.check_pose(picture(), GarmentArea.UPPER_BODY) == []
