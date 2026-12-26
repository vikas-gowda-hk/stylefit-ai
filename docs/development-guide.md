# Development guide

## How the project was built

| Phase | Result |
|---|---|
| 1. Research | Compared try-on models and licences. Found that IDM-VTON is non-commercial and chose a provider interface over a single model |
| 2. Artwork | Wrote a generator that draws all 60 products, so no photo is used without permission |
| 3. Backend | 20 tables, services, 76 endpoints, migrations, seed data |
| 4. AI | Three providers, photo checks, inference service, recommendation engine |
| 5. Frontend | 27 screens in React with a small design system |
| 6. Testing | Unit, API, concurrency and browser tests |
| 7. Delivery | Docker, Render, Vercel, CI and documentation |

## Daily commands

| Task | Command | Folder |
|---|---|---|
| Start the API with reload | `uvicorn app.main:app --reload` | `backend` |
| Start the site with reload | `npm run dev` | `frontend` |
| Test the backend | `python -m pytest` | `backend` |
| Test with coverage | `python -m pytest --cov` | `backend` |
| Test the frontend | `npm test` | `frontend` |
| Check style | `ruff check .` and `npm run lint` | `backend`, `frontend` |
| Create a migration | `alembic revision --autogenerate -m "message"` | `backend` |
| Undo the last migration | `alembic downgrade -1` | `backend` |
| Delete expired photos now | `python -m app.cli purge-expired` | `backend` |
| Refresh the API and database docs | `python scripts/export_docs.py` | `backend` |
| Redraw the sample products | `python scripts/generate_garments.py --force` | `backend` |

Backend tests use a separate database whose name contains `test`, and refuse to run on any other. Create it once with `createdb -U stylefit stylefit_test`, or set `TEST_DATABASE_URL`.

## Conventions

- Routes parse and respond. Rules belong in services.
- Raise an `AppError` subclass with a sentence a shopper can act on.
- New settings go in `core/config.py` and `.env.example` together.
- Interface text says what happened and what to do next. A button keeps its name through the whole flow.
- Turmeric yellow means virtual try-on and nothing else.

## Design system

| Token | Light | Use |
|---|---|---|
| Ink | `#161d3d` | Text |
| Indigo | `#22305f` | Main actions |
| Turmeric | `#f5b82e` | Virtual try-on only |
| Madder | `#a81f36` | Errors and deletion |
| Tile | `#e6e9ef` | Behind product pictures |

The colours come from natural fabric dyes. The typeface is Archivo, whose width can vary: the two headline lines on the home page have the same size and are cut to the same length by width alone, like cloth to a measure. All tokens are in `frontend/src/index.css`.

## Extending it

[architecture.md](architecture.md) lists where each future feature fits. [ai-integration.md](ai-integration.md) explains how to add a try-on model.
