# Development report

Version 1.0, 23 December 2026

## Summary

StyleFit AI is a complete, working shop with a real virtual try-on integration. Everything runs and is tested, apart from the parts that need accounts, a GPU or a network connection the build environment did not have. Those are listed under *Not verified*.

## Implemented

| Module | State |
|---|---|
| Registration, sign in, email verification, password reset, sessions | Working |
| Profile, photo, addresses, preferences, account deletion | Working |
| Catalogue with search, filters, sorting and paging. 60 products, 19 categories, 8 fictional brands | Working |
| Product pages, colour variants, verified-buyer reviews | Working |
| Virtual try-on: upload, checks, consent, progress, compare, save, download, delete | Working, up to the AI provider |
| Provider integrations: FASHN, IDM-VTON on Replicate, self-hosted | Written from the official documentation, tested against scripted responses |
| Recommendations, similar products, trending, outfits | Working |
| Cart, wishlist, checkout, orders, cancellation | Working, with a mock payment |
| Shopper dashboard and admin panel | Working |
| Docker, Render, Vercel and CI configuration | Written, see *Not verified* |

## AI provider status

**Not configured.** No API key was available. The app shows the required message and everything else works. To switch it on, follow [ai-integration.md](ai-integration.md).

## Tests

Run on Linux with Python 3.13, Node.js 22 and PostgreSQL 16, from a clean copy of the project.

| Suite | Result |
|---|---|
| Backend: API, rules, security, providers, uploads, parallel checkout | **177 passed**, 96% line coverage |
| Frontend: components, forms, sessions, filters, try-on states | **38 passed** |
| Inference service: HTTP contract with a stub model | **5 passed** |
| Browser: full shopper, try-on and admin journeys | **4 passed** without a provider, and **4 passed** with the stand-in service |
| Accessibility: axe-core, WCAG 2.1 A and AA rules, 20 pages, light and dark | **0 violations** |
| Layout: 20 pages at 320, 390 and 768 pixels | No sideways scrolling |
| Migrations: up, down, and compared with the models | Match |
| `ruff`, `eslint`, TypeScript strict mode, production build | Clean |

Automated accessibility checks find only part of all possible problems. They do not replace a test with a screen reader.

### Problems the tests found, now fixed

- Newer versions of Chrome crashed the page because of a value returned by `scrollTo`.
- Signing out from the account page led to the sign-in form instead of the home page.
- Admin try-on figures disappeared when photos were deleted. They now come from an anonymous table.
- The admin menu overflowed on phones.
- A payment error stayed visible after choosing another method.

## Not verified

| Item | Why | What to do |
|---|---|---|
| A real AI-generated try-on | No API key and no GPU | Connect a provider and try one photo |
| `docker compose up` | Docker Hub was blocked. The compose file passes `docker compose config`, and the images were never built | Run it once on your computer |
| Render, Vercel and Supabase | Needs your accounts | Follow [deployment-guide.md](deployment-guide.md) |
| Real email over SMTP | No mail account. The local outbox works | Add SMTP details and register once |
| S3 storage against a real service | Tested with a simulated S3 | Upload one profile photo after deployment |
| The optional MediaPipe pose check | The model file could not be downloaded. Its rules are tested | Optional |
| Safari and Firefox | Tested in Chromium only | Open the main pages once |
| Setup on Windows | Built on Linux | Follow the README |

## External services

| Service | Needed for | Cost |
|---|---|---|
| PostgreSQL | Always | Free locally |
| FASHN, Replicate or a GPU server | Real try-on | Paid per use |
| SMTP provider | Emails in production | Usually has a free level |
| S3-compatible storage | Photos in production | Usually has a free level |
| Vercel and Render | Hosting | Have free levels |

## Known limitations

- Sample product pictures are drawings. Try-on models work better with photographs.
- Sarees are difficult for today's try-on models.
- IDM-VTON is for non-commercial use, and the self-hosted model uses a helper with restricted commercial terms.
- Try-on jobs run inside the API process. A restart marks running jobs as failed with a clear message.
- The preview does not measure anyone and cannot promise fit.

## Remaining manual steps

1. Push the code to GitHub.
2. Create the Supabase project and its private bucket.
3. Create the Render service from `render.yaml` and enter its secrets.
4. Seed the production database and create the admin.
5. Put the API address into `frontend/vercel.json` and deploy on Vercel.
6. Choose an AI provider, add its key and test one photo.
7. Replace the sample products with photographs you have the right to use.
