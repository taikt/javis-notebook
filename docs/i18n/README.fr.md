# Javis Notebook

![Javis Notebook](../assets/social-preview.png)

[English](../../README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · Français · [Português (BR)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Bahasa Indonesia](README.id.md) · [Español](README.es.md) · [Tiếng Việt](README.vi.md)

> Une alternative open source à NotebookLM — importez vos documents, discutez-en via un assistant RAG et obtenez des réponses sourcées avec citations.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](../../LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-7-646cff.svg)](https://vite.dev/)

## Fonctionnalités

- 🔐 **Authentification Google OAuth 2.0 + JWT**
- 📚 **Gestion de carnets** — organisez vos sources en carnets
- 📄 **Prise en charge multi-formats** — PDF, DOCX, PPTX, XLSX, TXT, Markdown et fichiers de code
- 🤖 **Chat propulsé par RAG** avec citations fondées sur vos sources
- 🔍 **Recherche vectorielle FAISS** avec embeddings multilingues et étape de reranking
- 💬 **Réponses en streaming** depuis Copilot CLI
- 💾 **Persistance PostgreSQL** + **cache Redis**
- 🐳 **Déploiement Docker Compose** en local et en production

## Pourquoi Javis Notebook

| | Javis Notebook |
|---|---|
| Accès | Auto-hébergé, open source (MIT) |
| Confidentialité | Vos documents et vecteurs restent sur votre machine |
| RAG | FAISS + embeddings multilingues + reranking cross-encoder + citations |
| LLM | Apportez votre fournisseur (Copilot CLI) |
| Coût | Aucun abonnement — gratuit en local |

## Stack technique

| Couche | Stack |
|---|---|
| **Backend** | FastAPI, SQLAlchemy, Alembic, LangChain, FAISS, HuggingFace embeddings, sentence-transformers |
| **Base de données** | PostgreSQL 15 |
| **Cache** | Redis 7 |
| **Auth** | Google OAuth 2.0 + JWT |
| **Analyse de documents** | PyMuPDF, pandas |
| **Frontend** | React 19, TypeScript, Vite 7, Tailwind CSS 4, TanStack Query, Zustand, react-router-dom |
| **Déploiement** | Docker, Docker Compose, Nginx |

## Architecture

```mermaid
flowchart LR
    U[Navigateur · SPA React] -->|REST /api/v1| B[Backend FastAPI]
    B --> DB[(PostgreSQL)]
    B --> R[(Redis)]
    B --> V[(Index vectoriel FAISS)]
    B --> E[Modèles d'embedding et de rerank]
    B --> L[Fournisseur LLM]
    B --> S[(Stockage local)]
```

## Démarrage rapide

### 1. Cloner le dépôt

```bash
git clone git@github.com:taikt/javis-notebook.git
cd javis-notebook
```

### 2. Lancer avec Docker Compose (recommandé)

```bash
cd backend
cp .env.example .env    # puis renseignez les valeurs (voir Variables d'environnement)
docker compose up -d --build
```

- Frontend : <http://localhost:3000>
- Docs de l'API backend : <http://localhost:8000/api/docs>

### 3. Ou lancer en développement local

**Backend**

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows : .\venv\Scripts\activate
pip install -r requirements.txt

# Démarrer l'infrastructure (Postgres + Redis)
docker compose up -d db redis

# Créer les tables / appliquer les migrations
alembic upgrade head

# Démarrer le serveur API
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend**

```bash
cd frontend
npm install
npm run dev                     # => http://localhost:5173
```

## Variables d'environnement

Le backend se configure via `backend/.env` (liste complète dans `backend/app/config.py`).

| Variable | Description |
|---|---|
| `DATABASE_URL` | Chaîne de connexion PostgreSQL |
| `REDIS_URL` | Chaîne de connexion Redis |
| `SECRET_KEY` | Secret de signature JWT |
| `GOOGLE_CLIENT_ID` | ID client Google OAuth |
| `GOOGLE_CLIENT_SECRET` | Secret client Google OAuth |
| `GOOGLE_REDIRECT_URI` | URL de callback Google OAuth |
| `CORS_ORIGINS` | Origines frontend autorisées |
| `EMBEDDING_MODEL` | Nom du modèle d'embedding (défaut : `paraphrase-multilingual-MiniLM-L12-v2`) |
| `RERANK_MODEL` | Nom du modèle de rerank (défaut : `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`) |
| `UPLOAD_DIR` / `VECTOR_INDEX_DIR` | Chemins de stockage local |

## Structure du projet

```
javis-notebook/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Gestionnaires de routes (auth, notebooks, sources, chat, health, settings)
│   │   ├── core/           # Base de données, cache, sécurité, stockage, mots de passe
│   │   ├── models/         # Modèles SQLAlchemy
│   │   ├── repositories/   # Couche d'accès aux données
│   │   ├── schemas/        # Schémas Pydantic
│   │   └── services/       # Logique métier + RAG (embeddings, reranker, vector store)
│   ├── alembic/            # Migrations de base de données
│   ├── docker-compose.yml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # Client API + hooks React Query
│   │   ├── components/     # Composants UI réutilisables
│   │   ├── pages/          # Pages (Login, Notebooks, Chat, Settings, ...)
│   │   └── store/          # Stores Zustand
│   └── package.json
├── docs/i18n/              # README localisés
├── LICENSE                 # Licence MIT
└── CONTRIBUTING.md         # Guide de contribution
```

## Aperçu de l'API

Tous les endpoints sont préfixés par `/api/v1`.

| Groupe | Endpoints |
|---|---|
| Santé | `GET /health` |
| Auth | Connexion/callback Google OAuth, inscription, connexion, rafraîchissement |
| Carnets | CRUD `/notebooks` |
| Sources | Import, liste, suppression des sources d'un carnet |
| Chat | Envoyer un message, streamer les réponses avec citations |
| Paramètres | Lire/mettre à jour les paramètres utilisateur et LLM |

Référence API interactive : <http://localhost:8000/api/docs>

## Contribuer

Les contributions sont les bienvenues ! Consultez [CONTRIBUTING.md](../../CONTRIBUTING.md) pour le workflow, les conventions de code et la façon d'exécuter les vérifications avant d'ouvrir une pull request.

## Licence

Publié sous la [licence MIT](../../LICENSE). Gratuit pour un usage personnel et commercial.
