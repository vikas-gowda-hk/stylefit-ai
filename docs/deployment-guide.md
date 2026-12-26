# Deployment guide

This puts the site on Vercel, the API on Render, and the database and files on Supabase. **None of this has been done for you.** The configuration files are ready, and these are the steps left for you.

Free plans change, so check the current limits. On Render's free plan the API sleeps when idle, and the first request afterwards is slow.

## 1. Push the code to GitHub

```bash
git init
git add .
git commit -m "StyleFit AI"
git branch -M main
git remote add origin https://github.com/YOUR-NAME/stylefit-ai.git
git push -u origin main
```

`.env` is in `.gitignore`. Check with `git status` that it is not listed. The CI workflow in `.github/workflows` runs every test on push.

## 2. Create the database and file storage (Supabase)

1. Create a project in a region close to the API, for example Singapore or Mumbai, and keep the database password.
2. Press **Connect** and copy the **Session pooler** connection string. Render cannot reach Supabase's direct address, which is IPv6 only. This string is your `DATABASE_URL`. If the password has special characters, percent-encode them.
3. In **Storage**, create a **private** bucket named `stylefit`.
4. In the storage settings, open the S3 section and create an access key. Note the endpoint, region, key id and secret.

The migrations turn on row level security for every table, so Supabase's public REST API cannot read your data.

## 3. Deploy the API (Render)

1. Choose **New > Blueprint** and select the repository. Render reads `render.yaml`.
2. Fill in the values it asks for:

| Variable | Value |
|---|---|
| `DATABASE_URL` | The session pooler string |
| `FRONTEND_URL` | `https://your-site.vercel.app` (you can correct it after step 4) |
| `CORS_ORIGINS` | The same address |
| `S3_BUCKET` | `stylefit` |
| `S3_REGION`, `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | From Supabase |
| `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `EMAIL_FROM` | From an email service such as Brevo. Some free hosts block port 587, so try 2525 if sending times out |

3. Wait for the deploy. Migrations run on every start.
4. Open `https://your-api.onrender.com/health`. You should see `"status": "ok"`.

The API refuses to start in production with a weak `JWT_SECRET`, insecure cookies or file-based email, and the log says which one is wrong.

### Load the catalogue and create the admin

Render's free plan has no shell, so run this once from your own computer, in `backend/`, against the production services. In PowerShell:

```powershell
$env:DATABASE_URL="your session pooler string"
$env:STORAGE_BACKEND="s3"
$env:S3_BUCKET="stylefit"
$env:S3_REGION="..."
$env:S3_ENDPOINT_URL="..."
$env:S3_ACCESS_KEY_ID="..."
$env:S3_SECRET_ACCESS_KEY="..."
python -m app.cli seed
python -m app.cli create-admin you@example.com
```

Close that window afterwards so the values are forgotten.

## 4. Deploy the site (Vercel)

1. In `frontend/vercel.json`, replace `REPLACE-WITH-YOUR-BACKEND.onrender.com` with your API's address, then commit and push.
2. In Vercel choose **Add New > Project**, select the repository and set **Root Directory** to `frontend`.
3. Leave the environment variables empty. `VITE_API_BASE_URL` is only for a site that calls the API on another domain.
4. Deploy, then put the final address into `FRONTEND_URL` and `CORS_ORIGINS` on Render.

Forwarding `/api` through Vercel keeps the refresh cookie first-party. Browsers increasingly block third-party cookies, so calling Render directly would sign people out.

## 5. Connect the AI model

Follow [ai-integration.md](ai-integration.md) and add its variables on Render. You can skip this step: the shop works without it.

## 6. Check the live site

- [ ] `/health` reports `ok`
- [ ] Products and images load
- [ ] Opening `/shop/men` directly works, not only through a link
- [ ] Registration sends an email, and its link opens your site
- [ ] Signing in survives a page reload
- [ ] A test order appears in the admin panel
- [ ] The try-on page shows the right state
- [ ] A photo address opened in a private window is refused

### Set the proxy count

Rate limits need the visitor's real address. `render.yaml` starts with `TRUSTED_PROXY_HOPS=2`, for Vercel plus Render. To confirm it, set `LOG_LEVEL=DEBUG` for a minute, open the site from your phone and compare `client=` in the log with your phone's public address. If they differ, look at the `x-forwarded-for` list in the same line and set the number to your address's position counted from the right. Set `LOG_LEVEL` back to `INFO` afterwards.

## Other hosts

- **One server with Docker**: `docker compose up --build -d` runs everything. Put a proxy with HTTPS in front, change the database password in `docker-compose.yml`, and set the production variables above.
- **Several API instances**: set `RATE_LIMIT_STORAGE_URI` to a Redis address and add `redis` to `requirements.txt`.

## Updating

Push to `main`. Render and Vercel redeploy on their own. For a schema change, create a migration first:

```bash
cd backend
alembic revision --autogenerate -m "describe the change"
```

Read the generated file before you commit it.

## Troubleshooting

| Problem | Fix |
|---|---|
| Render log: `Unsafe production configuration` | Set the variables it names |
| `/health` returns 503 | `DATABASE_URL` is wrong, the password is not percent-encoded, or you used the direct address instead of the pooler |
| Site loads, products do not | The address in `vercel.json` is wrong, or the API is waking up. Wait a minute and reload |
| Signed out after every reload | `/api` is not going through Vercel, or `COOKIE_SECURE` is false on HTTPS |
| Images are missing | The seed ran with `STORAGE_BACKEND=local`. An existing product is not seeded twice, so delete the products and seed again with the S3 variables set |
| Email links open localhost | Set `FRONTEND_URL` on Render |
| Everyone hits the rate limit together | Set `TRUSTED_PROXY_HOPS`, as above |
| `AI Virtual Try-On is not configured` | Expected until step 5. Otherwise the start-up log gives the reason |
