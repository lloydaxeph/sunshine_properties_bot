# Sunshine Properties AI Chatbot

A production-style simulation of a RAG (Retrieval-Augmented Generation) customer-support chatbot for a fictional Philippine real estate company, built as a learning project. See [`documentation/index.html`](documentation/index.html) for the full interactive tutorial covering RAG, embeddings, vector search, prompt engineering, and every architectural decision made here.

**Stack:** React + TypeScript + Vite + Tailwind (frontend) · Python + FastAPI (backend) · Supabase Postgres + pgvector (database + vector store) · OpenAI (chat + embeddings).

## Prerequisites

- Python 3.11+
- Node.js 20+
- A Supabase account (free tier works)
- An OpenAI API key with billing enabled

## 1. Supabase Setup

1. Go to [supabase.com](https://supabase.com), sign in, and click **New Project**. Choose any name/region and set a database password (save it).
2. Once the project is ready, open **SQL Editor** in the left sidebar and click **New query**.
3. Open [`backend/app/db/schema.sql`](backend/app/db/schema.sql) in this repo, copy its entire contents, paste into the SQL editor, and click **Run**. This enables the `vector` extension and creates the three tables (`knowledge_base_documents`, `conversations`, `messages`) plus their indexes.
4. Go to **Project Settings → Database → Connection string**, select the **URI** tab, and copy the connection string. Replace `[YOUR-PASSWORD]` in it with the database password you set in step 1. This is your `SUPABASE_DB_URL`.

## 2. Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
copy .env.example .env
```

Edit `backend/.env` and fill in:
- `OPENAI_API_KEY` — your OpenAI key
- `SUPABASE_DB_URL` — the connection string from step 1.4

Run the backend:

```bash
uvicorn app.main:app --reload --port 8000
```

The app fails fast at startup if `OPENAI_API_KEY` or `SUPABASE_DB_URL` are missing — check the terminal output if it doesn't start.

## 3. Index the Knowledge Base

The knowledge base (`data/knowledge_base/**/*.md`) must be chunked, embedded, and loaded into Supabase before the chatbot can answer anything. This is a one-time (or "whenever content changes") manual step, not something that runs automatically on each request.

```bash
cd backend
python scripts/index_knowledge_base.py --dry-run   # preview chunk counts, no API calls, no writes
python scripts/index_knowledge_base.py              # actually embed and upload
```

Re-run this script any time you add, edit, or remove a file under `data/knowledge_base/`.

## 4. Frontend Setup

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

`frontend/.env` only needs `VITE_API_BASE_URL`, which already defaults to `http://localhost:8000` — no edits needed unless your backend runs on a different host/port.

Open the printed local URL (default `http://localhost:5173`).

## 5. Verify It Works

```bash
curl http://localhost:8000/api/health
```

Should return `{"status":"ok","database_connected":true,"openai_configured":true}`.

Then open the frontend in a browser and ask: *"What financing options do you offer?"* — the reply should cite information actually present in `data/knowledge_base/process/financing_bank.md` and `financing_in_house.md`. Ask something outside the knowledge base (e.g. *"Do you have properties in Japan?"*) — Maya should say she can't find that information, not make something up.

## 6. Deploy

The frontend (static) and backend (long-lived ASGI process) deploy to two different platforms — Cloudflare Pages cannot run the FastAPI backend.

### 6a. Backend → Railway

1. Go to [railway.app](https://railway.app), sign in, and click **New Project → Deploy from GitHub repo**. Select this repo (push it to GitHub first if you haven't).
2. Railway will detect a Python project. Set the **Root Directory** to `backend`.
3. Under **Settings → Deploy**, set the start command:
   ```
   uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
4. Under **Variables**, add every var from `backend/.env` as a Railway environment variable (never commit `.env` itself):
   - `OPENAI_API_KEY`
   - `OPENAI_CHAT_MODEL`
   - `OPENAI_EMBEDDING_MODEL`
   - `SUPABASE_DB_URL` (use the Session pooler connection string, not direct connection — direct is IPv6-only and will fail to connect from most hosts)
   - `RETRIEVAL_TOP_K`, `RETRIEVAL_SIMILARITY_THRESHOLD`, `MAX_HISTORY_TURNS`
   - `CORS_ALLOWED_ORIGINS` — set this to your Cloudflare Pages URL once you have it (step 6b), e.g. `https://sunshine-properties.pages.dev`
   - `LOG_LEVEL`
5. Deploy. Railway gives you a public URL like `https://your-app.up.railway.app`. Verify with:
   ```bash
   curl https://your-app.up.railway.app/api/health
   ```

### 6b. Frontend → Cloudflare Pages

1. Push this repo to GitHub if you haven't already.
2. Go to the [Cloudflare dashboard](https://dash.cloudflare.com) → **Workers & Pages → Create → Pages → Connect to Git**. Select this repo.
3. Set build configuration:
   - **Root directory:** `frontend`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
4. Under **Environment variables**, add:
   - `VITE_API_BASE_URL` — your Railway backend URL from step 6a (e.g. `https://your-app.up.railway.app`)
5. Deploy. Cloudflare gives you a URL like `https://sunshine-properties.pages.dev`.
6. Go back to Railway and update `CORS_ALLOWED_ORIGINS` to this exact URL, then redeploy the backend — otherwise the deployed frontend's requests will be blocked by CORS.

### 6c. Verify

Open the Cloudflare Pages URL in a browser and run the same test from step 5 (ask a knowledge-base question, confirm a real answer comes back, confirm an out-of-scope question is declined).

## Project Structure

```
data/knowledge_base/    Source content (Markdown) for the RAG pipeline
backend/app/             FastAPI app: config, services, RAG pipeline, prompts, API routes
backend/scripts/         Offline indexing CLI
frontend/src/            React chat UI (single feature: features/chat)
documentation/index.html Interactive tutorial explaining the entire system
```

## Learn More

Full architecture explanation, RAG/embeddings/vector-search tutorial, prompt engineering rationale, how-to guides (add a property, re-index, swap models), and deployment/scaling/security considerations: [`documentation/index.html`](documentation/index.html).
