# Sunshine Properties AI Chatbot

An AI-powered customer support chatbot for **Sunshine Properties**, a fictional Philippine real estate company, built to answer buyer questions about properties, financing, reservations, and company policies using Retrieval-Augmented Generation (RAG).

Ask it things like:
- "What financing options do you offer?"
- "Tell me about Sunshine Meadows Pavia."
- "What documents do I need to reserve a unit?"

The chatbot answers using only information from the company's actual knowledge base — if it doesn't know something, it says so instead of making it up.

## Tech Stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS
- **Backend:** Python, FastAPI
- **Database / Vector Store:** Supabase (Postgres + pgvector)
- **AI:** OpenAI (chat + embeddings)

## Project Structure

```
data/knowledge_base/    Source content (Markdown) for the chatbot's knowledge base
backend/                 FastAPI backend and RAG pipeline
frontend/                React chat UI
documentation/           Interactive tutorial explaining how the system works
```

## Learn More

- **How it works, in depth:** [`documentation/index.html`](documentation/index.html) — covers RAG, embeddings, vector search, and prompt engineering.
- **Setup, local development, and deployment:** [`DEVELOPERS_README.md`](DEVELOPERS_README.md).

## Disclaimer

Sunshine Properties is a fictional company created for this project. No real listings, prices, or transactions are involved.
