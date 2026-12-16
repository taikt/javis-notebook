# Javis Notebook

![Javis Notebook](../assets/social-preview.png)

[English](../../README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Português (BR)](README.pt-BR.md) · [Türkçe](README.tr.md) · Bahasa Indonesia · [Español](README.es.md) · [Tiếng Việt](README.vi.md)

> Alternatif open source untuk NotebookLM — unggah dokumen Anda, ajak bicara lewat asisten berbasis RAG, dan dapatkan jawaban yang bersumber dengan sitasi.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](../../LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-7-646cff.svg)](https://vite.dev/)

## Fitur

- 🔐 **Autentikasi Google OAuth 2.0 + JWT**
- 📚 **Manajemen notebook** — atur sumber ke dalam notebook
- 📄 **Dukungan berbagai format dokumen** — PDF, DOCX, PPTX, XLSX, TXT, Markdown, dan file kode
- 🤖 **Chat berbasis RAG** dengan sitasi yang berdasarkan sumber Anda
- 🔍 **Pencarian vektor FAISS** dengan embedding multibahasa dan tahap reranking
- 💬 **Respons streaming** dari Copilot CLI
- 💾 **Persistensi PostgreSQL** + **cache Redis**
- 🐳 **Deployment Docker Compose** untuk lokal dan produksi

## Mengapa Javis Notebook

| | Javis Notebook |
|---|---|
| Akses | Self-hosted, open source (MIT) |
| Privasi | Dokumen dan vektor Anda tersimpan di mesin Anda sendiri |
| RAG | FAISS + embedding multibahasa + reranking cross-encoder + sitasi |
| LLM | Bawa penyedia sendiri (Copilot CLI) |
| Biaya | Tanpa langganan — gratis dijalankan secara lokal |

## Stack Teknologi

| Lapisan | Stack |
|---|---|
| **Backend** | FastAPI, SQLAlchemy, Alembic, LangChain, FAISS, HuggingFace embeddings, sentence-transformers |
| **Basis data** | PostgreSQL 15 |
| **Cache** | Redis 7 |
| **Auth** | Google OAuth 2.0 + JWT |
| **Parsing dokumen** | PyMuPDF, pandas |
| **Frontend** | React 19, TypeScript, Vite 7, Tailwind CSS 4, TanStack Query, Zustand, react-router-dom |
| **Deployment** | Docker, Docker Compose, Nginx |

## Arsitektur

```mermaid
flowchart LR
    U[Peramban · React SPA] -->|REST /api/v1| B[Backend FastAPI]
    B --> DB[(PostgreSQL)]
    B --> R[(Redis)]
    B --> V[(Indeks Vektor FAISS)]
    B --> E[Model embedding & rerank]
    B --> L[Penyedia LLM]
    B --> S[(Penyimpanan lokal)]
```

## Mulai Cepat

### 1. Kloning repositori

```bash
git clone git@github.com:taikt/javis-notebook.git
cd javis-notebook
```

### 2. Jalankan dengan Docker Compose (disarankan)

```bash
cd backend
cp .env.example .env    # lalu isi nilainya (lihat Variabel Lingkungan)
docker compose up -d --build
```

- Frontend: <http://localhost:3000>
- Dokumentasi API backend: <http://localhost:8000/api/docs>

### 3. Atau jalankan secara lokal untuk pengembangan

**Backend**

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate
pip install -r requirements.txt

# Jalankan infrastruktur (Postgres + Redis)
docker compose up -d db redis

# Buat tabel / jalankan migrasi
alembic upgrade head

# Jalankan server API
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend**

```bash
cd frontend
npm install
npm run dev                     # => http://localhost:5173
```

## Variabel Lingkungan

Backend dikonfigurasi melalui `backend/.env` (daftar lengkap ada di `backend/app/config.py`).

| Variabel | Deskripsi |
|---|---|
| `DATABASE_URL` | String koneksi PostgreSQL |
| `REDIS_URL` | String koneksi Redis |
| `SECRET_KEY` | Rahasia penandatanganan JWT |
| `GOOGLE_CLIENT_ID` | Client ID Google OAuth |
| `GOOGLE_CLIENT_SECRET` | Client secret Google OAuth |
| `GOOGLE_REDIRECT_URI` | URL callback Google OAuth |
| `CORS_ORIGINS` | Origin frontend yang diizinkan |
| `EMBEDDING_MODEL` | Nama model embedding (default: `paraphrase-multilingual-MiniLM-L12-v2`) |
| `RERANK_MODEL` | Nama model rerank (default: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`) |
| `UPLOAD_DIR` / `VECTOR_INDEX_DIR` | Jalur penyimpanan lokal |

## Struktur Proyek

```
javis-notebook/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Handler rute (auth, notebooks, sources, chat, health, settings)
│   │   ├── core/           # Basis data, cache, keamanan, penyimpanan, kata sandi
│   │   ├── models/         # Model SQLAlchemy
│   │   ├── repositories/   # Lapisan akses data
│   │   ├── schemas/        # Skema Pydantic
│   │   └── services/       # Logika bisnis + RAG (embeddings, reranker, vector store)
│   ├── alembic/            # Migrasi basis data
│   ├── docker-compose.yml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # Klien API + hook React Query
│   │   ├── components/     # Komponen UI yang dapat digunakan ulang
│   │   ├── pages/          # Halaman (Login, Notebooks, Chat, Settings, ...)
│   │   └── store/          # Store Zustand
│   └── package.json
├── docs/i18n/              # README terlokalisasi
├── LICENSE                 # Lisensi MIT
└── CONTRIBUTING.md         # Panduan kontribusi
```

## Ikhtisar API

Semua endpoint diawali dengan `/api/v1`.

| Grup | Endpoint |
|---|---|
| Health | `GET /health` |
| Auth | Login/callback Google OAuth, register, login, refresh |
| Notebook | CRUD `/notebooks` |
| Sumber | Unggah, daftar, hapus sumber dalam notebook |
| Chat | Kirim pesan, streaming jawaban dengan sitasi |
| Pengaturan | Baca/ubah pengaturan pengguna dan LLM |

Referensi API interaktif: <http://localhost:8000/api/docs>

## Berkontribusi

Kontribusi sangat diterima! Baca [CONTRIBUTING.md](../../CONTRIBUTING.md) untuk alur kerja, konvensi coding, dan cara menjalankan pemeriksaan sebelum membuka pull request.

## Lisensi

Dirilis di bawah [Lisensi MIT](../../LICENSE). Gratis untuk penggunaan pribadi maupun komersial.
