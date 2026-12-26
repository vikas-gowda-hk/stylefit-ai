"""Test setup. Uses a real PostgreSQL database, no network and no paid services."""

from __future__ import annotations

import io
import os
import tempfile
import uuid
from collections.abc import Callable, Iterator
from decimal import Decimal
from pathlib import Path

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://stylefit:stylefit@localhost:5432/stylefit_test"
)
os.environ.update(
    ENVIRONMENT="test",
    DATABASE_URL=TEST_DATABASE_URL,
    STORAGE_BACKEND="local",
    STORAGE_LOCAL_PATH=tempfile.mkdtemp(prefix="stylefit-test-"),
    EMAIL_BACKEND="outbox",
    TRYON_PROVIDER="none",
    RATE_LIMIT_ENABLED="false",
    REQUIRE_EMAIL_VERIFICATION="false",
    LOG_LEVEL="ERROR",
)

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.ai import registry  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, get_engine, get_session_factory  # noqa: E402
from app.core.security import hash_password, utcnow  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402
    Brand,
    Category,
    GarmentArea,
    Product,
    ProductImage,
    ProductSize,
    User,
    UserProfile,
    UserRole,
)
from app.services import email as email_service  # noqa: E402
from app.services.storage import get_storage  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PASSWORD = "Sunrise-2026"
PASSWORD_HASH = hash_password(PASSWORD)


def alembic_config() -> Config:
    return Config(str(ROOT / "alembic.ini"))


@pytest.fixture(scope="session", autouse=True)
def _schema() -> Iterator[None]:
    assert "test" in TEST_DATABASE_URL.rsplit("/", 1)[-1], "refusing to wipe a database that is not a test database"
    os.chdir(ROOT)
    command.downgrade(alembic_config(), "base")
    command.upgrade(alembic_config(), "head")
    yield
    get_engine().dispose()


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    yield
    tables = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
    with get_engine().begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    get_settings.cache_clear()
    registry.get_provider_state.cache_clear()


@pytest.fixture
def db() -> Iterator[Session]:
    with get_session_factory()() as session:
        yield session


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def outbox(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str]]:
    """Collects (recipient, subject, body) instead of writing files."""
    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr(email_service, "send_email", lambda *message: sent.append(message))
    return sent


@pytest.fixture(autouse=True)
def _quiet_email(outbox: list) -> None:
    return None


@pytest.fixture
def make_user(db: Session) -> Callable[..., User]:
    def make(email: str | None = None, role: UserRole = UserRole.CUSTOMER, **fields) -> User:
        user = User(
            email=email or f"{uuid.uuid4().hex[:10]}@example.com",
            full_name=fields.pop("full_name", "Asha Rao"),
            password_hash=PASSWORD_HASH,
            role=role,
            email_verified_at=utcnow(),
            profile=UserProfile(),
            **fields,
        )
        db.add(user)
        db.commit()
        return user

    return make


@pytest.fixture
def sign_in(client: TestClient) -> Callable[[User], dict[str, str]]:
    def headers(user: User) -> dict[str, str]:
        response = client.post("/api/auth/login", json={"email": user.email, "password": PASSWORD})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return headers


@pytest.fixture
def user(make_user) -> User:
    return make_user("asha@example.com")


@pytest.fixture
def auth(sign_in, user) -> dict[str, str]:
    return sign_in(user)


@pytest.fixture
def admin_auth(make_user, sign_in) -> dict[str, str]:
    return sign_in(make_user("admin@example.com", UserRole.ADMIN, full_name="Store Admin"))


class Shop:
    """A small catalogue with predictable names, prices and stock."""

    def __init__(self, db: Session) -> None:
        self.db = db
        men, women = Category(slug="men", name="Men"), Category(slug="women", name="Women", sort_order=1)
        self.tees = Category(slug="men-t-shirts", name="T-Shirts", parent=men, garment_area=GarmentArea.UPPER_BODY)
        self.jeans = Category(slug="men-jeans", name="Jeans", parent=men, garment_area=GarmentArea.LOWER_BODY)
        self.dresses = Category(slug="women-dresses", name="Dresses", parent=women, garment_area=GarmentArea.FULL_BODY)
        self.nool, self.sanje = Brand(slug="nool", name="Nool & Co"), Brand(slug="sanje", name="Sanje")
        db.add_all([men, women, self.tees, self.jeans, self.dresses, self.nool, self.sanje])
        self.tee = self.add("Crew Tee", self.tees, self.nool, 599, "Navy", {"S": 0, "M": 5, "L": 9}, ["casual"], "CREW")
        self.tee_white = self.add("Crew Tee", self.tees, self.nool, 599, "White", {"M": 8}, ["casual"], "CREW")
        self.polo = self.add("Pique Polo", self.tees, self.sanje, 1099, "Forest", {"M": 4, "L": 2}, ["smart"])
        self.denim = self.add("Straight Jeans", self.jeans, self.nool, 1999, "Indigo", {"30": 6, "32": 3}, ["casual"])
        self.dress = self.add("Day Dress", self.dresses, self.sanje, 1899, "Marigold", {"S": 3, "M": 3}, ["party"])
        db.commit()

    def add(self, name, category, brand, price, colour, sizes, styles, style_code=None) -> Product:
        slug = f"{name}-{colour}".lower().replace(" ", "-")
        key = f"public/products/test/{slug}.webp"
        get_storage().put(key, picture(600, 800, "WEBP"), "image/webp")
        product = Product(
            slug=slug,
            name=name,
            category=category,
            brand=brand,
            price=Decimal(price),
            colour_name=colour,
            colour_hex="#22305f",
            material="100% cotton",
            fit="Regular",
            care="Machine wash cold.",
            description=f"A {colour} {name} used in tests.",
            styles=styles,
            style_code=style_code,
            garment_area=category.garment_area,
            images=[ProductImage(storage_key=key, alt=name)],
            sizes=[ProductSize(size=s, stock=n, position=i) for i, (s, n) in enumerate(sizes.items())],
        )
        self.db.add(product)
        return product

    def size_id(self, product: Product, size: str) -> str:
        return str(next(s.id for s in product.sizes if s.size == size))

    def stock(self, product: Product, size: str) -> int:
        self.db.expire_all()
        return next(s.stock for s in product.sizes if s.size == size)


@pytest.fixture
def shop(db: Session) -> Shop:
    return Shop(db)


def picture(width: int = 768, height: int = 1024, fmt: str = "JPEG", brightness: int = 120, **save_options) -> bytes:
    """A noisy image: sharp and mid-bright, so it passes the photo quality checks."""
    noise = np.random.default_rng(7).integers(-70, 70, (height // 8, width // 8, 3))
    pixels = np.clip(brightness + noise, 0, 255).astype(np.uint8)
    buffer = io.BytesIO()
    Image.fromarray(pixels).resize((width, height), Image.Resampling.NEAREST).save(buffer, fmt, **save_options)
    return buffer.getvalue()


ADDRESS = {
    "full_name": "Asha Rao",
    "phone": "+91 98450 12345",
    "line1": "12, 3rd Cross, Kuvempunagar",
    "city": "Mysuru",
    "state": "Karnataka",
    "pincode": "570023",
}
