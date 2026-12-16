# Javis Notebook

![Javis Notebook](../assets/social-preview.png)

[English](../../README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · 한국어 · [Français](README.fr.md) · [Português (BR)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Bahasa Indonesia](README.id.md) · [Español](README.es.md) · [Tiếng Việt](README.vi.md)

> 오픈소스 NotebookLM 대안 — 문서를 업로드하고 RAG 기반 어시스턴트와 대화하며, 출처가 인용된 신뢰할 수 있는 답변을 받으세요.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](../../LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-7-646cff.svg)](https://vite.dev/)

## 기능

- 🔐 **Google OAuth 2.0 + JWT** 인증
- 📚 **노트북 관리** — 소스를 노트북 단위로 정리
- 📄 **다양한 문서 형식 지원** — PDF, DOCX, PPTX, XLSX, TXT, Markdown, 코드 파일
- 🤖 **RAG 기반 채팅** — 소스에 근거한 인용 포함
- 🔍 **FAISS 벡터 검색** — 다국어 임베딩 및 리랭킹 단계
- 💬 **스트리밍 응답** — Copilot CLI 사용
- 💾 **PostgreSQL** 영속화 + **Redis** 캐싱
- 🐳 **Docker Compose** 로컬 및 프로덕션 배포

## 왜 Javis Notebook 인가요

| | Javis Notebook |
|---|---|
| 접근성 | 셀프 호스팅, 오픈소스(MIT) |
| 프라이버시 | 문서와 벡터가 내 장비에 저장됨 |
| RAG | FAISS + 다국어 임베딩 + 크로스 인코더 리랭킹 + 인용 |
| LLM | 자체 제공자 사용(Copilot CLI) |
| 비용 | 구독 없음 — 로컬 실행은 무료 |

## 기술 스택

| 계층 | 기술 |
|---|---|
| **백엔드** | FastAPI, SQLAlchemy, Alembic, LangChain, FAISS, HuggingFace embeddings, sentence-transformers |
| **데이터베이스** | PostgreSQL 15 |
| **캐시** | Redis 7 |
| **인증** | Google OAuth 2.0 + JWT |
| **문서 파싱** | PyMuPDF, pandas |
| **프론트엔드** | React 19, TypeScript, Vite 7, Tailwind CSS 4, TanStack Query, Zustand, react-router-dom |
| **배포** | Docker, Docker Compose, Nginx |

## 아키텍처

```mermaid
flowchart LR
    U[브라우저 · React SPA] -->|REST /api/v1| B[FastAPI 백엔드]
    B --> DB[(PostgreSQL)]
    B --> R[(Redis)]
    B --> V[(FAISS 벡터 인덱스)]
    B --> E[임베딩 및 리랭크 모델]
    B --> L[LLM 제공자]
    B --> S[(로컬 스토리지)]
```

## 빠른 시작

### 1. 저장소 클론

```bash
git clone git@github.com:taikt/javis-notebook.git
cd javis-notebook
```

### 2. Docker Compose로 실행 (권장)

```bash
cd backend
cp .env.example .env    # 값을 채우세요 (환경 변수 참고)
docker compose up -d --build
```

- 프론트엔드: <http://localhost:3000>
- 백엔드 API 문서: <http://localhost:8000/api/docs>

### 3. 또는 로컬 개발 실행

**백엔드**

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate
pip install -r requirements.txt

# 인프라 실행 (Postgres + Redis)
docker compose up -d db redis

# 테이블 생성 / 마이그레이션
alembic upgrade head

# API 서버 실행
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**프론트엔드**

```bash
cd frontend
npm install
npm run dev                     # => http://localhost:5173
```

## 환경 변수

백엔드는 `backend/.env`로 구성합니다 (전체 목록은 `backend/app/config.py` 참고).

| 변수 | 설명 |
|---|---|
| `DATABASE_URL` | PostgreSQL 연결 문자열 |
| `REDIS_URL` | Redis 연결 문자열 |
| `SECRET_KEY` | JWT 서명 비밀키 |
| `GOOGLE_CLIENT_ID` | Google OAuth 클라이언트 ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth 클라이언트 시크릿 |
| `GOOGLE_REDIRECT_URI` | Google OAuth 콜백 URL |
| `CORS_ORIGINS` | 허용할 프론트엔드 오리진 |
| `EMBEDDING_MODEL` | 임베딩 모델 이름 (기본값: `paraphrase-multilingual-MiniLM-L12-v2`) |
| `RERANK_MODEL` | 리랭크 모델 이름 (기본값: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`) |
| `UPLOAD_DIR` / `VECTOR_INDEX_DIR` | 로컬 저장 경로 |

## 프로젝트 구조

```
javis-notebook/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # 라우트 핸들러 (auth, notebooks, sources, chat, health, settings)
│   │   ├── core/           # DB, 캐시, 보안, 스토리지, 비밀번호 도우미
│   │   ├── models/         # SQLAlchemy 모델
│   │   ├── repositories/   # 데이터 접근 계층
│   │   ├── schemas/        # Pydantic 스키마
│   │   └── services/       # 비즈니스 로직 + RAG (embeddings, reranker, vector store)
│   ├── alembic/            # 데이터베이스 마이그레이션
│   ├── docker-compose.yml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # API 클라이언트 + React Query hooks
│   │   ├── components/     # 재사용 UI 컴포넌트
│   │   ├── pages/          # 페이지 (Login, Notebooks, Chat, Settings, ...)
│   │   └── store/          # Zustand 스토어
│   └── package.json
├── docs/i18n/              # 다국어 README
├── LICENSE                 # MIT 라이선스
└── CONTRIBUTING.md         # 기여 가이드
```

## API 개요

모든 엔드포인트는 `/api/v1` 접두사를 사용합니다.

| 그룹 | 엔드포인트 |
|---|---|
| 헬스 체크 | `GET /health` |
| 인증 | Google OAuth 로그인/콜백, 회원가입, 로그인, 리프레시 |
| 노트북 | `/notebooks` CRUD |
| 소스 | 노트북 내 소스 업로드, 목록, 삭제 |
| 채팅 | 메시지 전송, 인용 포함 답변 스트리밍 |
| 설정 | 사용자 및 LLM 설정 조회/수정 |

인터랙티브 API 문서: <http://localhost:8000/api/docs>

## 기여하기

기여를 환영합니다! 워크플로, 코딩 규칙, PR 전에 실행할 검사 방법은 [CONTRIBUTING.md](../../CONTRIBUTING.md)를 참고하세요.

## 라이선스

[MIT 라이선스](../../LICENSE)로 배포됩니다. 개인 및 상업적 사용 모두 무료입니다.
