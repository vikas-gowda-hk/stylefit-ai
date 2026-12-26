# API documentation

Generated from the code by `backend/scripts/export_docs.py`. The live, interactive version is at `/api/docs` (Swagger) and `/api/redoc`.

## Conventions

- JSON in and out. Uploads use `multipart/form-data`.
- Send the access token as `Authorization: Bearer <token>`. It lasts 15 minutes. `POST /api/auth/refresh` exchanges the HttpOnly cookie for a new one.
- Lists return `{ items, total, page, page_size, pages }`.
- Errors return `{ "error": { "code", "message", "fields"? } }`. `message` can be shown to people, `code` is for programs, and `fields` maps input names to problems.
- Access: **Public** needs nothing, **Token** needs any signed-in user, **Admin** needs an admin. **Optional** works for guests and gives more to signed-in users.

| Status | Meaning |
|---|---|
| 200, 201, 202, 204 | Done, created, accepted for background work, done with no content |
| 401 | Not signed in, or the token expired (`token_expired`) |
| 402 | The mock payment was declined |
| 403 | Signed in without permission |
| 404 | Missing, or owned by someone else |
| 409 | Conflicts with the current state, for example stock changed |
| 422 | Invalid input |
| 429 | Rate limited. `Retry-After` says how long to wait |
| 503 | Database down, or `tryon_not_configured` |

## Authentication

| Method | Path | Access | What it does |
|---|---|---|---|
| POST | `/api/auth/register` | Public | Create an account and sign in. When email verification is required, `session` is null. |
| POST | `/api/auth/login` | Public | Sign in. Returns an access token and sets the refresh cookie. |
| POST | `/api/auth/refresh` | Public | Exchange the refresh cookie for a new access token. The cookie is replaced too. |
| POST | `/api/auth/logout` | Public | End the session and clear the cookie. |
| POST | `/api/auth/forgot-password` | Public | Email a reset link. The answer is the same whether or not the account exists. |
| POST | `/api/auth/reset-password` | Public | Set a new password with the emailed token. Signs out every device. |
| POST | `/api/auth/verify-email` | Public | Confirm an email address with the emailed token. |
| POST | `/api/auth/resend-verification` | Public | Send a new verification link. |
| POST | `/api/auth/change-password` | Token | Ends every other session and keeps this one signed in. |

## Users

| Method | Path | Access | What it does |
|---|---|---|---|
| GET | `/api/users/me` | Token | Your account and profile. |
| PUT | `/api/users/me` | Token | Only the fields present in the body change. Send null to clear an optional field. |
| DELETE | `/api/users/me` | Token | Delete the account, all photographs and all try-on results. |
| GET | `/api/users/me/dashboard` | Token | Counts, recent orders, saved try-ons and activity. |
| GET | `/api/users/me/preferences` | Token | Your styles, colours, brands and categories. |
| PUT | `/api/users/me/preferences` | Token | Replace all preferences. |
| GET | `/api/users/me/photo` | Token | Your private profile photo. |
| PUT | `/api/users/me/photo` | Token | Set the profile photo. |
| DELETE | `/api/users/me/photo` | Token | Remove the profile photo. |
| GET | `/api/users/me/addresses` | Token | Your saved addresses, default first. |
| POST | `/api/users/me/addresses` | Token | Save an address. The first one becomes the default. |
| PUT | `/api/users/me/addresses/{address_id}` | Token | Change an address. |
| DELETE | `/api/users/me/addresses/{address_id}` | Token | Delete an address. |

## Catalogue

| Method | Path | Access | What it does |
|---|---|---|---|
| GET | `/api/products` | Public | Search and filter. `brand`, `size`, `colour` and `style` can be repeated. |
| GET | `/api/products/facets` | Public | Filter options and counts for a category or search. |
| GET | `/api/products/{ref}` | Optional | `ref` is a product id or slug. A signed-in visit is remembered for recommendations. |
| GET | `/api/categories` | Public | The category tree with product counts. |
| GET | `/api/brands` | Public | Brands with product counts. |

## Reviews

| Method | Path | Access | What it does |
|---|---|---|---|
| GET | `/api/products/{ref}/reviews` | Optional | Reviews, the average rating and whether you can write one. |
| PUT | `/api/products/{ref}/reviews` | Token | Create or replace your review. Requires a delivered order containing the product. |
| DELETE | `/api/products/{ref}/reviews` | Token | Delete your review. |

## Media

| Method | Path | Access | What it does |
|---|---|---|---|
| GET | `/api/media/{key}` | Public | Product images only. The `public/` prefix is added here, so personal files cannot be addressed. |

## Cart

| Method | Path | Access | What it does |
|---|---|---|---|
| GET | `/api/cart` | Token | The cart with totals and any stock problems. |
| POST | `/api/cart` | Token | Add a size. Adding it again raises the quantity. |
| PUT | `/api/cart/{item_id}` | Token | Change the quantity or size. |
| DELETE | `/api/cart/{item_id}` | Token | Remove a line. |

## Wishlist

| Method | Path | Access | What it does |
|---|---|---|---|
| GET | `/api/wishlist` | Token | Saved products, newest first. |
| POST | `/api/wishlist` | Token | Save a product. Safe to repeat. |
| DELETE | `/api/wishlist/{product_id}` | Token | Remove a saved product. Safe to repeat. |

## Orders

| Method | Path | Access | What it does |
|---|---|---|---|
| POST | `/api/orders` | Token | Buy everything in the cart. Card payments are simulated: no money moves. |
| GET | `/api/orders` | Token | Your orders, newest first. |
| GET | `/api/orders/{order_id}` | Token | One of your orders. |
| POST | `/api/orders/{order_id}/cancel` | Token | Cancel before shipping. Restores stock and refunds the mock payment. |

## Virtual try-on

| Method | Path | Access | What it does |
|---|---|---|---|
| GET | `/api/tryon/status` | Public | Whether a provider is configured, plus the upload limits and retention policy. |
| POST | `/api/tryon/validate-photo` | Token | Check a photo without storing it or sending it anywhere. |
| POST | `/api/tryon` | Token | Start a try-on. Poll `GET /api/tryon/{id}` until the status is `completed` or `failed`. |
| GET | `/api/tryon/history` | Token | Your try-ons, newest first. `saved=true` returns only saved ones. |
| DELETE | `/api/tryon/history` | Token | Permanently delete every photo and result. |
| GET | `/api/tryon/{session_id}` | Token | The status and details of one try-on. |
| PATCH | `/api/tryon/{session_id}` | Token | Save or unsave a finished try-on, which changes when it expires. |
| DELETE | `/api/tryon/{session_id}` | Token | Permanently delete a try-on with its photo and result. |
| GET | `/api/tryon/{session_id}/{kind}` | Token | The private image itself. Only its owner can fetch it, and it is never cached by proxies. |

## Recommendations

| Method | Path | Access | What it does |
|---|---|---|---|
| GET | `/api/recommendations` | Optional | Personal picks when signed in. Everyone else gets popular and new products. |
| GET | `/api/recommendations/trending` | Public | Popular products from the last 30 days, or new arrivals when there is no activity. |
| GET | `/api/recommendations/outfits` | Optional | Outfits paired by occasion and colour. |
| GET | `/api/recommendations/similar/{product_ref}` | Public | Products similar to this one, each with a reason. |

## Admin

| Method | Path | Access | What it does |
|---|---|---|---|
| POST | `/api/products` | Admin | Add a product with its sizes and stock. |
| PUT | `/api/products/{product_id}` | Admin | Replace a product's details. Sizes that stay keep their ids. |
| DELETE | `/api/products/{product_id}` | Admin | Delete a product and its unused images. |
| PATCH | `/api/products/{product_id}/stock` | Admin | Set the stock of one or more sizes. |
| POST | `/api/products/{product_id}/images` | Admin | Add a product image. It is converted to a 3:4 WebP. |
| DELETE | `/api/products/{product_id}/images/{image_id}` | Admin | Delete a product image. |
| POST | `/api/categories` | Admin | Add a category. |
| PUT | `/api/categories/{category_id}` | Admin | Change a category. |
| DELETE | `/api/categories/{category_id}` | Admin | Delete an empty category. |
| POST | `/api/brands` | Admin | Add a brand. |
| PUT | `/api/brands/{brand_id}` | Admin | Change a brand. |
| DELETE | `/api/brands/{brand_id}` | Admin | Delete a brand that has no products. |
| GET | `/api/admin/dashboard` | Admin | Sales, stock, customers and try-on figures. |
| GET | `/api/admin/tryon-stats` | Admin | Try-on usage, success and speed. |
| GET | `/api/admin/users` | Admin | Search users by name or email. |
| PATCH | `/api/admin/users/{user_id}` | Admin | Change a user's role or access. Not possible on yourself. |
| GET | `/api/admin/products` | Admin | Includes hidden products. |
| GET | `/api/admin/products/{product_id}` | Admin | One product, hidden or not. |
| GET | `/api/admin/orders` | Admin | Search orders by number or email, or filter by status. |
| PATCH | `/api/admin/orders/{order_id}` | Admin | Move an order to its next status. |

## Health

| Method | Path | Access | What it does |
|---|---|---|---|
| GET | `/health` | Public | Liveness and database check for the hosting platform. AI status never affects it. |

## Examples

Sign in and use the token:

```bash
curl -s -c cookies.txt -H 'Content-Type: application/json' \
  -d '{"email": "you@example.com", "password": "your-password-1"}' \
  http://localhost:8000/api/auth/login

curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/cart
```

Filter products:

```bash
curl -s 'http://localhost:8000/api/products?category=women&brand=sanje&max_price=2000&sort=price_asc'
```

Start a try-on, then poll it:

```bash
curl -s -H "Authorization: Bearer $TOKEN" -F photo=@me.jpg -F product_id=women-buti-border-kurti-madder \
  -F garment_area=upper_body -F consent=true http://localhost:8000/api/tryon
# {"id": "...", "status": "queued", ...}

curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/tryon/$ID
curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/tryon/$ID/result -o result.jpg
```
