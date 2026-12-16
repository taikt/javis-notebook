# Javis Notebook

![Javis Notebook](../assets/social-preview.png)

[English](../../README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Português (BR)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Bahasa Indonesia](README.id.md) · Español · [Tiếng Việt](README.vi.md)

> Una alternativa de código abierto a NotebookLM — sube tus documentos, conversa con ellos mediante un asistente RAG y obtén respuestas fundamentadas con citas.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](../../LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-7-646cff.svg)](https://vite.dev/)

## Características

- 🔐 **Autenticación Google OAuth 2.0 + JWT**
- 📚 **Gestión de cuadernos** — organiza las fuentes en cuadernos
- 📄 **Soporte multiformato** — PDF, DOCX, PPTX, XLSX, TXT, Markdown y archivos de código
- 🤖 **Chat impulsado por RAG** con citas basadas en tus fuentes
- 🔍 **Búsqueda vectorial FAISS** con embeddings multilingües y etapa de reranking
- 💬 **Respuestas en streaming** desde Copilot CLI
- 💾 **Persistencia PostgreSQL** + **caché Redis**
- 🐳 **Despliegue con Docker Compose** en local y en producción

## Por qué Javis Notebook

| | Javis Notebook |
|---|---|
| Acceso | Autoalojado, código abierto (MIT) |
| Privacidad | Tus documentos y vectores permanecen en tu propia máquina |
| RAG | FAISS + embeddings multilingües + reranking cross-encoder + citas |
| LLM | Trae tu propio proveedor (Copilot CLI) |
| Coste | Sin suscripciones — gratis en local |

## Stack tecnológico

| Capa | Stack |
|---|---|
| **Backend** | FastAPI, SQLAlchemy, Alembic, LangChain, FAISS, HuggingFace embeddings, sentence-transformers |
| **Base de datos** | PostgreSQL 15 |
| **Caché** | Redis 7 |
| **Auth** | Google OAuth 2.0 + JWT |
| **Análisis de documentos** | PyMuPDF, pandas |
| **Frontend** | React 19, TypeScript, Vite 7, Tailwind CSS 4, TanStack Query, Zustand, react-router-dom |
| **Despliegue** | Docker, Docker Compose, Nginx |

## Arquitectura

```mermaid
flowchart LR
    U[Navegador · SPA React] -->|REST /api/v1| B[Backend FastAPI]
    B --> DB[(PostgreSQL)]
    B --> R[(Redis)]
    B --> V[(Índice vectorial FAISS)]
    B --> E[Modelos de embedding y rerank]
    B --> L[Proveedor LLM]
    B --> S[(Almacenamiento local)]
```

## Inicio rápido

### 1. Clona el repositorio

```bash
git clone git@github.com:taikt/javis-notebook.git
cd javis-notebook
```

### 2. Ejecuta con Docker Compose (recomendado)

```bash
cd backend
cp .env.example .env    # luego rellena los valores (ver Variables de entorno)
docker compose up -d --build
```

- Frontend: <http://localhost:3000>
- Documentación de la API: <http://localhost:8000/api/docs>

### 3. O ejecuta localmente para desarrollo

**Backend**

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate
pip install -r requirements.txt

# Inicia la infraestructura (Postgres + Redis)
docker compose up -d db redis

# Crea las tablas / ejecuta migraciones
alembic upgrade head

# Inicia el servidor de la API
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend**

```bash
cd frontend
npm install
npm run dev                     # => http://localhost:5173
```

## Variables de entorno

El backend se configura mediante `backend/.env` (lista completa en `backend/app/config.py`).

| Variable | Descripción |
|---|---|
| `DATABASE_URL` | Cadena de conexión de PostgreSQL |
| `REDIS_URL` | Cadena de conexión de Redis |
| `SECRET_KEY` | Secreto de firma JWT |
| `GOOGLE_CLIENT_ID` | Client ID de Google OAuth |
| `GOOGLE_CLIENT_SECRET` | Client secret de Google OAuth |
| `GOOGLE_REDIRECT_URI` | URL de callback de Google OAuth |
| `CORS_ORIGINS` | Orígenes de frontend permitidos |
| `EMBEDDING_MODEL` | Nombre del modelo de embedding (por defecto: `paraphrase-multilingual-MiniLM-L12-v2`) |
| `RERANK_MODEL` | Nombre del modelo de rerank (por defecto: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`) |
| `UPLOAD_DIR` / `VECTOR_INDEX_DIR` | Rutas de almacenamiento local |

## Estructura del proyecto

```
javis-notebook/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Manejadores de rutas (auth, notebooks, sources, chat, health, settings)
│   │   ├── core/           # Base de datos, caché, seguridad, almacenamiento, contraseñas
│   │   ├── models/         # Modelos SQLAlchemy
│   │   ├── repositories/   # Capa de acceso a datos
│   │   ├── schemas/        # Esquemas Pydantic
│   │   └── services/       # Lógica de negocio + RAG (embeddings, reranker, vector store)
│   ├── alembic/            # Migraciones de base de datos
│   ├── docker-compose.yml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # Cliente API + hooks de React Query
│   │   ├── components/     # Componentes UI reutilizables
│   │   ├── pages/          # Páginas (Login, Notebooks, Chat, Settings, ...)
│   │   └── store/          # Stores de Zustand
│   └── package.json
├── docs/i18n/              # READMEs localizados
├── LICENSE                 # Licencia MIT
└── CONTRIBUTING.md         # Guía de contribución
```

## Descripción general de la API

Todos los endpoints tienen el prefijo `/api/v1`.

| Grupo | Endpoints |
|---|---|
| Salud | `GET /health` |
| Auth | Login/callback de Google OAuth, registro, login, refresh |
| Cuadernos | CRUD `/notebooks` |
| Fuentes | Subir, listar y eliminar fuentes dentro de un cuaderno |
| Chat | Enviar mensajes, respuestas en streaming con citas |
| Configuración | Leer/actualizar ajustes de usuario y LLM |

Referencia interactiva de la API: <http://localhost:8000/api/docs>

## Contribuir

¡Las contribuciones son bienvenidas! Lee [CONTRIBUTING.md](../../CONTRIBUTING.md) para conocer el flujo de trabajo, las convenciones de código y cómo ejecutar las comprobaciones antes de abrir un pull request.

## Licencia

Publicado bajo la [Licencia MIT](../../LICENSE). Gratis para uso personal y comercial.
