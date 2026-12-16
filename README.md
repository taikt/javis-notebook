# Javis Notebook

![Javis Notebook](docs/assets/social-preview.png)

English · [简体中文](docs/i18n/README.zh-CN.md) · [日本語](docs/i18n/README.ja.md) · [한국어](docs/i18n/README.ko.md) · [Français](docs/i18n/README.fr.md) · [Português (BR)](docs/i18n/README.pt-BR.md) · [Türkçe](docs/i18n/README.tr.md) · [Bahasa Indonesia](docs/i18n/README.id.md) · [Español](docs/i18n/README.es.md) · [Tiếng Việt](docs/i18n/README.vi.md)

> An open-source NotebookLM alternative — upload your documents, chat with them through a RAG-powered assistant, and get grounded answers with citations.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-7-646cff.svg)](https://vite.dev/)

## Features

- 🔐 **Google OAuth 2.0 + JWT** authentication
- 📚 **Notebook management** — organize sources into notebooks
- 📄 **Multi-format document support** — PDF, DOCX, PPTX, XLSX, TXT, Markdown, and code files
- 🤖 **RAG-powered chat** with citations grounded in your sources
- 🔍 **FAISS vector search** with multilingual embeddings and a reranking stage
- 💬 **Streaming responses** from the Copilot CLI
- 💾 **PostgreSQL** persistence + **Redis** caching
- 🐳 **Docker Compose** deployment for local and production

## Why Javis Notebook

| | Javis Notebook |
|---|---|
| Access | Self-hosted, open source (MIT) |
| Privacy | Your documents and vectors stay on your own machine |
| RAG | FAISS + multilingual embeddings + cross-encoder reranking + citations |
| LLM | Bring your own provider (Copilot CLI) |
| Cost | No subscriptions — run it locally for free |

## Tech Stack

| Layer | Stack |
|---|---|
| **Backend** | FastAPI, SQLAlchemy, Alembic, LangChain, FAISS, HuggingFace embeddings, sentence-transformers |
| **Database** | PostgreSQL 15 |
| **Cache** | Redis 7 |
| **Auth** | Google OAuth 2.0 + JWT |
| **Document parsing** | PyMuPDF, pandas |
| **Frontend** | React 19, TypeScript, Vite 7, Tailwind CSS 4, TanStack Query, Zustand, react-router-dom |
| **Deployment** | Docker, Docker Compose, Nginx |

## Architecture

```mermaid
flowchart LR
    U[Browser · React SPA] -->|REST /api/v1| B[FastAPI Backend]
    B --> DB[(PostgreSQL)]
    B --> R[(Redis)]
    B --> V[(FAISS Vector Index)]
    B --> E[Embedding & Rerank Models]
    B --> L[LLM Provider]
    B --> S[(Local Storage)]
```

## Quick Start

### 1. Clone the repository

```bash
git clone git@github.com:taikt/javis-notebook.git
cd javis-notebook
```

### 2. Run with Docker Compose (recommended)

```bash
cd backend
cp .env.example .env    # then fill in the values (see Environment Variables)
docker compose up -d --build
```

- Frontend: <http://localhost:3000>
- Backend API docs: <http://localhost:8000/api/docs>

### 3. Or run locally for development

**Backend**

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate
pip install -r requirements.txt

# Start infrastructure (Postgres + Redis)
docker compose up -d db redis

# Create the database tables / run migrations
alembic upgrade head

# Start the API server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend**

```bash
cd frontend
npm install
npm run dev                     # => http://localhost:5173
```

## Environment Variables

The backend is configured through `backend/.env` (see `backend/app/config.py` for the full list).

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `REDIS_URL` | Redis connection string |
| `SECRET_KEY` | JWT signing secret |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret |
| `GOOGLE_REDIRECT_URI` | Google OAuth callback URL |
| `CORS_ORIGINS` | Allowed frontend origins |
| `EMBEDDING_MODEL` | Embedding model name (default: `paraphrase-multilingual-MiniLM-L12-v2`) |
| `RERANK_MODEL` | Reranker model name (default: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`) |
| `UPLOAD_DIR` / `VECTOR_INDEX_DIR` | Local storage paths |

## Project Structure

```
javis-notebook/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Route handlers (auth, notebooks, sources, chat, health, settings)
│   │   ├── core/           # Database, cache, security, storage, password helpers
│   │   ├── models/         # SQLAlchemy models
│   │   ├── repositories/   # Data-access layer
│   │   ├── schemas/        # Pydantic schemas
│   │   └── services/       # Business logic + RAG (embeddings, reranker, vector store)
│   ├── alembic/            # Database migrations
│   ├── docker-compose.yml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # API client + React Query hooks
│   │   ├── components/     # Reusable UI components
│   │   ├── pages/          # Route pages (Login, Notebooks, Chat, Settings, ...)
│   │   └── store/          # Zustand stores
│   └── package.json
├── docs/i18n/              # Localized READMEs
├── LICENSE                 # MIT License
└── CONTRIBUTING.md         # Contribution guide
```

## API Overview

All endpoints are prefixed with `/api/v1`.

| Group | Endpoints |
|---|---|
| Health | `GET /health` |
| Auth | Google OAuth login/callback, register, login, refresh |
| Notebooks | CRUD `/notebooks` |
| Sources | Upload, list, delete sources within a notebook |
| Chat | Send messages, stream answers with citations |
| Settings | Read/update user and LLM settings |

Interactive API reference: <http://localhost:8000/api/docs>

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow, coding conventions, and how to run checks before opening a pull request.

## Related projects

More open-source projects by the same author:

| Project | What it is |
|---|---|
| [wiki-llm](https://github.com/taikt/wiki-llm) | LLM-powered personal wiki with hybrid RAG — web app, Electron desktop app and VS Code extension |
| [free-llm-picker](https://github.com/taikt/free-llm-picker) | VS Code extension: use free LLM providers (OpenRouter, Groq, Gemini, NVIDIA NIM…) inside Copilot Chat |
| [llm-wiki-skill](https://github.com/taikt/llm-wiki-skill) | Agent skill that turns your notes and documents into a personal markdown LLM wiki |
| [cpp-executor](https://github.com/taikt/cpp-executor) | High-performance C++20 event loop framework — messages, timers, promises and coroutines |

---

## License

Released under the [MIT License](LICENSE). Free for personal and commercial use.
