# Javis Notebook

![Javis Notebook](../assets/social-preview.png)

[English](../../README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Português (BR)](README.pt-BR.md) · Türkçe · [Bahasa Indonesia](README.id.md) · [Español](README.es.md) · [Tiếng Việt](README.vi.md)

> Açık kaynaklı bir NotebookLM alternatifi — belgelerinizi yükleyin, RAG destekli bir asistanla sohbet edin ve kaynaklara dayalı, alıntılı yanıtlar alın.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](../../LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-7-646cff.svg)](https://vite.dev/)

## Özellikler

- 🔐 **Google OAuth 2.0 + JWT** kimlik doğrulama
- 📚 **Not defteri yönetimi** — kaynakları not defterlerine düzenleyin
- 📄 **Çoklu biçim desteği** — PDF, DOCX, PPTX, XLSX, TXT, Markdown ve kod dosyaları
- 🤖 **RAG destekli sohbet** — kaynaklara dayalı alıntılarla
- 🔍 **FAISS vektör araması** — çok dilli gömme ve yeniden sıralama aşaması
- 💬 **Akış (streaming) yanıtlar** — Copilot CLI ile
- 💾 **PostgreSQL** kalıcılığı + **Redis** önbelleği
- 🐳 **Docker Compose** ile yerel ve üretim dağıtımı

## Neden Javis Notebook

| | Javis Notebook |
|---|---|
| Erişim | Kendi sunucunuzda, açık kaynak (MIT) |
| Gizlilik | Belgeleriniz ve vektörleriniz kendi cihazınızda kalır |
| RAG | FAISS + çok dilli gömme + cross-encoder yeniden sıralama + alıntılar |
| LLM | Kendi sağlayıcınızı getirin (Copilot CLI) |
| Maliyet | Abonelik yok — yerelde ücretsiz çalıştırın |

## Teknoloji Yığını

| Katman | Yığın |
|---|---|
| **Backend** | FastAPI, SQLAlchemy, Alembic, LangChain, FAISS, HuggingFace embeddings, sentence-transformers |
| **Veritabanı** | PostgreSQL 15 |
| **Önbellek** | Redis 7 |
| **Kimlik doğrulama** | Google OAuth 2.0 + JWT |
| **Belge ayrıştırma** | PyMuPDF, pandas |
| **Frontend** | React 19, TypeScript, Vite 7, Tailwind CSS 4, TanStack Query, Zustand, react-router-dom |
| **Dağıtım** | Docker, Docker Compose, Nginx |

## Mimari

```mermaid
flowchart LR
    U[Tarayıcı · React SPA] -->|REST /api/v1| B[FastAPI Backend]
    B --> DB[(PostgreSQL)]
    B --> R[(Redis)]
    B --> V[(FAISS Vektör Dizini)]
    B --> E[Gömme ve yeniden sıralama modelleri]
    B --> L[LLM Sağlayıcı]
    B --> S[(Yerel Depolama)]
```

## Hızlı Başlangıç

### 1. Depoyu klonlayın

```bash
git clone git@github.com:taikt/javis-notebook.git
cd javis-notebook
```

### 2. Docker Compose ile çalıştırın (önerilir)

```bash
cd backend
cp .env.example .env    # değerleri doldurun (Ortam Değişkenleri'ne bakın)
docker compose up -d --build
```

- Frontend: <http://localhost:3000>
- Backend API belgeleri: <http://localhost:8000/api/docs>

### 3. Ya da yerel geliştirme için çalıştırın

**Backend**

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate
pip install -r requirements.txt

# Altyapıyı başlat (Postgres + Redis)
docker compose up -d db redis

# Tabloları oluştur / geçişleri uygula
alembic upgrade head

# API sunucusunu başlat
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend**

```bash
cd frontend
npm install
npm run dev                     # => http://localhost:5173
```

## Ortam Değişkenleri

Backend, `backend/.env` üzerinden yapılandırılır (tam liste için `backend/app/config.py`).

| Değişken | Açıklama |
|---|---|
| `DATABASE_URL` | PostgreSQL bağlantı dizesi |
| `REDIS_URL` | Redis bağlantı dizesi |
| `SECRET_KEY` | JWT imzalama anahtarı |
| `GOOGLE_CLIENT_ID` | Google OAuth istemci kimliği |
| `GOOGLE_CLIENT_SECRET` | Google OAuth istemci sırrı |
| `GOOGLE_REDIRECT_URI` | Google OAuth geri dönüş URL'si |
| `CORS_ORIGINS` | İzin verilen frontend kaynakları |
| `EMBEDDING_MODEL` | Gömme modeli adı (varsayılan: `paraphrase-multilingual-MiniLM-L12-v2`) |
| `RERANK_MODEL` | Yeniden sıralama modeli adı (varsayılan: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`) |
| `UPLOAD_DIR` / `VECTOR_INDEX_DIR` | Yerel depolama yolları |

## Proje Yapısı

```
javis-notebook/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Rota işleyicileri (auth, notebooks, sources, chat, health, settings)
│   │   ├── core/           # Veritabanı, önbellek, güvenlik, depolama, parola yardımcıları
│   │   ├── models/         # SQLAlchemy modelleri
│   │   ├── repositories/   # Veri erişim katmanı
│   │   ├── schemas/        # Pydantic şemaları
│   │   └── services/       # İş mantığı + RAG (embeddings, reranker, vector store)
│   ├── alembic/            # Veritabanı geçişleri
│   ├── docker-compose.yml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # API istemcisi + React Query hook'ları
│   │   ├── components/     # Yeniden kullanılabilir UI bileşenleri
│   │   ├── pages/          # Sayfalar (Login, Notebooks, Chat, Settings, ...)
│   │   └── store/          # Zustand store'ları
│   └── package.json
├── docs/i18n/              # Yerelleştirilmiş README'ler
├── LICENSE                 # MIT Lisansı
└── CONTRIBUTING.md         # Katkı rehberi
```

## API Genel Bakış

Tüm uç noktalar `/api/v1` ön ekiyle başlar.

| Grup | Uç noktalar |
|---|---|
| Sağlık | `GET /health` |
| Kimlik doğrulama | Google OAuth giriş/geri dönüş, kayıt, giriş, yenileme |
| Not defterleri | `/notebooks` CRUD |
| Kaynaklar | Not defteri içinde kaynak yükleme, listeleme, silme |
| Sohbet | Mesaj gönderme, alıntılı yanıtları akışla alma |
| Ayarlar | Kullanıcı ve LLM ayarlarını okuma/güncelleme |

Etkileşimli API belgeleri: <http://localhost:8000/api/docs>

## Katkıda Bulunma

Katkılarınızı bekliyoruz! İş akışı, kodlama kuralları ve PR açmadan önce çalıştırılacak kontroller için [CONTRIBUTING.md](../../CONTRIBUTING.md) dosyasını okuyun.

## Lisans

[MIT Lisansı](../../LICENSE) altında yayınlanmıştır. Kişisel ve ticari kullanım için ücretsizdir.
