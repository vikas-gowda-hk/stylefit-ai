# System architecture

## Overview

```mermaid
flowchart LR
    browser["Browser<br/>React, TypeScript"]
    subgraph vercel["Vercel or nginx"]
        static["Static site"]
        proxy["/api proxy"]
    end
    subgraph render["Render or Docker"]
        api["FastAPI backend"]
        worker["Worker threads<br/>try-on jobs, photo clean-up"]
    end
    db[("PostgreSQL")]
    files[("Private S3 bucket<br/>or local disk")]
    mail["SMTP server"]
    subgraph ai["AI inference, one of"]
        fashn["FASHN API"]
        replicate["IDM-VTON on Replicate"]
        gpu["inference-service<br/>on your GPU"]
    end
    browser --> static
    browser --> proxy --> api
    api --> db
    api --> files
    api --> mail
    api --> worker
    worker --> db
    worker --> files
    worker --> ai
```

The browser talks to a single origin. The site host forwards `/api` to the backend, so the refresh cookie stays first-party and no cross-origin setup is needed. The AI service is separate and optional: without it, every other feature works and `/health` stays green.

## Backend layers

```mermaid
flowchart TB
    routes["api/routes<br/>HTTP only: parse, authorise, respond"] --> services["services<br/>business rules and transactions"]
    services --> repositories["repositories<br/>catalogue queries"]
    services --> ai["ai<br/>try-on providers, photo checks"]
    services --> storage["services/storage<br/>local or S3"]
    repositories --> models["models<br/>SQLAlchemy tables"]
    services --> models
    schemas["schemas<br/>Pydantic input and output"] --- routes
    core["core<br/>config, security, errors, rate limits, logging"] --- services
```

| Folder | Responsibility |
|---|---|
| `api/routes` | One module per area. No business rules here |
| `services` | Checkout, sessions, try-on workflow, recommendations. Each function owns its transaction |
| `repositories` | Search, filtering, facets and activity scores |
| `ai` | `VirtualTryOnProvider` interface, three implementations, OpenCV photo checks |
| `core` | Settings, password and token handling, error format, rate limits |
| `seed` | Sample catalogue and loader |

## Frontend structure

| Folder | Responsibility |
|---|---|
| `pages` | One component per route, loaded on demand |
| `components/ui` | The design system: buttons, fields, dialogs, states |
| `components/product`, `tryon`, `admin`, `account` | Feature components |
| `hooks` | Cart, wishlist, filters in the URL, try-on polling, private images |
| `services` | `http.ts` handles tokens, refresh and errors. `api.ts` lists every endpoint |
| `context` | Signed-in user and toast messages |

Server data lives in TanStack Query. There is no other global store.

## Signing in

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API
    participant D as Database
    B->>A: POST /auth/login
    A->>D: Check Argon2 hash, store hash of a new refresh token
    A-->>B: Access token in the body, refresh token in an HttpOnly cookie
    Note over B: The access token is kept in memory only
    B->>A: Request with an expired access token
    A-->>B: 401 token_expired
    B->>A: POST /auth/refresh with the cookie
    A->>D: Revoke the old token, store a new one in the same family
    A-->>B: New access token and new cookie
    Note over A,D: An old token seen again later ends the whole family
```

## Virtual try-on

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API
    participant S as Private storage
    participant W as Worker thread
    participant P as AI provider
    B->>A: POST /tryon (photo, product, area, consent)
    A->>A: Decode, check size and quality, strip metadata
    A->>S: Save the photo
    A-->>B: 202 queued
    A->>W: Start the job
    W->>P: Person photo and garment image
    loop every 2 seconds
        B->>A: GET /tryon/{id}
        A-->>B: processing
    end
    P-->>W: Generated image
    W->>S: Save the result
    B->>A: GET /tryon/{id}
    A-->>B: completed
    B->>A: GET /tryon/{id}/result with the access token
```

The job survives the visitor leaving the page. If the server restarts mid-job, the session is marked as failed with a clear message rather than waiting forever.

## Checkout

One database transaction locks the shopper's row, then the stock rows in a fixed order. It re-checks stock, takes the mock payment, writes the order and empties the cart. Two shoppers cannot both buy the last item, and a double click creates one order. Both cases have tests that run requests in parallel.

## Recommendations

This is a classical content-based recommender, not deep learning.

1. Each product becomes a vector: weighted one-hot attributes (type, style, brand, colour, audience, fit) at 75% and TF-IDF of its text at 25%.
2. Similar products are ranked by cosine similarity, with 10% for closeness in price.
3. A shopper's taste is the weighted average of what they bought (4), carted (3), saved (3) and viewed (up to 2). Weights halve every 14 days.
4. The final score is 50% taste, 40% stated preferences and 10% popularity. Missing signals are dropped and the rest rescaled, so an empty profile still gets results.
5. A diversity step allows two items per category and one colour per design.

Every result carries a reason, such as "Matches your smart style". Outfits come from styling rules: an occasion, a base, a bottom and an optional layer whose colours are neutral, neighbouring or opposite on the colour wheel.

## Security decisions

| Risk | Measure |
|---|---|
| Stolen passwords | Argon2id hashes, 10 tries per email in 15 minutes, same reply for unknown accounts |
| Token theft | Access tokens last 15 minutes and stay in memory. Refresh tokens are HttpOnly, hashed in the database, rotated, and revoked as a family on reuse |
| SQL injection | Every query is parameterised through SQLAlchemy |
| Cross-site scripting | React escapes output, and the content security policy blocks inline and third-party scripts |
| Malicious uploads | Size cap while reading, content sniffing, pixel limit, full re-encode. SVG is refused |
| Leaked photos | No public link exists. Owner check on every read, `no-store`, metadata removed, automatic deletion |
| Usage figures versus deletion | Statistics live in a separate table without users or photos, so deleting photos stays complete |
| Horizontal access | Records of other users return 404 |
| Privilege escalation | The role is read from the database on each request, and unknown input fields are rejected |
| Unsafe deployment | The API refuses to start in production with a weak secret, insecure cookies or file-based email |

## Room to grow

| Future feature | Where it fits |
|---|---|
| Another try-on model | One class in `ai/providers` and one line in `ai/registry.py` |
| Real payments | Implement `PaymentGateway` in `services/payment.py` |
| Android app | The same REST API |
| Kannada and other languages | All text is in the frontend, ready to move into message files |
| Sellers | Add a `seller` role and an owner on `brands` |
| Several servers | Move rate limits to Redis and try-on jobs to a queue such as RQ. Jobs already read all their state from the database |
| 360-degree garment view | Needs real 3D models per garment and a WebGL viewer. A rotating flat picture would not be honest |
