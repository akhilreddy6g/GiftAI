# Deploying GiftAI

GiftAI runs on free tiers only:

| Piece    | Host                 | How it updates                                                 |
|----------|----------------------|----------------------------------------------------------------|
| Database | Aiven Postgres (free)| Migrations run by the Deploy workflow before each backend deploy |
| Backend  | Render web service (free) | The Deploy workflow triggers Render after Backend CI passes on `main` |
| Frontend | Vercel (Hobby)       | Vercel builds `main` itself, and skips commits that don't touch `frontend/` |
| Sign-in  | Supabase Auth (free) | Settings only                                                  |
| Keep-alive | FastCron (free)    | Pings the API so Render and Aiven stay awake                   |

The order on a merge to `main` is: Backend CI passes, then the Deploy workflow migrates
Aiven, then Render rebuilds the backend. Vercel builds the frontend in parallel.

Because migrations run while the old backend is still serving, each migration must work
with both versions: add a column or table in one release, and only remove the old one in a
later release.

## One-time setup

Do these once, in this order.

### 1. Render (backend)

1. In Render, choose **New > Blueprint**, connect this GitHub repository, and pick
   `render.yaml`. It creates the free `giftai-api` web service from `backend/Dockerfile`.
2. When Render asks for the secret values, fill in:
   - `DATABASE_URL`: the Aiven service URI, pasted unchanged.
   - `CORS_ALLOWED_ORIGINS`: the Vercel address from step 2, such as
     `https://giftai.vercel.app` (comma-separate several).
   - `SUPABASE_URL`: your Supabase project URL.
   - `GEMINI_API_KEY`, `GROQ_API_KEY` and `GROQ_MODEL` (for example `openai/gpt-oss-120b`).
3. Open the service's **Settings > Deploy Hook** and copy the URL. Anyone with it can
   trigger a deploy, so treat it as a secret.
4. Note the service address, such as `https://giftai-api.onrender.com`.

### 2. Vercel (frontend)

1. In Vercel, **Add New > Project**, import this repository, and set **Root Directory** to
   `frontend`. The framework preset doesn't matter; `vercel.json` sets the build.
2. Add these environment variables (Production and Preview):
   - `GIFTAI_API_URL`: the Render address from step 1.
   - `SUPABASE_URL` and `SUPABASE_ANON_KEY`: from Supabase, **Project Settings > API**.
3. Deploy, and note the address, such as `https://giftai.vercel.app`. If it differs from
   what you put in `CORS_ALLOWED_ORIGINS`, update that on Render.

### 3. Supabase (sign-in)

Under **Authentication > URL Configuration**:

- **Site URL**: the Vercel address.
- **Redirect URLs**: add `https://<your-vercel-address>/auth/callback`, and keep
  `http://localhost:4200/auth/callback` for local work.

For Google sign-in, the Google Cloud OAuth client's authorized redirect URI stays the
Supabase callback (`https://<project-ref>.supabase.co/auth/v1/callback`); add the Vercel
address to its authorized JavaScript origins.

### 4. GitHub (the Deploy workflow)

In the repository's **Settings > Environments**, create an environment named
`production` and add:

- Secret `PRODUCTION_DATABASE_URL`: the Aiven service URI.
- Secret `RENDER_DEPLOY_HOOK_URL`: the deploy hook from step 1.
- Variable `PRODUCTION_API_URL`: the Render address. With it set, the workflow waits until
  the new backend answers `/health/ready`.

To deploy without a new commit, run **Actions > Deploy > Run workflow**.

### 5. FastCron (keep-alive)

Render's free service sleeps after 15 minutes without requests, and the first request
afterwards takes up to a minute. Add a FastCron job:

- URL: `https://<render-address>/health/ready`
- Method: GET, every 10 minutes.

`/health/ready` also runs a tiny database query, so the same job keeps Aiven active. One
always-on service fits within Render's 750 free instance hours a month.

## Checking a deploy

- **Actions > Deploy** shows the migration and the Render trigger for each merge.
- `https://<render-address>/health/ready` answers `{"status": "ok", ...}` when the API and
  database are up.
- Render's **Logs** tab shows one JSON line per request, each with its request id, which
  also appears in error responses.

## Rolling back

- **Backend**: in Render, open **Events**, pick the previous deploy and choose
  **Rollback**. Migrations are not undone automatically; if one must be, run
  `DATABASE_URL="<Aiven URI>" uv run alembic downgrade -1` from `backend/`.
- **Frontend**: in Vercel, open **Deployments**, pick the previous one and choose
  **Promote to Production**.
