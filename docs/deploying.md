# Deploying GiftAI

GiftAI runs on free tiers only:

| Piece    | Host                 | How it updates                                                 |
|----------|----------------------|----------------------------------------------------------------|
| Database | Aiven Postgres (free)| Migrations run by the Deploy workflow before each backend deploy |
| Backend  | Render web service (free) | The Deploy workflow triggers Render after Backend CI passes on `main` |
| Frontend | Render static site (free) | Render builds `main` itself once CI passes, only when `frontend/` changed |
| Sign-in  | Supabase Auth (free) | Settings only                                                  |
| Keep-alive | FastCron (free)    | Pings the API so Render and Aiven stay awake                   |

The order on a merge to `main` is: Backend CI passes, then the Deploy workflow migrates
Aiven, then Render rebuilds the backend. Render builds the frontend in parallel.

Because migrations run while the old backend is still serving, each migration must work
with both versions: add a column or table in one release, and only remove the old one in a
later release.

## One-time setup

Do these once, in this order.

### 1. Render (backend and frontend)

1. In Render, choose **New > Blueprint**, connect this GitHub repository, and pick
   `render.yaml`. It creates two free services:
   - `giftai-api`, the backend web service built from `backend/Dockerfile`.
   - `giftai-web`, the frontend static site built from `frontend/`.
2. When Render asks for the secret values, fill in what you know now. The two addresses
   aren't known until the services exist, so put a placeholder such as `https://example.com`
   in `CORS_ALLOWED_ORIGINS` and `GIFTAI_API_URL` for now.
   - `giftai-api`:
     - `DATABASE_URL`: the Aiven service URI, pasted unchanged.
     - `CORS_ALLOWED_ORIGINS`: the frontend address (comma-separate several).
     - `SUPABASE_URL`: your Supabase project URL.
     - `GEMINI_API_KEY`, `GROQ_API_KEY` and `GROQ_MODEL` (for example `openai/gpt-oss-120b`).
   - `giftai-web`:
     - `GIFTAI_API_URL`: the backend address.
     - `SUPABASE_URL` and `SUPABASE_ANON_KEY`: from Supabase, **Project Settings > API**.
       The anon key is meant to be public; it ends up in the browser either way.
3. Once both services exist, note their addresses, such as
   `https://giftai-api.onrender.com` and `https://giftai-web.onrender.com`. Then:
   - On `giftai-api`, set `CORS_ALLOWED_ORIGINS` to the frontend address and save.
   - On `giftai-web`, set `GIFTAI_API_URL` to the backend address, then choose
     **Manual Deploy > Clear build cache & deploy**. The frontend reads these values only
     while building, so every change to them needs a new build.
4. Open `giftai-api`'s **Settings > Deploy Hook** and copy the URL. Anyone with it can
   trigger a deploy, so treat it as a secret.

The frontend needs no deploy hook. It doesn't touch the database, so Render builds it as
soon as a change under `frontend/` lands on `main` and its CI checks pass.

### 3. Supabase (sign-in)

Under **Authentication > URL Configuration**:

- **Site URL**: the frontend address.
- **Redirect URLs**: add `https://<frontend-address>/auth/callback`, and keep
  `http://localhost:4200/auth/callback` for local work.

For Google sign-in, the Google Cloud OAuth client's authorized redirect URI stays the
Supabase callback (`https://<project-ref>.supabase.co/auth/v1/callback`); add the frontend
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
always-on service fits within Render's 750 free instance hours a month. The static site
uses no instance hours and never sleeps, so it needs no ping.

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
- **Frontend**: in Render, open `giftai-web`'s **Events**, pick the previous deploy and
  choose **Rollback**.
