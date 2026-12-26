# Database schema

Generated from the SQLAlchemy models by `backend/scripts/export_docs.py`. PostgreSQL 16, managed with Alembic.

## Design notes

- **Third normal form**, with one deliberate exception: orders copy the address, product name, price and picture, because an order must not change when the catalogue does.
- **UUID keys**, so ids in URLs reveal nothing about volume. Orders also have a short readable number.
- **Money is `NUMERIC(10,2)`**, never a float.
- **Rules live in the database too**: stock cannot go below 0, an order's total must equal subtotal plus delivery, and one user can review a product once.
- **Deleting a user** cascades to everything personal. Orders remain with `user_id` set to null.
- **Row level security is enabled** on every table with no policies. This blocks Supabase's public REST API, while the application connects as the table owner and is unaffected.

## Entity relationship diagram

```mermaid
erDiagram
    categories |o--o{ categories : "parent_id"
    users ||--o{ account_tokens : "user_id"
    users ||--o{ addresses : "user_id"
    users |o--o{ orders : "user_id"
    brands ||--o{ products : "brand_id"
    categories ||--o{ products : "category_id"
    users ||--o{ refresh_tokens : "user_id"
    users ||--o{ user_preferences : "user_id"
    users ||--o| user_profiles : "user_id"
    products |o--o{ order_items : "product_id"
    orders ||--o{ order_items : "order_id"
    products ||--o{ product_images : "product_id"
    products ||--o{ product_reviews : "product_id"
    users ||--o{ product_reviews : "user_id"
    products ||--o{ product_sizes : "product_id"
    products ||--o{ product_views : "product_id"
    users ||--o{ product_views : "user_id"
    products |o--o{ virtual_tryon_sessions : "product_id"
    users ||--o{ virtual_tryon_sessions : "user_id"
    products |o--o{ virtual_tryon_usage : "product_id"
    users ||--o{ wishlists : "user_id"
    products ||--o{ wishlists : "product_id"
    users ||--o{ cart_items : "user_id"
    product_sizes ||--o{ cart_items : "product_size_id"
    virtual_tryon_sessions ||--o| virtual_tryon_results : "session_id"
    brands {
        uuid id PK
        varchar slug UK
        varchar name UK
        varchar description
        timestamp_with_time_zone created_at
        timestamp_with_time_zone updated_at
    }
    categories {
        uuid id PK
        uuid parent_id FK
        varchar slug UK
        varchar name
        varchar garment_area
        smallint sort_order
        timestamp_with_time_zone created_at
        timestamp_with_time_zone updated_at
    }
    users {
        uuid id PK
        varchar email UK
        varchar full_name
        varchar phone
        varchar password_hash
        varchar role
        boolean is_active
        timestamp_with_time_zone email_verified_at
        timestamp_with_time_zone last_login_at
        timestamp_with_time_zone created_at
        timestamp_with_time_zone updated_at
    }
    account_tokens {
        uuid id PK
        uuid user_id FK
        varchar purpose
        varchar token_hash UK
        timestamp_with_time_zone expires_at
        timestamp_with_time_zone used_at
        timestamp_with_time_zone created_at
    }
    addresses {
        uuid id PK
        uuid user_id FK
        varchar full_name
        varchar phone
        varchar line1
        varchar line2
        varchar city
        varchar state
        varchar pincode
        boolean is_default
        timestamp_with_time_zone created_at
        timestamp_with_time_zone updated_at
    }
    orders {
        uuid id PK
        integer number UK
        uuid user_id FK
        varchar status
        varchar payment_method
        varchar payment_status
        varchar payment_reference
        numeric subtotal
        numeric shipping_fee
        numeric total
        varchar ship_name
        varchar ship_phone
        varchar ship_line1
        varchar ship_line2
        varchar ship_city
        varchar ship_state
        varchar ship_pincode
        timestamp_with_time_zone created_at
        timestamp_with_time_zone updated_at
    }
    products {
        uuid id PK
        varchar slug UK
        varchar name
        varchar style_code
        uuid category_id FK
        uuid brand_id FK
        numeric price
        varchar colour_name
        varchar colour_hex
        varchar material
        varchar fit
        varchar care
        text description
        varchar styles
        varchar garment_area
        boolean is_featured
        boolean is_active
        timestamp_with_time_zone created_at
        timestamp_with_time_zone updated_at
    }
    refresh_tokens {
        uuid id PK
        uuid user_id FK
        uuid family_id
        varchar token_hash UK
        timestamp_with_time_zone expires_at
        timestamp_with_time_zone revoked_at
        timestamp_with_time_zone created_at
    }
    user_preferences {
        uuid id PK
        uuid user_id FK
        varchar kind
        varchar value
        timestamp_with_time_zone created_at
    }
    user_profiles {
        uuid user_id PK, FK
        varchar photo_key
        varchar shopping_for
        smallint height_cm
        smallint weight_kg
        varchar preferred_size
        varchar location
        timestamp_with_time_zone created_at
        timestamp_with_time_zone updated_at
    }
    order_items {
        uuid id PK
        uuid order_id FK
        uuid product_id FK
        varchar product_name
        varchar brand_name
        varchar colour_name
        varchar size
        varchar image_key
        numeric unit_price
        integer quantity
    }
    product_images {
        uuid id PK
        uuid product_id FK
        varchar storage_key
        varchar alt
        smallint position
        timestamp_with_time_zone created_at
    }
    product_reviews {
        uuid id PK
        uuid product_id FK
        uuid user_id FK
        smallint rating
        varchar comment
        timestamp_with_time_zone created_at
        timestamp_with_time_zone updated_at
    }
    product_sizes {
        uuid id PK
        uuid product_id FK
        varchar size
        integer stock
        smallint position
    }
    product_views {
        uuid user_id PK, FK
        uuid product_id PK, FK
        integer view_count
        timestamp_with_time_zone last_viewed_at
    }
    virtual_tryon_sessions {
        uuid id PK
        uuid user_id FK
        uuid product_id FK
        varchar garment_area
        varchar status
        varchar provider
        varchar photo_key
        timestamp_with_time_zone consent_at
        varchar error_code
        varchar error_message
        boolean is_saved
        timestamp_with_time_zone expires_at
        timestamp_with_time_zone created_at
        timestamp_with_time_zone updated_at
    }
    virtual_tryon_usage {
        uuid id PK
        uuid product_id FK
        varchar provider
        varchar status
        integer duration_ms
        timestamp_with_time_zone created_at
    }
    wishlists {
        uuid id PK
        uuid user_id FK
        uuid product_id FK
        timestamp_with_time_zone created_at
    }
    cart_items {
        uuid id PK
        uuid user_id FK
        uuid product_size_id FK
        integer quantity
        timestamp_with_time_zone created_at
        timestamp_with_time_zone updated_at
    }
    virtual_tryon_results {
        uuid id PK
        uuid session_id FK, UK
        varchar image_key
        varchar model_name
        integer width
        integer height
        integer duration_ms
        timestamp_with_time_zone created_at
    }
```

## Tables

### brands

Brands.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `slug` | VARCHAR(80) | No | Unique |
| `name` | VARCHAR(80) | No | Unique |
| `description` | VARCHAR(300) | No |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE | No |  |

### categories

Departments and garment types (self-referencing).

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `parent_id` | UUID | Yes | References `categories.id`, on delete restrict |
| `slug` | VARCHAR(80) | No | Unique |
| `name` | VARCHAR(80) | No |  |
| `garment_area` | VARCHAR(32) | Yes |  |
| `sort_order` | SMALLINT | No |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Index (parent_id).

### users

Accounts, roles and sign-in state.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `email` | VARCHAR(254) | No | Unique |
| `full_name` | VARCHAR(120) | No |  |
| `phone` | VARCHAR(20) | Yes |  |
| `password_hash` | VARCHAR(255) | No |  |
| `role` | VARCHAR(32) | No |  |
| `is_active` | BOOLEAN | No |  |
| `email_verified_at` | TIMESTAMP WITH TIME ZONE | Yes |  |
| `last_login_at` | TIMESTAMP WITH TIME ZONE | Yes |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Check `email = lower(email)`; Index (created_at).

### account_tokens

Single-use email verification and password reset tokens, hashed.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `user_id` | UUID | No | References `users.id`, on delete cascade |
| `purpose` | VARCHAR(32) | No |  |
| `token_hash` | VARCHAR(64) | No | Unique |
| `expires_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `used_at` | TIMESTAMP WITH TIME ZONE | Yes |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Index (user_id).

### addresses

Saved delivery addresses.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `user_id` | UUID | No | References `users.id`, on delete cascade |
| `full_name` | VARCHAR(120) | No |  |
| `phone` | VARCHAR(20) | No |  |
| `line1` | VARCHAR(200) | No |  |
| `line2` | VARCHAR(200) | Yes |  |
| `city` | VARCHAR(80) | No |  |
| `state` | VARCHAR(80) | No |  |
| `pincode` | VARCHAR(6) | No |  |
| `is_default` | BOOLEAN | No |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Check `pincode ~ '^[1-9][0-9]{5}$'`; Index (user_id).

### orders

Orders, with a copy of the delivery address.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `number` | INTEGER | No | Unique |
| `user_id` | UUID | Yes | References `users.id`, on delete set null |
| `status` | VARCHAR(32) | No |  |
| `payment_method` | VARCHAR(32) | No |  |
| `payment_status` | VARCHAR(32) | No |  |
| `payment_reference` | VARCHAR(64) | Yes |  |
| `subtotal` | NUMERIC(10, 2) | No |  |
| `shipping_fee` | NUMERIC(10, 2) | No |  |
| `total` | NUMERIC(10, 2) | No |  |
| `ship_name` | VARCHAR(120) | No |  |
| `ship_phone` | VARCHAR(20) | No |  |
| `ship_line1` | VARCHAR(200) | No |  |
| `ship_line2` | VARCHAR(200) | Yes |  |
| `ship_city` | VARCHAR(80) | No |  |
| `ship_state` | VARCHAR(80) | No |  |
| `ship_pincode` | VARCHAR(6) | No |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Check `total = subtotal + shipping_fee`; Index (status); Index (user_id, created_at).

### products

One row per product and colour. `style_code` links colours of one design.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `slug` | VARCHAR(160) | No | Unique |
| `name` | VARCHAR(140) | No |  |
| `style_code` | VARCHAR(40) | Yes |  |
| `category_id` | UUID | No | References `categories.id`, on delete restrict |
| `brand_id` | UUID | No | References `brands.id`, on delete restrict |
| `price` | NUMERIC(10, 2) | No |  |
| `colour_name` | VARCHAR(40) | No |  |
| `colour_hex` | VARCHAR(7) | No |  |
| `material` | VARCHAR(160) | No |  |
| `fit` | VARCHAR(40) | No |  |
| `care` | VARCHAR(300) | No |  |
| `description` | TEXT | No |  |
| `styles` | VARCHAR(32)[] | No |  |
| `garment_area` | VARCHAR(32) | No |  |
| `is_featured` | BOOLEAN | No |  |
| `is_active` | BOOLEAN | No |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Check `colour_hex ~ '^#[0-9a-f]{6}$'`; Check `price > 0`; Index (brand_id); Index (category_id); Index (is_active, created_at); Index (price); Index (style_code).

### refresh_tokens

Rotating sessions. Only token hashes are stored.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `user_id` | UUID | No | References `users.id`, on delete cascade |
| `family_id` | UUID | No |  |
| `token_hash` | VARCHAR(64) | No | Unique |
| `expires_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `revoked_at` | TIMESTAMP WITH TIME ZONE | Yes |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Index (family_id); Index (user_id).

### user_preferences

Chosen styles, colours, brands and categories, one row per choice.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `user_id` | UUID | No | References `users.id`, on delete cascade |
| `kind` | VARCHAR(32) | No |  |
| `value` | VARCHAR(80) | No |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Unique (user_id, kind, value).

### user_profiles

Optional personal details, one row per user.

| Column | Type | Null | Key |
|---|---|---|---|
| `user_id` | UUID | No | Primary key. References `users.id`, on delete cascade |
| `photo_key` | VARCHAR(255) | Yes |  |
| `shopping_for` | VARCHAR(16) | Yes |  |
| `height_cm` | SMALLINT | Yes |  |
| `weight_kg` | SMALLINT | Yes |  |
| `preferred_size` | VARCHAR(16) | Yes |  |
| `location` | VARCHAR(120) | Yes |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Check `height_cm IS NULL OR height_cm BETWEEN 90 AND 250`; Check `shopping_for IS NULL OR shopping_for IN ('men', 'women', 'unisex')`; Check `weight_kg IS NULL OR weight_kg BETWEEN 20 AND 300`.

### order_items

Order lines, with a copy of name, price and picture.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `order_id` | UUID | No | References `orders.id`, on delete cascade |
| `product_id` | UUID | Yes | References `products.id`, on delete set null |
| `product_name` | VARCHAR(140) | No |  |
| `brand_name` | VARCHAR(80) | No |  |
| `colour_name` | VARCHAR(40) | No |  |
| `size` | VARCHAR(16) | No |  |
| `image_key` | VARCHAR(255) | Yes |  |
| `unit_price` | NUMERIC(10, 2) | No |  |
| `quantity` | INTEGER | No |  |

Rules: Check `quantity > 0`; Index (order_id); Index (product_id).

### product_images

Ordered product pictures, stored by file key.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `product_id` | UUID | No | References `products.id`, on delete cascade |
| `storage_key` | VARCHAR(255) | No |  |
| `alt` | VARCHAR(200) | No |  |
| `position` | SMALLINT | No |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Index (product_id).

### product_reviews

One verified-buyer review per user and product.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `product_id` | UUID | No | References `products.id`, on delete cascade |
| `user_id` | UUID | No | References `users.id`, on delete cascade |
| `rating` | SMALLINT | No |  |
| `comment` | VARCHAR(1000) | No |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Check `rating BETWEEN 1 AND 5`; Index (user_id); Unique (product_id, user_id).

### product_sizes

Sizes with their own stock count.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `product_id` | UUID | No | References `products.id`, on delete cascade |
| `size` | VARCHAR(16) | No |  |
| `stock` | INTEGER | No |  |
| `position` | SMALLINT | No |  |

Rules: Check `stock >= 0`; Unique (product_id, size).

### product_views

Browsing history for recommendations.

| Column | Type | Null | Key |
|---|---|---|---|
| `user_id` | UUID | No | Primary key. References `users.id`, on delete cascade |
| `product_id` | UUID | No | Primary key. References `products.id`, on delete cascade |
| `view_count` | INTEGER | No |  |
| `last_viewed_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Index (product_id).

### virtual_tryon_sessions

Each try-on request: photo key, status, consent time and expiry.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `user_id` | UUID | No | References `users.id`, on delete cascade |
| `product_id` | UUID | Yes | References `products.id`, on delete set null |
| `garment_area` | VARCHAR(32) | No |  |
| `status` | VARCHAR(32) | No |  |
| `provider` | VARCHAR(40) | No |  |
| `photo_key` | VARCHAR(255) | No |  |
| `consent_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `error_code` | VARCHAR(60) | Yes |  |
| `error_message` | VARCHAR(300) | Yes |  |
| `is_saved` | BOOLEAN | No |  |
| `expires_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Index (expires_at); Index (product_id); Index (status); Index (user_id, created_at).

### virtual_tryon_usage

Anonymous usage counts for the admin panel. Holds no user and no photo.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `product_id` | UUID | Yes | References `products.id`, on delete set null |
| `provider` | VARCHAR(40) | No |  |
| `status` | VARCHAR(32) | No |  |
| `duration_ms` | INTEGER | Yes |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Index (created_at); Index (product_id).

### wishlists

Saved products.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `user_id` | UUID | No | References `users.id`, on delete cascade |
| `product_id` | UUID | No | References `products.id`, on delete cascade |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Index (product_id); Unique (user_id, product_id).

### cart_items

The signed-in cart.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `user_id` | UUID | No | References `users.id`, on delete cascade |
| `product_size_id` | UUID | No | References `product_sizes.id`, on delete cascade |
| `quantity` | INTEGER | No |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |
| `updated_at` | TIMESTAMP WITH TIME ZONE | No |  |

Rules: Check `quantity BETWEEN 1 AND 10`; Index (product_size_id); Unique (user_id, product_size_id).

### virtual_tryon_results

The generated image and model details for a finished session.

| Column | Type | Null | Key |
|---|---|---|---|
| `id` | UUID | No | Primary key |
| `session_id` | UUID | No | References `virtual_tryon_sessions.id`, on delete cascade. Unique |
| `image_key` | VARCHAR(255) | No |  |
| `model_name` | VARCHAR(120) | No |  |
| `width` | INTEGER | No |  |
| `height` | INTEGER | No |  |
| `duration_ms` | INTEGER | No |  |
| `created_at` | TIMESTAMP WITH TIME ZONE | No |  |
