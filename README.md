# GiftAI

A gift assistant that does the thinking for you. Tell it who you're shopping for, and it asks a few short questions about them, searches about 85,000 Amazon products, and comes back with up to six gifts that actually fit the person, each with a reason, a photo and a link to buy it on Amazon. It can even write the note for the card.

[Open GiftAI](https://giftai-web.onrender.com) · FastAPI, LangGraph, pgvector and Angular · my first recommendation system

<!-- Screenshot: save one as docs/chat.png and uncomment the line below.
![A chat about a gift for Dad: GiftAI asked two questions, then showed six gift cards with photos, prices and reasons](docs/chat.png)
-->

## What it does

| Part              | What it's for                                                                                                                                                                                                                                                         |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Chats**         | One chat per gift. Describe the person and the assistant asks at most four questions: who they are to you, the occasion and its date, your budget (a low and a high), and what they're into. It fills in the chat's title as it learns, like "Mom, birthday, Dec 14". |
| **Gift cards**    | Up to six picks under each reply, never more than three of a kind. Each card shows the photo, the price, the star rating, and one line on why it suits this person. If fewer than three products really fit, it says so and suggests nearby ideas instead.            |
| **Buy on Amazon** | Opens the product page in a new tab, where you pick the size or color and check out yourself. GiftAI never sees your Amazon account.                                                                                                                                  |
| **Order by**      | Works backward from the occasion and tells you the last day to order so it arrives in time.                                                                                                                                                                           |
| **Card note**     | Writes a two to four sentence note for the gift card in the tone you pick: warm, funny, heartfelt or formal. It greets them the way you refer to them ("Grandpa") and writes from your side of the relationship. Edit it, ask for another, or copy it.                |
| **Coming up**     | The sidebar lists occasions in the next 60 days with their order-by dates, and turns red when you're running out of time.                                                                                                                                             |
| **Feedback**      | Thumbs up or down on every pick. After you open a product and come back, the card asks "Did you find it on Amazon?" Products most people couldn't find sink in everyone's future results.                                                                             |
| **Sign-in**       | Password, an emailed link, or Google. Light, dark or device theme. Works on a phone, with a keyboard and with a screen reader.                                                                                                                                        |

## Why I built this

Picking a gift is weirdly hard. You know the person, you want to get them something good, and you still end up an hour deep in Amazon tabs before giving up and buying flowers, a cologne, or a gift card. I noticed I wasn't the only one. Ask anyone what they're getting their dad, their manager or a friend for their birthday, and you'll usually hear "no idea" followed by something safe and forgettable. The problem was never a lack of products. It's that nobody has the time to turn "she loves hiking and just started making pottery" into a shortlist.

So I wanted something that asks the right questions the way a thoughtful friend would, and then just shows me a handful of good options. The part that excited me most was how it would pick them. I'd always wondered how Amazon and Netflix decide what to show you next, and I had never built a recommendation system myself. GiftAI was my excuse to learn: embeddings and meaning search, collaborative filtering trained on millions of real reviews, and a ranker that blends the two. Halfway through, it also taught me how to wrap all of that in an LLM agent without letting the LLM make things up.

The original plan went further. GiftAI was supposed to put the gift into your Amazon cart for you, and eventually place the order. That didn't make it (see [Status and known limits](#status-and-known-limits)), but every other part of the first idea did: the guided conversation, the recommendations, and a gifting "rulebook" so the assistant knows what makes a gift thoughtful and not just relevant.

I started shaping the idea at the start of November 2026, wrote the first code on November 3, and shipped it in eight milestones over the following month. I built it for fun, and to finally understand what goes on behind "customers who bought this also bought".

## How it's built

```mermaid
flowchart LR
  Web["Angular app<br/>(Render static site)"] -->|Supabase JWT| API["FastAPI + LangGraph agent<br/>(Docker on Render)"]
  Web -->|sign-in| Auth["Supabase Auth"]
  API --> DB[("PostgreSQL + pgvector<br/>(Aiven)")]
  API --> LLM["Gemini Flash<br/>(Groq as fallback)"]
  Laptop["Offline pipelines<br/>(local)"] -->|catalog, neighbors, rules| DB
  Ping["FastCron<br/>(every 10 min)"] -->|/health/ready| API
```

| Part       | Choice                                                         | Why                                                                                                                         |
| ---------- | -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| API        | Python 3.13, FastAPI, async SQLAlchemy 2, Alembic              | One package per feature (router, service, repository, models, schemas), mypy strict, one error format everywhere            |
| Agent      | LangGraph, Gemini Flash with Groq as fallback                  | Each turn is a small graph; every LLM answer is structured JSON checked against a schema before it's used                   |
| Search     | bge-small-en-v1.5 embeddings via fastembed, pgvector HNSW      | Runs on the CPU with no API calls or limits; half-precision vectors keep 85,000 products inside a free 1 GB database        |
| Also liked | ALS collaborative filtering (`implicit`)                       | Trained offline on 4 and 5 star reviews from the Amazon Reviews 2023 dataset                                                |
| Sign-in    | Supabase Auth, tokens verified in the API with its public keys | Supabase only handles passwords and Google; all app data stays in my own database                                           |
| Web        | Angular, signals, Tailwind CSS                                 | Standalone components, every page lazy loaded, TypeScript types generated from the API so a breaking change fails the build |
| Hosting    | Render (API and static site), Aiven Postgres, all free         | Merging to `main` runs CI, migrates the database, then redeploys. No credit card anywhere                                   |

### How a gift gets picked

This is the part I built the project to learn. Every reply that suggests gifts goes through five steps:

1. **Understand.** The LLM reads the conversation and updates a profile of the person: relationship, occasion, date, budget, interests, personality and anything to avoid.
2. **Ask or suggest.** If something important is missing, it asks one question (four at most). If you ask for ideas sooner, it skips ahead.
3. **Find candidates.** The LLM writes a few product searches. Each one is turned into an embedding and matched by meaning, so "gift for someone into specialty coffee" finds a pour-over kit that never says "gift". The best hits then pull in their "also liked" neighbors from ALS. That gives a few hundred products within about 25% of the budget.
4. **Rank.** A hand-tuned score keeps the best 20: relevance 50%, budget fit 25%, rating 12%, number of reviews 8% and how recent the reviews are 5%. Products you've already seen drop back, products people couldn't find on Amazon count for a quarter, and no more than three come from the same category.
5. **Pick and explain.** The LLM chooses up to six of those 20 that genuinely fit, guided by the gifting rules that fit this relationship, occasion and budget, and says why each one suits the person. It may only mention interests you actually gave. Any product or rule it names that wasn't on the list it was given is thrown out, so it can't invent a gift, and nothing is added to pad the list. If fewer than three fit, it tells you honestly what it couldn't find and suggests nearby ideas.

The gifting rules are a rulebook of 77 do's and don'ts I distilled from six sources: _Giftology_, Lewis Hyde's _The Gift_, _The 5 Love Languages_, and three research papers on gift giving. An LLM drafted candidate rules from each chapter, similar ones were grouped together, and I approved, edited or rejected every single one. Only the rules and their citations are in this repo. The books stay on my laptop.

## Run it on your machine

You need Docker and a free [Supabase](https://supabase.com) project, which is only used for sign-in.

```bash
git clone https://github.com/akhilreddy6g/GiftAI.git
cd GiftAI
cp .env.example .env      # then set SUPABASE_URL and SUPABASE_ANON_KEY
docker compose up --build
```

That one command starts four things in order: Postgres with pgvector, a one-off job that applies the migrations, the API and the web app. Check that it worked:

```bash
curl http://localhost:8000/health/ready
# {"status":"ok","database":"ok","vector_extension":"ok"}
```

Then, in the Supabase dashboard under **Authentication > URL Configuration**, add `http://localhost:4200/auth/callback` to the Redirect URLs, open http://localhost:4200 and sign up. The interactive API docs are at http://localhost:8000/docs.

For the assistant to reply, add a free `GEMINI_API_KEY` (and optionally `GROQ_API_KEY`) to `.env`. Without one, chats still work and the assistant says it's switched off.

<details>
<summary>Useful extras</summary>

**Fill the product catalog.** The database starts empty. The catalog pipeline downloads the dataset, picks giftable products, embeds them, trains ALS and loads everything. Try it on one small category first:

```bash
cd backend
uv sync
export DATABASE_URL=postgresql://giftai:giftai@localhost:5432/giftai
uv run python -m pipelines.catalog all --categories Musical_Instruments --scale 0.5
```

Each load replaces the whole catalog in the database it points at, so only run this trial against your local database, never production. Leave out `--categories` and `--scale` for the full catalog. It downloads several GB and the embedding step takes a while on a laptop CPU. The ALS evaluation lands in `backend/data/catalog/neighbors_report.json`.

**Load the gifting rules.**

```bash
uv run python -m pipelines.rulebook seed
```

It reports 77 active and 33 retired rules. The steps for building a rulebook from your own books are in the [backend README](backend/README.md#building-the-rulebook).

**Call the API by hand.** Create a user in Supabase, then get a token for it:

```bash
TOKEN=$(uv run python scripts/get_access_token.py you@example.com)
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/me
```

**Run the checks CI runs.** From `backend/`: `uv run ruff check .`, `uv run mypy` and `uv run pytest`. From `frontend/`: `npm run lint`, `npm test` and `npm run build`.

**Deploy your own copy.** The one-time Render, Aiven, Supabase and FastCron setup is in [docs/deploying.md](docs/deploying.md).

</details>

## Decisions

**A public dataset instead of live Amazon search.** Amazon's product API needs an Associates account that already has sales, and scraping breaks its terms. So the catalog comes from the [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/) dataset: real products with real reviews, linked to their live pages. The cost is that prices are from 2023 (the app says so on every card) and some listings have gone. To soften that, the catalog only keeps products still being reviewed in the dataset's final year, every product has an Amazon search link as a fallback, and the "Did you find it?" vote quietly pushes dead listings down.

**Buy on Amazon, not add to cart.** The plan was a one-tap link that drops every pick into your Amazon cart. It turned out the dataset identifies each product by its family (every size and color together), and Amazon can't put a family in a cart, so the link opened an empty cart. Opening the product page and letting you pick the variant always works. Ordering for you was dropped earlier: it would mean storing Amazon passwords and automating a browser against Amazon's terms.

**The ML runs on my laptop, the server only reads the results.** The dataset is several GB and training ALS needs far more memory than Render's free 512 MB. The pipeline builds the embeddings and neighbor lists offline and loads them into Postgres in one transaction, so the server just runs SQL.

**My own rulebook, not the books.** Feeding whole books into a retrieval system would mean hosting copyrighted text on a public app, and it retrieves noisily anyway. Short, tagged rules in my own words can be filtered exactly by relationship, occasion and budget, which is predictable and easy to test.

**Free LLMs, shared fairly.** Gemini's free quota is shared by every user, so each turn makes at most two LLM calls, Groq takes over when Gemini is busy, and each account gets 40 replies a day. A reply that fails saves nothing, so you can just send again without a duplicate message.

## What I learned

- **Recommendation systems are a pipeline, not a model.** I expected one clever algorithm. What works is cheap retrieval to get a few hundred candidates, then a slower, smarter step to rank them, then rules on top.
- **Cold start is real.** "People like you also bought" is useless when every user is new and shopping for someone else. Item-to-item neighbors learned from other people's reviews were the way around it.
- **Measure against something dumb.** ALS only means something next to a popularity baseline. On the full catalog it found the held-out product in its top 10 about three times as often as just recommending the most popular items (Recall@10 of 0.019 against 0.006).
- **Embeddings are surprisingly approachable.** A 70 MB open model on a CPU was enough for search by meaning. Storing the vectors at half precision cut their size in half with no difference I could notice.
- **Never trust the LLM's output blindly.** Asking for JSON that matches a schema, then checking every product and rule id against what it was actually given, removed a whole class of made-up answers.
- **Free tiers shape the design.** A 1 GB database, a server that sleeps after 15 minutes and 512 MB of memory decided more of the architecture than any framework did.
- **An honest "I couldn't find that" beats a confident wrong answer.** Early on, the agent always showed five or six picks, even when none fit, and the LLM invented reasons to justify them. Letting it return fewer, and say so, made it trustworthy.
- **The data never says what you think it says.** One of my gifting sources used "partner" to mean business partner, while the app means a romantic one. Reviewing all 110 drafted rules by hand caught it, and 33 rules were retired.

## Status and known limits

GiftAI is live and I still work on it. Things to know:

- **Prices are from 2023.** The catalog is a snapshot, so the real price on Amazon may differ, and some products may be gone.
- **Amazon US only.** One store, one country, for now.
- **You still check out yourself.** GiftAI stops at the product page. It never touches your Amazon account.
- **Feedback isn't retraining anything yet.** Clicks, thumbs and "Buy on Amazon" presses are logged, and "couldn't find it" votes already affect ranking, but the ALS model is still trained only on the 2023 reviews. Feeding GiftAI's own feedback back into training is next.
- **Reminders only show inside the app.** "Coming up" lists your upcoming occasions, but nothing emails you yet.

---

Built by Akhil Reddy Gaddam · [Portfolio](https://akhil-reddy-gaddam.onrender.com)
