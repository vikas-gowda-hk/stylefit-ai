"""Render the sample catalogue artwork (three views per product) plus landing-page assets.

    pip install playwright pillow && playwright install chromium
    python scripts/generate_garments.py [--force | --details]

Existing images are kept unless --force is given, so an interrupted run can be resumed.
--details redraws only the close-up views.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from app.seed.catalogue import COLOURS, PRODUCTS, product_slug  # noqa: E402
from garment_art import H, W, draw, mannequin  # noqa: E402

PRODUCT_DIR = ROOT / "seed_assets" / "products"
FITTING_ROOM = ROOT.parent / "frontend" / "public" / "fitting-room"
SIZE = (900, 1200)

HERO = [  # (file, colour, art) drawn at mannequin scale
    ("bomber", "#525f3c", {"garment": "bomber"}),
    (
        "kurti",
        "#b3263e",
        {
            "garment": "kurta",
            "women": True,
            "border": "#22305f",
            "accent": "#f2c14e",
            "pattern": "buti",
            "sleeve": "elbow",
        },
    ),
    ("stripe", "#f3f1ec", {"garment": "tee", "pattern": "breton", "accent": "#22305f", "sleeve": "long"}),
    ("blazer", "#22305f", {"garment": "blazer"}),
    ("dress", "#116a66", {"garment": "dress", "style": "maxi", "sleeve": "short", "tiers": True}),
    ("denim", "#5b82b3", {"garment": "trucker", "pattern": "denim"}),
]


def raster(page: Page, svg: str) -> Image.Image:
    page.set_content(f"<style>body{{margin:0;background:transparent}}svg{{display:block}}</style>{svg}")
    return Image.open(io.BytesIO(page.screenshot(omit_background=True, type="png"))).convert("RGBA")


def framed(image: Image.Image) -> Image.Image:
    """Scale and centre the garment on a transparent 3:4 canvas, keeping its full soft shadow."""
    left, top, right, bottom = image.getchannel("A").point(lambda a: 255 if a > 90 else 0).getbbox()
    scale = min(SIZE[0] * 0.84 / (right - left), SIZE[1] * 0.84 / (bottom - top))
    scaled = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    offset = (round((SIZE[0] - (left + right) * scale) / 2), round((SIZE[1] - (top + bottom) * scale) / 2))
    canvas = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    canvas.paste(scaled, offset)
    return canvas


def detail(page: Page, svg: str, lower: bool) -> Image.Image:
    """A close view of the fabric and construction around the neckline or waistband."""
    left, top, width = (270, 130, 360) if lower else (300, 190, 330)
    zoomed = svg.replace(f'viewBox="0 0 {W} {H}"', f'viewBox="{left} {top} {width} {width * 4 // 3}"', 1)
    zoomed = zoomed.replace(f'width="{W}" height="{H}"', 'width="600" height="800"', 1)
    crop = raster(page, zoomed)
    backdrop = Image.new("RGBA", crop.size, "#e6e9ef")
    backdrop.alpha_composite(crop)
    return backdrop.resize(SIZE, Image.LANCZOS).convert("RGB")


def main() -> None:
    PRODUCT_DIR.mkdir(parents=True, exist_ok=True)
    FITTING_ROOM.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1.6)
        close_up = browser.new_page(viewport={"width": 600, "height": 800})
        for index, item in enumerate(PRODUCTS):
            art, colour, slug = dict(item["art"]), COLOURS[item["colour"]], product_slug(item)
            if (PRODUCT_DIR / f"{slug}-detail.webp").exists() and not {"--force", "--details"} & set(sys.argv):
                continue
            svg = draw(colour=colour, seed=index % 9 + 1, **art)
            if "--details" in sys.argv:
                detail(close_up, svg, art["garment"] in ("bottoms", "skirt")).save(
                    PRODUCT_DIR / f"{slug}-detail.webp", quality=80, method=6
                )
                continue
            front = raster(page, svg)
            back = raster(page, draw(colour=colour, seed=index % 9 + 4, back=True, **art))
            framed(front).save(PRODUCT_DIR / f"{slug}-front.webp", quality=84, method=6)
            framed(back).save(PRODUCT_DIR / f"{slug}-back.webp", quality=80, method=6)
            detail(close_up, svg, art["garment"] in ("bottoms", "skirt")).save(
                PRODUCT_DIR / f"{slug}-detail.webp", quality=78, method=6
            )
        for name, colour, art in HERO:
            raster(page, draw(colour=colour, seed=2, **art)).resize(SIZE, Image.LANCZOS).save(
                FITTING_ROOM / f"{name}.webp", quality=84
            )
        raster(page, mannequin()).resize(SIZE, Image.LANCZOS).save(FITTING_ROOM / "mannequin.webp", quality=84)
        browser.close()
    print(f"Rendered {len(PRODUCTS)} products into {PRODUCT_DIR}")


if __name__ == "__main__":
    main()
