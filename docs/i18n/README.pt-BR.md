# Javis Notebook

![Javis Notebook](../assets/social-preview.png)

[English](../../README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Français](README.fr.md) · Português (BR) · [Türkçe](README.tr.md) · [Bahasa Indonesia](README.id.md) · [Español](README.es.md) · [Tiếng Việt](README.vi.md)

> Uma alternativa open source ao NotebookLM — envie seus documentos, converse com eles por um assistente RAG e receba respostas com citações.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](../../LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-7-646cff.svg)](https://vite.dev/)

## Funcionalidades

- 🔐 **Autenticação Google OAuth 2.0 + JWT**
- 📚 **Gerenciamento de cadernos** — organize as fontes em cadernos
- 📄 **Suporte a vários formatos** — PDF, DOCX, PPTX, XLSX, TXT, Markdown e arquivos de código
- 🤖 **Chat com RAG** com citações baseadas nas suas fontes
- 🔍 **Busca vetorial FAISS** com embeddings multilíngues e etapa de reranking
- 💬 **Respostas em streaming** do Copilot CLI
- 💾 **Persistência PostgreSQL** + **cache Redis**
- 🐳 **Implantação com Docker Compose** local e em produção

## Por que Javis Notebook

| | Javis Notebook |
|---|---|
| Acesso | Auto-hospedado, open source (MIT) |
| Privacidade | Seus documentos e vetores ficam na sua máquina |
| RAG | FAISS + embeddings multilíngues + reranking cross-encoder + citações |
| LLM | Traga seu provedor (Copilot CLI) |
| Custo | Sem assinaturas — grátis para rodar localmente |

## Stack tecnológico

| Camada | Stack |
|---|---|
| **Backend** | FastAPI, SQLAlchemy, Alembic, LangChain, FAISS, HuggingFace embeddings, sentence-transformers |
| **Banco de dados** | PostgreSQL 15 |
| **Cache** | Redis 7 |
| **Auth** | Google OAuth 2.0 + JWT |
| **Parsing de documentos** | PyMuPDF, pandas |
| **Frontend** | React 19, TypeScript, Vite 7, Tailwind CSS 4, TanStack Query, Zustand, react-router-dom |
| **Implantação** | Docker, Docker Compose, Nginx |

## Arquitetura

```mermaid
flowchart LR
    U[Navegador · SPA React] -->|REST /api/v1| B[Backend FastAPI]
    B --> DB[(PostgreSQL)]
    B --> R[(Redis)]
    B --> V[(Índice vetorial FAISS)]
    B --> E[Modelos de embedding e rerank]
    B --> L[Provedor LLM]
    B --> S[(Armazenamento local)]
```

## Início rápido

### 1. Clone o repositório

```bash
git clone git@github.com:taikt/javis-notebook.git
cd javis-notebook
```

### 2. Execute com Docker Compose (recomendado)

```bash
cd backend
cp .env.example .env    # depois preencha os valores (veja Variáveis de ambiente)
docker compose up -d --build
```

- Frontend: <http://localhost:3000>
- Documentação da API: <http://localhost:8000/api/docs>

### 3. Ou execute localmente para desenvolvimento

**Backend**

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate
pip install -r requirements.txt

# Inicie a infraestrutura (Postgres + Redis)
docker compose up -d db redis

# Crie as tabelas / execute as migrações
alembic upgrade head

# Inicie o servidor da API
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend**

```bash
cd frontend
npm install
npm run dev                     # => http://localhost:5173
```

## Variáveis de ambiente

O backend é configurado via `backend/.env` (lista completa em `backend/app/config.py`).

| Variável | Descrição |
|---|---|
| `DATABASE_URL` | String de conexão do PostgreSQL |
| `REDIS_URL` | String de conexão do Redis |
| `SECRET_KEY` | Segredo de assinatura JWT |
| `GOOGLE_CLIENT_ID` | Client ID do Google OAuth |
| `GOOGLE_CLIENT_SECRET` | Client secret do Google OAuth |
| `GOOGLE_REDIRECT_URI` | URL de callback do Google OAuth |
| `CORS_ORIGINS` | Origens do frontend permitidas |
| `EMBEDDING_MODEL` | Nome do modelo de embedding (padrão: `paraphrase-multilingual-MiniLM-L12-v2`) |
| `RERANK_MODEL` | Nome do modelo de rerank (padrão: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`) |
| `UPLOAD_DIR` / `VECTOR_INDEX_DIR` | Caminhos de armazenamento local |

## Estrutura do projeto

```
javis-notebook/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Handlers de rota (auth, notebooks, sources, chat, health, settings)
│   │   ├── core/           # Banco, cache, segurança, armazenamento, senhas
│   │   ├── models/         # Modelos SQLAlchemy
│   │   ├── repositories/   # Camada de acesso a dados
│   │   ├── schemas/        # Schemas Pydantic
│   │   └── services/       # Lógica de negócio + RAG (embeddings, reranker, vector store)
│   ├── alembic/            # Migrações de banco de dados
│   ├── docker-compose.yml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # Cliente API + hooks React Query
│   │   ├── components/     # Componentes de UI reutilizáveis
│   │   ├── pages/          # Páginas (Login, Notebooks, Chat, Settings, ...)
│   │   └── store/          # Stores Zustand
│   └── package.json
├── docs/i18n/              # READMEs localizados
├── LICENSE                 # Licença MIT
└── CONTRIBUTING.md         # Guia de contribuição
```

## Visão geral da API

Todos os endpoints têm o prefixo `/api/v1`.

| Grupo | Endpoints |
|---|---|
| Saúde | `GET /health` |
| Auth | Login/callback Google OAuth, registro, login, refresh |
| Cadernos | CRUD `/notebooks` |
| Fontes | Upload, listagem e exclusão de fontes de um caderno |
| Chat | Enviar mensagens, respostas em streaming com citações |
| Configurações | Ler/atualizar configurações de usuário e LLM |

Referência interativa da API: <http://localhost:8000/api/docs>

## Como contribuir

Contribuições são bem-vindas! Leia o [CONTRIBUTING.md](../../CONTRIBUTING.md) para o fluxo de trabalho, convenções de código e como rodar as verificações antes de abrir um pull request.

## Licença

Publicado sob a [Licença MIT](../../LICENSE). Gratuito para uso pessoal e comercial.
