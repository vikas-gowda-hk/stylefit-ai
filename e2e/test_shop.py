"""End-to-end test: a real browser against the real frontend, backend and database.

See README.md in this folder for how to start the services. Screenshots land in `shots/`.
"""

import io
import os
import re
import uuid
from pathlib import Path

import pytest
from PIL import Image
from playwright.sync_api import Browser, Page, expect, sync_playwright

BASE = os.environ.get("E2E_BASE_URL", "http://localhost:5173")
ADMIN = (os.environ.get("ADMIN_EMAIL", ""), os.environ.get("ADMIN_PASSWORD", ""))
ROOT = Path(__file__).resolve().parents[1]
SHOTS = Path(__file__).parent / "shots"
PASSWORD = "Sunrise-2026"
expect.set_options(timeout=15_000)


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        instance = playwright.chromium.launch()
        yield instance
        instance.close()


@pytest.fixture
def page(browser: Browser):
    context = browser.new_context(viewport={"width": 1360, "height": 900}, accept_downloads=True)
    tab = context.new_page()
    problems: list[str] = []
    tab.on("pageerror", lambda error: problems.append(str(error)))
    tab.on("console", lambda m: problems.append(m.text) if "Content Security Policy" in m.text else None)
    yield tab
    context.close()
    assert problems == [], "the page threw JavaScript errors"


def shot(page: Page, name: str) -> None:
    SHOTS.mkdir(exist_ok=True)
    page.wait_for_load_state("networkidle")
    page.screenshot(path=SHOTS / f"{name}.png")


def person_photo() -> bytes:
    """A drawn tailor's form on a plain wall, so the repository needs no photo of a real person."""
    form = Image.open(ROOT / "frontend/public/fitting-room/mannequin.webp").convert("RGBA")
    wall = Image.new("RGBA", form.size, "#8d97a8")
    wall.alpha_composite(form)
    buffer = io.BytesIO()
    wall.convert("RGB").save(buffer, "JPEG", quality=92)
    return buffer.getvalue()


def sign_in(page: Page, email: str, password: str) -> None:
    page.goto(f"{BASE}/login")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("link", name="Your account")).to_be_visible()


def test_shopper_journey(page: Page):
    # A guest searches, filters and opens a product.
    page.goto(f"{BASE}/shop/men")
    expect(page.get_by_role("heading", name="Men", exact=True)).to_be_visible()
    page.get_by_role("complementary", name="Filters").get_by_text("Marrow & Pine").click()
    expect(page).to_have_url(re.compile("brand=marrow-and-pine"))
    expect(page.get_by_text("6 products")).to_be_visible()
    shot(page, "shop")
    page.get_by_role("link", name="View product: Oxford Shirt").first.click()
    expect(page.get_by_role("heading", name="Oxford Shirt", level=1)).to_be_visible()

    # Adding to the cart asks a guest to sign in, and registration returns them to the product.
    page.get_by_role("button", name="Add to cart").click()
    expect(page.get_by_role("alert")).to_have_text("Choose a size first.")
    page.get_by_role("button", name="M", exact=True).click()
    page.get_by_role("button", name="Add to cart").click()
    page.get_by_role("link", name="Create an account").click()
    page.get_by_role("button", name="Create account").click()
    expect(page.get_by_text("Enter your full name.")).to_be_visible()
    page.get_by_label("Full name").fill("Meera Gowda")
    page.get_by_label("Email").fill(f"meera-{uuid.uuid4().hex[:8]}@example.com")
    page.get_by_label("Password", exact=True).fill(PASSWORD)
    page.get_by_label("Confirm password").fill(PASSWORD)
    page.get_by_role("button", name="Create account").click()
    expect(page.get_by_role("heading", name="Oxford Shirt", level=1)).to_be_visible()
    page.get_by_role("button", name="M", exact=True).click()
    page.get_by_role("button", name="Add to cart").click()
    expect(page.get_by_text("Added to your cart.")).to_be_visible()
    page.get_by_role("button", name="Save", exact=True).click()
    expect(page.get_by_role("link", name="Wishlist, 1")).to_be_visible()
    shot(page, "product")

    # The session survives a reload through the refresh cookie.
    page.reload()
    expect(page.get_by_role("link", name="Cart, 1")).to_be_visible()

    # Preferences drive the recommendations.
    page.goto(f"{BASE}/account/preferences")
    for name in ("Smart", "Navy", "Marrow & Pine"):
        page.get_by_role("button", name=name, exact=True).click()
    page.get_by_role("button", name="Save preferences").click()
    expect(page.get_by_text("Preferences saved.")).to_be_visible()

    # Cart, a declined payment, then a successful one.
    page.goto(f"{BASE}/cart")
    page.get_by_role("button", name="Increase quantity").click()
    expect(page.get_by_role("link", name="Cart, 2")).to_be_visible()
    shot(page, "cart")
    page.get_by_role("link", name="Go to checkout").click()
    page.get_by_role("button", name="Place order").click()
    expect(page.get_by_text("Enter a 6-digit PIN code.")).to_be_visible()
    for label, value in (("Phone", "98450 12345"), ("House and street", "12, 3rd Cross, Kuvempunagar"), ("City or town", "Mysuru"), ("PIN code", "570023")):
        page.get_by_label(label).fill(value)
    page.get_by_label("State").select_option("Karnataka")
    page.get_by_text("Test card, declined").click()
    page.get_by_role("button", name="Place order").click()
    expect(page.get_by_text("The test card was declined. No order was placed.")).to_be_visible()
    page.get_by_text("Test card, approved").click()
    shot(page, "checkout")
    page.get_by_role("button", name="Place order").click()
    expect(page.get_by_text("Order placed. Thank you!")).to_be_visible()
    shot(page, "order")

    page.goto(f"{BASE}/account")
    expect(page.get_by_role("heading", name="Hello, Meera")).to_be_visible()
    expect(page.get_by_role("heading", name="Picked for you")).to_be_visible()
    shot(page, "dashboard")


def test_virtual_try_on(page: Page):
    configured = page.request.get(f"{BASE}/api/tryon/status").json()["configured"]
    email = f"tara-{uuid.uuid4().hex[:8]}@example.com"
    created = page.request.post(f"{BASE}/api/auth/register", data={"full_name": "Tara Shetty", "email": email, "password": PASSWORD, "confirm_password": PASSWORD})
    assert created.ok
    sign_in(page, email, PASSWORD)
    page.goto(f"{BASE}/try-on?product=women-buti-border-kurti-madder")
    page.get_by_label("Your photo").set_input_files({"name": "notes.txt", "mimeType": "text/plain", "buffer": b"hello"})
    expect(page.get_by_text("Choose a JPG, PNG or WebP image.")).to_be_visible()
    page.get_by_label("Your photo").set_input_files({"name": "me.jpg", "mimeType": "image/jpeg", "buffer": person_photo()})
    expect(page.get_by_text("This photo looks good.")).to_be_visible()
    page.get_by_text("I agree to my photo being processed").click()
    create = page.get_by_role("button", name="Create preview")
    if not configured:
        expect(page.get_by_text("AI Virtual Try-On is not configured. Please configure the inference provider.")).to_be_visible()
        expect(create).to_be_disabled()
        shot(page, "try-on-not-configured")
        return

    create.click()
    expect(page.get_by_text("Dressing you in the Buti Border Kurti")).to_be_visible(timeout=10_000)
    slider = page.get_by_label("Compare the original photo with the AI preview")
    expect(slider).to_be_visible(timeout=30_000)
    slider.press("ArrowRight")
    expect(slider).to_have_attribute("aria-valuetext", "51% original")
    shot(page, "try-on-result")
    with page.expect_download() as download:
        page.get_by_role("link", name="Download").click()
    assert download.value.suggested_filename == "stylefit-women-buti-border-kurti-madder.jpg"
    page.get_by_role("button", name="Save to history").click()
    expect(page.get_by_role("button", name="Saved")).to_be_visible()

    page.goto(f"{BASE}/account/try-ons")
    page.get_by_role("button", name="Open try-on of Buti Border Kurti").click()
    dialog = page.get_by_role("dialog", name="Buti Border Kurti")
    dialog.get_by_role("button", name="Delete").click()
    page.get_by_role("button", name="Delete try-on").click()
    expect(page.get_by_text("Photo and result deleted.")).to_be_visible()
    expect(page.get_by_text("No try-ons yet")).to_be_visible()


@pytest.mark.skipif(not all(ADMIN), reason="set ADMIN_EMAIL and ADMIN_PASSWORD")
def test_admin_journey(page: Page):
    sign_in(page, *ADMIN)
    page.goto(f"{BASE}/admin")
    expect(page.get_by_role("heading", name="Overview")).to_be_visible()
    shot(page, "admin")
    page.goto(f"{BASE}/admin/orders")
    page.get_by_role("button", name="Mark packed").first.click()
    expect(page.get_by_text(re.compile("is now packed"))).to_be_visible()

    page.goto(f"{BASE}/admin/products/new")
    name = f"Test Linen Shirt {uuid.uuid4().hex[:5]}"
    page.get_by_label("Name", exact=True).fill(name)
    page.get_by_label("Brand").select_option("Nool & Co")
    page.get_by_label("Category").select_option("Shirts")
    for label, value in (("Price in ₹", "1299"), ("Colour name", "Sky"), ("Material", "100% linen"), ("Description", "A breathable linen shirt.")):
        page.get_by_label(label, exact=True).fill(value)
    page.get_by_label("In stock").first.fill("5")
    page.get_by_role("button", name="Add product").click()
    expect(page.get_by_text("Product added. Now upload its images.")).to_be_visible()
    page.locator("input[type=file]").set_input_files(ROOT / "backend/seed_assets/products/men-oxford-shirt-sky-front.webp")
    expect(page.get_by_role("img", name=f"{name} in Sky")).to_be_visible()
    shot(page, "admin-product")

    page.goto(f"{BASE}/admin/products")
    page.get_by_role("main").get_by_role("searchbox").fill(name)
    page.get_by_role("main").get_by_role("searchbox").press("Enter")
    page.get_by_role("row", name=name).get_by_role("button", name="Delete").click()
    page.get_by_role("button", name="Delete product").click()
    expect(page.get_by_text(f"{name} is deleted.")).to_be_visible()


def test_customers_cannot_open_admin(page: Page):
    page.goto(f"{BASE}/admin")
    expect(page.get_by_role("heading", name="Sign in")).to_be_visible()
