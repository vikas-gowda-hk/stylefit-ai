# Software Requirements Specification

**StyleFit AI: Intelligent Virtual Try-On Fashion Platform**, version 1.0

## 1. Introduction

### 1.1 Purpose

This document states what StyleFit AI must do and how well it must do it. It is written for the developer, the project guide and evaluators, and follows the structure of IEEE 830.

### 1.2 Problem

Online shoppers cannot see how clothes will look on their own body. They guess from photos of models, order several options and return what does not suit them.

### 1.3 Scope

StyleFit AI is a web shop where a person can browse clothes, upload one photo and see an AI-generated preview of a garment on that photo. It covers accounts, a catalogue, virtual try-on, recommendations, cart, wishlist, orders with simulated payment, and an admin panel.

Out of scope for version 1: real payments, body measurement, 360-degree views, a mobile app and third-party sellers.

### 1.4 Terms

| Term | Meaning |
|---|---|
| Virtual try-on | Generating a new image of a person wearing a given garment |
| Inference | Running a trained AI model on new input |
| Provider | The service that performs inference |
| JWT | JSON Web Token, a signed token that proves who is calling |
| Garment area | Upper body, lower body or full body |

## 2. Overall description

### 2.1 Users

| User | Goals |
|---|---|
| Guest | Browse, search and read about products |
| Customer | Try clothes on, save, order and manage personal data |
| Admin | Run the catalogue, orders, users and try-on service |

### 2.2 Use-case diagram

```mermaid
flowchart LR
    guest(["Guest"])
    customer(["Customer"])
    admin(["Admin"])
    provider(["AI provider"])
    subgraph system["StyleFit AI"]
        browse(("Browse, search<br/>and filter"))
        register(("Register and<br/>sign in"))
        tryon(("Create a<br/>try-on"))
        history(("Compare, save,<br/>download, delete"))
        recommend(("See<br/>recommendations"))
        cart(("Use cart<br/>and wishlist"))
        order(("Order, track<br/>and cancel"))
        review(("Review a<br/>delivered product"))
        profile(("Manage profile<br/>and privacy"))
        products(("Manage products,<br/>stock, categories, brands"))
        orders(("Update<br/>order status"))
        people(("Manage<br/>users"))
        stats(("View sales and<br/>try-on figures"))
    end
    guest --- browse
    guest --- register
    guest --- recommend
    customer --- browse
    customer --- tryon
    customer --- history
    customer --- recommend
    customer --- cart
    customer --- order
    customer --- review
    customer --- profile
    tryon --- provider
    admin --- products
    admin --- orders
    admin --- people
    admin --- stats
```

### 2.3 Environment

Any current version of Chrome, Edge, Firefox or Safari, from 320 pixels wide. The server runs Python 3.12 or newer with PostgreSQL 16. Try-on needs a separate GPU-backed provider.

### 2.4 Assumptions and constraints

- AI providers may be slow, unavailable or paid. The shop must keep working without one.
- IDM-VTON may only be used for non-commercial purposes.
- Personal photos are sensitive data and must stay private by default.

## 3. Data flow

### 3.1 Level 0

```mermaid
flowchart LR
    customer["Customer"]
    admin["Admin"]
    system(("StyleFit AI"))
    provider["AI provider"]
    mail["Email service"]
    customer -- "details, photo, choices, orders" --> system
    system -- "products, previews, picks, order status" --> customer
    admin -- "products, stock, status changes" --> system
    system -- "orders, users, figures" --> admin
    system -- "photo and garment image" --> provider
    provider -- "generated image" --> system
    system -- "verification and reset links" --> mail
```

### 3.2 Level 1

```mermaid
flowchart TB
    customer["Customer"]
    admin["Admin"]
    provider["AI provider"]
    p1(("1<br/>Accounts"))
    p2(("2<br/>Catalogue"))
    p3(("3<br/>Virtual try-on"))
    p4(("4<br/>Recommendations"))
    p5(("5<br/>Cart and orders"))
    p6(("6<br/>Administration"))
    d1[("D1 Users and sessions")]
    d2[("D2 Products and stock")]
    d3[("D3 Try-on records")]
    d4[("D4 Private files")]
    d5[("D5 Cart, wishlist, orders")]
    customer -- "credentials, profile" --> p1 --> d1
    customer -- "search, filters" --> p2
    d2 --> p2 -- "products" --> customer
    p2 -- "views" --> d5
    customer -- "photo, consent" --> p3
    d2 -- "garment image" --> p3
    p3 -- "images" --> d4
    p3 -- "status" --> d3
    p3 -- "photo, garment" --> provider -- "result" --> p3
    p3 -- "preview" --> customer
    d1 -- "preferences" --> p4
    d2 --> p4
    d5 -- "activity" --> p4
    p4 -- "ranked picks with reasons" --> customer
    customer -- "items, address" --> p5
    p5 -- "stock change" --> d2
    p5 --> d5
    p5 -- "order status" --> customer
    admin -- "changes" --> p6
    p6 --> d2
    p6 --> d5
    d3 -- "usage" --> p6
    p6 -- "figures" --> admin
```

## 4. Functional requirements

| ID | Requirement | Verified by |
|---|---|---|
| **Accounts** | | |
| FR-1 | Register with name, email, optional phone and password. Validate in the browser and on the server | `test_auth.py`, `auth.test.tsx` |
| FR-2 | Sign in, stay signed in across visits, and sign out | `test_auth.py`, `auth.test.tsx` |
| FR-3 | Verify an email and reset a password with single-use links | `test_auth.py` |
| FR-4 | Edit the profile, photo, addresses and preferences. Measurements are optional | `test_users.py` |
| FR-5 | Delete the account with all personal files | `test_users.py`, `test_tryon.py` |
| **Catalogue** | | |
| FR-6 | Browse by department and category, search, filter by brand, price, size and colour, sort and page | `test_products.py`, `shop.test.tsx` |
| FR-7 | Show images, price in INR, sizes, stock, colours, material and care | `test_products.py`, end-to-end test |
| FR-8 | Show a rating only when real reviews exist. Only buyers with a delivered order can review | `test_orders.py`, `shop.test.tsx` |
| **Virtual try-on** | | |
| FR-9 | Accept JPG, PNG and WebP. Check type, size, dimensions and quality, with clear messages | `test_uploads.py` |
| FR-10 | Require consent before each processing | `test_tryon.py`, `tryon.test.tsx` |
| FR-11 | Send the photo and garment to the configured provider and show progress | `test_providers.py`, end-to-end test |
| FR-12 | Compare, download, save and delete results | `test_tryon.py`, end-to-end test |
| FR-13 | State clearly when no provider is configured. Never show a substitute as a real result | `test_tryon.py`, `tryon.test.tsx` |
| **Recommendations** | | |
| FR-14 | Recommend products from preferences and activity, with a reason, even for an empty profile | `test_recommendations.py` |
| FR-15 | Show similar and trending products and complete outfits | `test_recommendations.py` |
| **Shopping** | | |
| FR-16 | Keep a cart for signed-in users. Change size and quantity within stock | `test_cart_wishlist.py` |
| FR-17 | Save products to a wishlist and move them to the cart | `test_cart_wishlist.py` |
| FR-18 | Check out with an address and a simulated payment that is labelled as such | `test_orders.py`, end-to-end test |
| FR-19 | Track orders, and cancel before shipping | `test_orders.py` |
| **Administration** | | |
| FR-20 | Manage products, images, stock, categories and brands | `test_products.py`, end-to-end test |
| FR-21 | Search orders and move them through their statuses | `test_admin.py`, `test_orders.py` |
| FR-22 | Search users, change roles and deactivate accounts | `test_admin.py` |
| FR-23 | See sales and try-on usage | `test_admin.py` |

## 5. Non-functional requirements

| ID | Requirement | How it is met |
|---|---|---|
| NFR-1 Security | No plain passwords, no secrets in code, role checks on every admin request | See *Security decisions* in [architecture.md](architecture.md) |
| NFR-2 Privacy | Photos are private, processed only with consent and deleted on schedule | Owner checks, 24-hour default retention, deletion tools |
| NFR-3 Reliability | A failing AI provider must not affect the shop | Separate service, timeouts, contained errors |
| NFR-4 Consistency | Stock is never oversold | Row locks in one transaction, tested in parallel |
| NFR-5 Usability | Works from 320 pixels wide, light and dark, by keyboard and screen reader | Semantic HTML, visible focus, labelled controls, reduced motion |
| NFR-6 Maintainability | Typed code, layers with one responsibility, automated tests | Type hints, TypeScript strict mode, linting, CI |
| NFR-7 Portability | Runs on any host with Docker or Python and Node.js | Environment-based settings, S3-compatible storage |

## 6. External interfaces

- **People**: responsive web interface.
- **Programs**: REST API, described in [api-documentation.md](api-documentation.md).
- **AI**: HTTPS calls to the chosen provider, described in [ai-integration.md](ai-integration.md).
- **Email**: SMTP.
- **Files**: S3-compatible storage or local disk.
- **Database**: described in [database-schema.md](database-schema.md), including the entity relationship diagram.
