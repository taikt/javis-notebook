# Javis Notebook

![Javis Notebook](../assets/social-preview.png)

[English](../../README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Português (BR)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Bahasa Indonesia](README.id.md) · [Español](README.es.md) · Tiếng Việt

> Một giải pháp thay thế NotebookLM mã nguồn mở — tải lên tài liệu của bạn, trò chuyện với chúng qua trợ lý RAG và nhận câu trả lời có căn cứ kèm trích dẫn.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](../../LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-7-646cff.svg)](https://vite.dev/)

## Tính năng

- 🔐 **Xác thực Google OAuth 2.0 + JWT**
- 📚 **Quản lý notebook** — sắp xếp các nguồn vào notebook
- 📄 **Hỗ trợ nhiều định dạng tài liệu** — PDF, DOCX, PPTX, XLSX, TXT, Markdown và các tệp mã nguồn
- 🤖 **Trò chuyện dựa trên RAG** với trích dẫn bám sát nguồn của bạn
- 🔍 **Tìm kiếm vector FAISS** với embedding đa ngôn ngữ và bước reranking
- 💬 **Phản hồi dạng streaming** từ Copilot CLI
- 💾 **Lưu trữ PostgreSQL** + **cache Redis**
- 🐳 **Triển khai Docker Compose** cho môi trường local và production

## Vì sao chọn Javis Notebook

| | Javis Notebook |
|---|---|
| Truy cập | Tự lưu trữ, mã nguồn mở (MIT) |
| Quyền riêng tư | Tài liệu và vector được lưu ngay trên máy của bạn |
| RAG | FAISS + embedding đa ngôn ngữ + reranking cross-encoder + trích dẫn |
| LLM | Tự mang nhà cung cấp (Copilot CLI) |
| Chi phí | Không subscription — chạy local miễn phí |

## Công nghệ

| Tầng | Công nghệ |
|---|---|
| **Backend** | FastAPI, SQLAlchemy, Alembic, LangChain, FAISS, HuggingFace embeddings, sentence-transformers |
| **Cơ sở dữ liệu** | PostgreSQL 15 |
| **Cache** | Redis 7 |
| **Auth** | Google OAuth 2.0 + JWT |
| **Xử lý tài liệu** | PyMuPDF, pandas |
| **Frontend** | React 19, TypeScript, Vite 7, Tailwind CSS 4, TanStack Query, Zustand, react-router-dom |
| **Triển khai** | Docker, Docker Compose, Nginx |

## Kiến trúc

```mermaid
flowchart LR
    U[Trình duyệt · React SPA] -->|REST /api/v1| B[Backend FastAPI]
    B --> DB[(PostgreSQL)]
    B --> R[(Redis)]
    B --> V[(Chỉ mục vector FAISS)]
    B --> E[Mô hình embedding & rerank]
    B --> L[Nhà cung cấp LLM]
    B --> S[(Lưu trữ local)]
```

## Bắt đầu nhanh

### 1. Clone repository

```bash
git clone git@github.com:taikt/javis-notebook.git
cd javis-notebook
```

### 2. Chạy bằng Docker Compose (khuyến nghị)

```bash
cd backend
cp .env.example .env    # sau đó điền các giá trị (xem phần Biến môi trường)
docker compose up -d --build
```

- Frontend: <http://localhost:3000>
- Tài liệu API backend: <http://localhost:8000/api/docs>

### 3. Hoặc chạy local để phát triển

**Backend**

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate
pip install -r requirements.txt

# Khởi động hạ tầng (Postgres + Redis)
docker compose up -d db redis

# Tạo bảng / chạy migration
alembic upgrade head

# Khởi động API server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend**

```bash
cd frontend
npm install
npm run dev                     # => http://localhost:5173
```

## Biến môi trường

Backend được cấu hình qua `backend/.env` (danh sách đầy đủ trong `backend/app/config.py`).

| Biến | Mô tả |
|---|---|
| `DATABASE_URL` | Chuỗi kết nối PostgreSQL |
| `REDIS_URL` | Chuỗi kết nối Redis |
| `SECRET_KEY` | Khóa ký JWT |
| `GOOGLE_CLIENT_ID` | Client ID của Google OAuth |
| `GOOGLE_CLIENT_SECRET` | Client secret của Google OAuth |
| `GOOGLE_REDIRECT_URI` | URL callback của Google OAuth |
| `CORS_ORIGINS` | Các origin frontend được phép |
| `EMBEDDING_MODEL` | Tên mô hình embedding (mặc định: `paraphrase-multilingual-MiniLM-L12-v2`) |
| `RERANK_MODEL` | Tên mô hình rerank (mặc định: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`) |
| `UPLOAD_DIR` / `VECTOR_INDEX_DIR` | Đường dẫn lưu trữ local |

## Cấu trúc dự án

```
javis-notebook/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Route handlers (auth, notebooks, sources, chat, health, settings)
│   │   ├── core/           # Database, cache, bảo mật, lưu trữ, mật khẩu
│   │   ├── models/         # SQLAlchemy models
│   │   ├── repositories/   # Tầng truy cập dữ liệu
│   │   ├── schemas/        # Pydantic schemas
│   │   └── services/       # Logic nghiệp vụ + RAG (embeddings, reranker, vector store)
│   ├── alembic/            # Migration cơ sở dữ liệu
│   ├── docker-compose.yml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # API client + React Query hooks
│   │   ├── components/     # Component UI tái sử dụng
│   │   ├── pages/          # Trang (Login, Notebooks, Chat, Settings, ...)
│   │   └── store/          # Zustand stores
│   └── package.json
├── docs/i18n/              # README đa ngôn ngữ
├── LICENSE                 # Giấy phép MIT
└── CONTRIBUTING.md         # Hướng dẫn đóng góp
```

## Tổng quan API

Mọi endpoint đều có tiền tố `/api/v1`.

| Nhóm | Endpoint |
|---|---|
| Health | `GET /health` |
| Auth | Đăng nhập/callback Google OAuth, đăng ký, đăng nhập, refresh |
| Notebook | CRUD `/notebooks` |
| Nguồn | Tải lên, liệt kê, xóa nguồn trong notebook |
| Chat | Gửi tin nhắn, stream câu trả lời kèm trích dẫn |
| Cài đặt | Đọc/cập nhật cài đặt người dùng và LLM |

Tham chiếu API tương tác: <http://localhost:8000/api/docs>

## Đóng góp

Rất hoan nghênh đóng góp! Vui lòng đọc [CONTRIBUTING.md](../../CONTRIBUTING.md) để biết quy trình làm việc, quy ước code và cách chạy kiểm tra trước khi mở pull request.

## Giấy phép

Phát hành theo [Giấy phép MIT](../../LICENSE). Miễn phí cho cả mục đích cá nhân và thương mại.
