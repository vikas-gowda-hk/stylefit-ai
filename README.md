# StyleFit AI

A fashion storefront with personalized recommendations and an optional virtual fitting room. Shoppers can browse 60 illustrated products, save outfits and place a simulated order. Store admins can track orders and manage inventory.

**Vikas Gowda H K** · [LinkedIn](https://www.linkedin.com/in/vikasgowdahk) · [Run locally](#quick-start-with-docker) · [Screenshots](#screenshots) · [Architecture](#architecture)

![StyleFit AI storefront with a red kurti and a selection of garments](docs/screenshots/home.png)

## What you can try

1. Filter the catalogue by size and colour, open a product and explore similar items.
2. Add an item to your cart and complete checkout. The demo uses simulated payments.
3. Sign in as an admin to review orders and see how stock changes.

**Virtual try-on is optional.** The default setting is `TRYON_PROVIDER=none`. To generate a preview, [connect a provider](docs/ai-integration.md). The [try-on screenshot](docs/screenshots/try-on-not-configured.png) shows the setup message. A generated preview illustrates style and cannot predict physical fit.

| Browse the catalogue | Review store activity |
|---|---|
| ![Catalogue filters and product cards](docs/screenshots/shop.png) | ![Admin overview](docs/screenshots/admin.png) |

## Technology

| Layer | Tools |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4 |
| Backend | Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16 |
| AI | FASHN API, IDM-VTON or a self-hosted GPU model, OpenCV, scikit-learn |
| Quality | Automated unit, API, concurrency and browser tests, with CI |

## Features

**Virtual try-on**
- Three interchangeable AI providers behind one interface
- Photo checks for format, size, light and sharpness before anything is sent
- Compare slider, download, private history and one-tap deletion
- Setup guidance when no provider is connected

**Shop**
- 60 sample products in 19 categories, with search, filters, sorting and shareable filter links
- Cart, wishlist, checkout with a simulated payment, order tracking and cancellation
- Reviews from verified buyers only

**Recommendations**
- Picks from preferences and activity, each with a reason
- Similar products, trending products and complete outfits
- Content-based ranking

**Accounts and admin**
- Email verification, password reset, rotating sessions, account deletion
- Admin panel for products, images, stock, categories, brands, orders, users and try-on figures

**Everywhere**
- Light and dark themes, from 320 pixels wide, usable by keyboard and screen reader

## Quick start with Docker

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) and nothing else.

1. In PowerShell, open the project folder and run `Copy-Item .env.example .env` on first setup.
2. In `.env`, set `ADMIN_EMAIL` and `ADMIN_PASSWORD` (8 or more characters, with a letter and a number).
3. Start the services from the same folder.

```bash
docker compose up --build
```

| Address | What it is |
|---|---|
| <http://localhost:8080> | The shop |
| <http://localhost:8080/admin> | Admin panel, with the account from step 2 |
| <http://localhost:8000/api/docs> | API documentation |
| <http://localhost:8025> | Emails the app sends |

Stop with `Ctrl+C`. `docker compose down -v` also deletes the data.

## Setup without Docker

You need Python 3.12 or newer, Node.js 22.12 or newer and PostgreSQL 16 or newer. The commands are for PowerShell on Windows. On macOS and Linux, use `source .venv/bin/activate` and `cp` instead.

### 1. Database

Open **SQL Shell (psql)**, sign in as `postgres` and run:

```sql
CREATE ROLE stylefit LOGIN PASSWORD 'stylefit';
CREATE DATABASE stylefit OWNER stylefit;
CREATE DATABASE stylefit_test OWNER stylefit;
```

### 2. Settings

In the project folder:

```powershell
Copy-Item .env.example .env
```

The defaults match the database above.

### 3. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.cli seed
python -m app.cli create-admin you@example.com
uvicorn app.main:app --reload
```

If PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope Process Bypass` first.

### 4. Frontend

In a second terminal:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open <http://localhost:5173>. Emails, such as password reset links, are written to `backend/var/outbox`.

### If something goes wrong

| Problem | Fix |
|---|---|
| `connection refused` on port 5432 | PostgreSQL is not running. Start it from Windows Services |
| `password authentication failed` | `DATABASE_URL` in `.env` does not match the role you created |
| `relation "products" does not exist` | Run `alembic upgrade head` |
| The shop is empty | Run `python -m app.cli seed` |
| The page says it could not reach the server | The backend is not running on port 8000 |
| Port 8000 is taken | Use `uvicorn app.main:app --port 8001`, and start the site with `$env:API_PROXY_TARGET="http://localhost:8001"; npm run dev` |

## Configuration

Every setting is an environment variable, listed with comments in [.env.example](.env.example). Replace development defaults before deployment. In production the API refuses to start with unsafe values.

## AI model

Try-on needs a GPU, so the model always runs outside the main backend. Choose one:

| `TRYON_PROVIDER` | Needs | Licence |
|---|---|---|
| `none` | Nothing. The rest of the shop works | |
| `replicate_idm_vton` | Replicate token and billing | IDM-VTON, **non-commercial only** |
| `fashn` | FASHN API key, prepaid credits | Commercial service |
| `self_hosted` | Your own NVIDIA GPU | Apache-2.0 model with a restricted helper model |

Step-by-step setup, licence details and error codes are in [docs/ai-integration.md](docs/ai-integration.md).

## Architecture

```mermaid
flowchart LR
    browser["React app"] --> proxy["Vercel or nginx<br/>static files and /api proxy"]
    proxy --> api["FastAPI backend"]
    api --> db[("PostgreSQL")]
    api --> files[("Private file storage")]
    api --> ai["AI provider<br/>separate GPU service"]
```

```
stylefit-ai/
├── backend/             FastAPI application, migrations, seed data, tests
├── frontend/            React application and tests
├── inference-service/   Optional GPU service for self-hosted try-on
├── e2e/                 Browser tests of the whole system
├── docs/                SRS, architecture, database, API and deployment guides
├── docker-compose.yml   Local environment
└── render.yaml          Backend deployment
```

| Document | Covers |
|---|---|
| [SRS](docs/srs.md) | Requirements, use-case diagram, data flow diagrams |
| [Architecture](docs/architecture.md) | Layers, sequence diagrams, security decisions |
| [Database schema](docs/database-schema.md) | ER diagram and every table |
| [API documentation](docs/api-documentation.md) | Every endpoint, errors and examples |
| [AI integration](docs/ai-integration.md) | Models, licences and setup |
| [Deployment guide](docs/deployment-guide.md) | Vercel, Render and Supabase |
| [Development guide](docs/development-guide.md) | Commands, conventions, design system |
| [Development report](docs/development-report.md) | What was built, tested and left open |

## Tests

From the project root in PowerShell, run each suite with its dependencies installed. The backend needs the separate `stylefit_test` database.

```powershell
Push-Location backend
python -m pytest
Pop-Location

Push-Location frontend
npm.cmd test
Pop-Location
```

For the inference service, see the [CI dependencies](.github/workflows/ci.yml). Its tests use a substitute model. See the [browser test guide](e2e/README.md) and the [development report](docs/development-report.md) for test scope.

## Deployment

Configuration for Vercel, Render, Supabase and Docker is included. The project has **not** been deployed yet. Follow the [deployment guide](docs/deployment-guide.md).

## Screenshots

| Product details | Shopper dashboard |
|---|---|
| ![Product](docs/screenshots/product.png) | ![Dashboard](docs/screenshots/dashboard.png) |

| Virtual try-on, no model connected | Checkout with a simulated payment |
|---|---|
| ![Try-on](docs/screenshots/try-on-not-configured.png) | ![Checkout](docs/screenshots/checkout.png) |

| Dark theme | Phone |
|---|---|
| ![Dark theme](docs/screenshots/shop-dark.png) | <img src="docs/screenshots/home-mobile.png" alt="Home page on a phone" width="260"> |

The gallery shows the default configuration.

## Limitations

- The sample catalogue uses original illustrations. Upload real photos for the best try-on results.
- Payments are simulated.
- The app does not measure body dimensions.
- Try-on jobs run on threads inside the API process. That suits one server. Several servers need a job queue.
- The recommender loads the catalogue into memory, which is fine for thousands of products but not for millions.

## Future enhancements

360-degree views from real 3D garments, an Android app, body measurement, voice search, regional picks, Kannada, a real payment gateway and seller accounts. The [architecture document](docs/architecture.md#room-to-grow) says where each one fits.

## Licence and acknowledgements

The code is under the [MIT licence](LICENSE). It does not cover AI models or services, which have their own terms:

- [IDM-VTON](https://github.com/yisol/IDM-VTON), Choi et al. 2024, CC BY-NC-SA 4.0, non-commercial
- [FASHN VTON v1.5](https://github.com/fashn-AI/fashn-vton-1.5), Apache-2.0, with a human parser under the NVIDIA SegFormer licence
- [Archivo](https://fonts.google.com/specimen/Archivo) typeface, SIL Open Font Licence
- [Lucide](https://lucide.dev) icons, ISC licence

All brands and products are fictional. The garment artwork was drawn for this project by `backend/scripts/garment_art.py`.
