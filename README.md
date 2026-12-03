# GiftAI

GiftAI is an agentic gift recommender for Amazon US. You describe who you're shopping for,
it asks a few good questions, then researches, ranks and explains a short list of gifts,
each one a tap away on Amazon, and drafts a note for the card. You place the order on
Amazon yourself.

Recommendations come from a curated subset of the Amazon Reviews 2023 dataset, ranked by a
multi-stage pipeline (semantic search plus collaborative filtering, then a ranker) and
guided by a gifting rulebook distilled from books and research on gift giving.

## Repository layout

```
backend/     FastAPI service, migrations, catalog pipeline, tests   (see backend/README.md)
frontend/    Angular app: sign-in, chats with the gift assistant    (see frontend/README.md)
.github/     CI and deploy workflows
docs/        deploying to Render and Aiven                         (see docs/deploying.md)
render.yaml  Render Blueprint for the backend and the frontend
```

## Run it locally

Requires Docker and a free [Supabase](https://supabase.com) project (used only for sign-in).

```bash
cp .env.example .env      # then set SUPABASE_URL and SUPABASE_ANON_KEY
docker compose up --build
```

This starts Postgres with pgvector, applies the migrations, serves the API on
http://localhost:8000 and the app on http://localhost:4200. Sign-in needs two one-time
settings in the Supabase dashboard; see "Setting up sign-in" in the
[frontend README](frontend/README.md). Check the API with:

```bash
curl http://localhost:8000/health/ready
# {"status":"ok","database":"ok","vector_extension":"ok"}
```

Interactive API docs are at http://localhost:8000/docs (disabled in production).

Every `/api/v1` endpoint needs a Supabase access token. The app handles this; to call the
API by hand, get one for a test user with `backend/scripts/get_access_token.py` (see the
backend README).

The database starts with no products. Product search works once you run the offline
catalog pipeline, which downloads the dataset, picks giftable products, embeds them, learns
"also liked" lists and loads everything (see "Building the product catalog" in the
backend README).

## Configuration

All settings come from environment variables; [.env.example](.env.example) lists every one
with an explanation. Secrets never go in the repository: locally they live in a git-ignored
`.env`, and in deployment they live in the host's environment variables and GitHub Actions
secrets.

## Stack

| Part        | Choice                                                         |
|-------------|----------------------------------------------------------------|
| Backend     | Python 3.13, FastAPI, SQLAlchemy 2 (async), Alembic            |
| Database    | PostgreSQL with pgvector (Aiven free plan in production)       |
| Auth        | Supabase Auth (sign-in only; app data stays in our database)   |
| Agent / LLM | LangGraph, Gemini Flash with Groq as fallback                  |
| Embeddings  | bge-small-en-v1.5 via fastembed                                |
| Frontend    | Angular, Tailwind CSS                                          |
| Hosting     | Render (backend service, frontend static site), all free tiers |

## Deploying

Merging to `main` deploys: Backend CI, then a workflow that migrates the production
database and triggers Render; Render builds the frontend static site on its own. The
one-time setup (Render, Supabase, GitHub secrets and the keep-alive ping) is in
[docs/deploying.md](docs/deploying.md).
