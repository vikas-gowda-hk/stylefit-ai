"""Regenerate docs/api-documentation.md and docs/database-schema.md from the code.

python scripts/export_docs.py
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlalchemy.dialects import postgresql

from app.core.database import Base
from app.main import app

DOCS = ROOT.parent / "docs"
PURPOSE = {
    "users": "Accounts, roles and sign-in state",
    "user_profiles": "Optional personal details, one row per user",
    "user_preferences": "Chosen styles, colours, brands and categories, one row per choice",
    "addresses": "Saved delivery addresses",
    "refresh_tokens": "Rotating sessions. Only token hashes are stored",
    "account_tokens": "Single-use email verification and password reset tokens, hashed",
    "categories": "Departments and garment types (self-referencing)",
    "brands": "Brands",
    "products": "One row per product and colour. `style_code` links colours of one design",
    "product_images": "Ordered product pictures, stored by file key",
    "product_sizes": "Sizes with their own stock count",
    "product_reviews": "One verified-buyer review per user and product",
    "product_views": "Browsing history for recommendations",
    "cart_items": "The signed-in cart",
    "wishlists": "Saved products",
    "orders": "Orders, with a copy of the delivery address",
    "order_items": "Order lines, with a copy of name, price and picture",
    "virtual_tryon_sessions": "Each try-on request: photo key, status, consent time and expiry",
    "virtual_tryon_usage": "Anonymous usage counts for the admin panel. Holds no user and no photo",
    "virtual_tryon_results": "The generated image and model details for a finished session",
}


def api_doc() -> str:
    schema = app.openapi()
    groups = defaultdict(list)
    for path, methods in schema["paths"].items():
        for method, spec in methods.items():
            tags = spec.get("tags", ["Other"])
            tag = "Admin" if "Admin" in tags else tags[-1]
            text = (spec.get("description") or spec["summary"]).split("\n")[0]
            admin = tag == "Admin"
            secured = bool(spec.get("security"))
            groups[tag].append((method.upper(), path, "Admin" if admin else "Token" if secured else "Public", text))
    optional = {
        "/api/products/{ref}",
        "/api/products/{ref}/reviews",
        "/api/recommendations",
        "/api/recommendations/outfits",
    }
    out = [
        "# API documentation",
        "",
        "Generated from the code by `backend/scripts/export_docs.py`. The live, interactive version is at `/api/docs` (Swagger) and `/api/redoc`.",
        "",
        "## Conventions",
        "",
        "- JSON in and out. Uploads use `multipart/form-data`.",
        "- Send the access token as `Authorization: Bearer <token>`. It lasts 15 minutes. `POST /api/auth/refresh` exchanges the HttpOnly cookie for a new one.",
        "- Lists return `{ items, total, page, page_size, pages }`.",
        '- Errors return `{ "error": { "code", "message", "fields"? } }`. `message` can be shown to people, `code` is for programs, and `fields` maps input names to problems.',
        "- Access: **Public** needs nothing, **Token** needs any signed-in user, **Admin** needs an admin. **Optional** works for guests and gives more to signed-in users.",
        "",
        "| Status | Meaning |",
        "|---|---|",
        "| 200, 201, 202, 204 | Done, created, accepted for background work, done with no content |",
        "| 401 | Not signed in, or the token expired (`token_expired`) |",
        "| 402 | The mock payment was declined |",
        "| 403 | Signed in without permission |",
        "| 404 | Missing, or owned by someone else |",
        "| 409 | Conflicts with the current state, for example stock changed |",
        "| 422 | Invalid input |",
        "| 429 | Rate limited. `Retry-After` says how long to wait |",
        "| 503 | Database down, or `tryon_not_configured` |",
        "",
    ]
    order = [
        "Authentication",
        "Users",
        "Catalogue",
        "Reviews",
        "Media",
        "Cart",
        "Wishlist",
        "Orders",
        "Virtual try-on",
        "Recommendations",
        "Admin",
        "Health",
    ]
    for tag in order:
        out += [f"## {tag}", "", "| Method | Path | Access | What it does |", "|---|---|---|---|"]
        for method, path, access, text in groups[tag]:
            if path in optional and method == "GET":
                access = "Optional"
            out.append(f"| {method} | `{path}` | {access} | {text} |")
        out.append("")
    out += [EXAMPLES]
    return "\n".join(out)


EXAMPLES = """## Examples

Sign in and use the token:

```bash
curl -s -c cookies.txt -H 'Content-Type: application/json' \\
  -d '{"email": "you@example.com", "password": "your-password-1"}' \\
  http://localhost:8000/api/auth/login

curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/cart
```

Filter products:

```bash
curl -s 'http://localhost:8000/api/products?category=women&brand=sanje&max_price=2000&sort=price_asc'
```

Start a try-on, then poll it:

```bash
curl -s -H "Authorization: Bearer $TOKEN" -F photo=@me.jpg -F product_id=women-buti-border-kurti-madder \\
  -F garment_area=upper_body -F consent=true http://localhost:8000/api/tryon
# {"id": "...", "status": "queued", ...}

curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/tryon/$ID
curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/tryon/$ID/result -o result.jpg
```
"""


def database_doc() -> str:
    dialect = postgresql.dialect()
    tables = Base.metadata.sorted_tables
    out = [
        "# Database schema",
        "",
        "Generated from the SQLAlchemy models by `backend/scripts/export_docs.py`. PostgreSQL 16, managed with Alembic.",
        "",
        "## Design notes",
        "",
        "- **Third normal form**, with one deliberate exception: orders copy the address, product name, price and picture, because an order must not change when the catalogue does.",
        "- **UUID keys**, so ids in URLs reveal nothing about volume. Orders also have a short readable number.",
        "- **Money is `NUMERIC(10,2)`**, never a float.",
        "- **Rules live in the database too**: stock cannot go below 0, an order's total must equal subtotal plus delivery, and one user can review a product once.",
        "- **Deleting a user** cascades to everything personal. Orders remain with `user_id` set to null.",
        "- **Row level security is enabled** on every table with no policies. This blocks Supabase's public REST API, while the application connects as the table owner and is unaffected.",
        "",
        "## Entity relationship diagram",
        "",
        "```mermaid",
        "erDiagram",
    ]
    for table in tables:
        for fk in table.foreign_keys:
            column = fk.parent
            one = "|o" if column.nullable else "||"
            unique = column.primary_key and len(table.primary_key.columns) == 1 or column.unique
            out.append(f'    {fk.column.table.name} {one}--{"o|" if unique else "o{"} {table.name} : "{column.name}"')
    for table in tables:
        out.append(f"    {table.name} {{")
        for column in table.columns:
            kind = column.type.compile(dialect).split("(")[0].lower().replace(" ", "_").replace("[]", "_array")
            marks = [
                m
                for m, on in (
                    ("PK", column.primary_key),
                    ("FK", bool(column.foreign_keys)),
                    ("UK", bool(column.unique)),
                )
                if on
            ]
            out.append(f"        {kind} {column.name} {', '.join(marks)}".rstrip())
        out.append("    }")
    out += ["```", "", "## Tables", ""]
    for table in tables:
        out += [
            f"### {table.name}",
            "",
            PURPOSE[table.name] + ".",
            "",
            "| Column | Type | Null | Key |",
            "|---|---|---|---|",
        ]
        for column in table.columns:
            keys = ["Primary key"] if column.primary_key else []
            keys += [
                f"References `{fk.target_fullname}`, on delete {fk.ondelete.lower()}" for fk in column.foreign_keys
            ]
            keys += ["Unique"] if column.unique else []
            out.append(
                f"| `{column.name}` | {column.type.compile(dialect)} | {'Yes' if column.nullable else 'No'} | {'. '.join(keys)} |"
            )
        rules = [
            f"Unique ({', '.join(c.name for c in k.columns)})"
            for k in table.constraints
            if isinstance(k, UniqueConstraint) and len(k.columns) > 1
        ]
        rules += [
            f"Check `{k.sqltext}`"
            for k in table.constraints
            if isinstance(k, CheckConstraint) and "IN (__" not in str(k.sqltext)
        ]
        rules += [f"Index ({', '.join(c.name for c in i.columns)})" for i in table.indexes]
        if rules:
            out += ["", "Rules: " + "; ".join(sorted(rules)) + "."]
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    DOCS.mkdir(exist_ok=True)
    (DOCS / "api-documentation.md").write_text(api_doc(), encoding="utf-8")
    (DOCS / "database-schema.md").write_text(database_doc(), encoding="utf-8")
    print(f"Wrote API and database documentation to {DOCS}")
