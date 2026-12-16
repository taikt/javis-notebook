# NotebookLM Backend

FastAPI backend with Retrieval-Augmented Generation (RAG) for document Q&A.

## Features

- 🔐 Google OAuth authentication
- 📚 Notebook management
- 📄 Multi-format document support (PDF, DOCX, PPTX, XLSX, TXT, MD, code files)
- 🤖 RAG-powered chat with citations
- 🔍 FAISS vector search
- 💾 PostgreSQL database
- ⚡ Redis caching

## Tech Stack

- **Framework**: FastAPI
- **Database**: PostgreSQL + SQLAlchemy
- **Cache**: Redis
- **RAG**: LangChain + FAISS + HuggingFace Embeddings
- **Auth**: Google OAuth 2.0 + JWT
- **Document Processing**: PyMuPDF, python-docx, python-pptx

## Database Migration

Purpose: Track and apply database schema changes (create/drop tables, add/update columns, indexes, constraints) made in your models. Migration keeps schema history and synchronizes between dev, CI, and production.

Run migration whenever you change models (e.g., add models/token.py or update User).

```bash
# Go to backend folder
cd backend
mkdir alembic/versions
# Create migration automatically from current models
alembic revision --autogenerate -m "Add tokens table"

# Apply migration to database
alembic upgrade head
```

Check migration status/history:

```bash
alembic current        # Show current DB revision
alembic history        # Show migration history
alembic downgrade -1   # Rollback one migration (careful)
```

## Run Server

```bash
# Activate virtual environment
.\venv\Scripts\activate
cd backend

# Start Docker Desktop
docker compose -f docker-compose.yml up -d db redis
docker ps   # Check container status

# Start backend server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Debug

If a process is occupying port 6379:

```powershell
netstat -ano | findstr :6379
Stop-Process -Id <PID> -Force
```


