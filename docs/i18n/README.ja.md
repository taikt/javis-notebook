# Javis Notebook

![Javis Notebook](../assets/social-preview.png)

[English](../../README.md) · [简体中文](README.zh-CN.md) · 日本語 · [한국어](README.ko.md) · [Français](README.fr.md) · [Português (BR)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Bahasa Indonesia](README.id.md) · [Español](README.es.md) · [Tiếng Việt](README.vi.md)

> オープンソースの NotebookLM 代替ツール — ドキュメントをアップロードし、RAG ベースのアシスタントと対話して、引用付きの確かな回答を得られます。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](../../LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-7-646cff.svg)](https://vite.dev/)

## 機能

- 🔐 **Google OAuth 2.0 + JWT** 認証
- 📚 **ノートブック管理** — ソースをノートブックに整理
- 📄 **多形式ドキュメント対応** — PDF、DOCX、PPTX、XLSX、TXT、Markdown、コードファイル
- 🤖 **RAG ベースのチャット**（ソースに基づく引用付き）
- 🔍 **FAISS ベクトル検索**、多言語埋め込みとリランキング
- 💬 **ストリーミング応答**（Copilot CLI 使用）
- 💾 **PostgreSQL** 永続化 + **Redis** キャッシュ
- 🐳 **Docker Compose** によるローカル / 本番デプロイ

## なぜ Javis Notebook なのか

| | Javis Notebook |
|---|---|
| 入手方法 | セルフホスト・オープンソース（MIT） |
| プライバシー | ドキュメントとベクトルは自分のマシンに保存 |
| RAG | FAISS + 多言語埋め込み + クロスエンコーダー・リランキング + 引用 |
| LLM | プロバイダー持ち込み（Copilot CLI） |
| コスト | サブスクなし — ローカルなら無料 |

## 技術スタック

| レイヤー | 技術 |
|---|---|
| **バックエンド** | FastAPI、SQLAlchemy、Alembic、LangChain、FAISS、HuggingFace embeddings、sentence-transformers |
| **データベース** | PostgreSQL 15 |
| **キャッシュ** | Redis 7 |
| **認証** | Google OAuth 2.0 + JWT |
| **ドキュメント解析** | PyMuPDF、pandas |
| **フロントエンド** | React 19、TypeScript、Vite 7、Tailwind CSS 4、TanStack Query、Zustand、react-router-dom |
| **デプロイ** | Docker、Docker Compose、Nginx |

## アーキテクチャ

```mermaid
flowchart LR
    U[ブラウザ · React SPA] -->|REST /api/v1| B[FastAPI バックエンド]
    B --> DB[(PostgreSQL)]
    B --> R[(Redis)]
    B --> V[(FAISS ベクトル索引)]
    B --> E[埋め込み・リランクモデル]
    B --> L[LLM プロバイダー]
    B --> S[(ローカルストレージ)]
```

## クイックスタート

### 1. リポジトリをクローン

```bash
git clone git@github.com:taikt/javis-notebook.git
cd javis-notebook
```

### 2. Docker Compose で実行（推奨）

```bash
cd backend
cp .env.example .env    # 値を入力（「環境変数」を参照）
docker compose up -d --build
```

- フロントエンド: <http://localhost:3000>
- バックエンド API ドキュメント: <http://localhost:8000/api/docs>

### 3. またはローカル開発で実行

**バックエンド**

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate
pip install -r requirements.txt

# インフラ起動（Postgres + Redis）
docker compose up -d db redis

# テーブル作成 / マイグレーション
alembic upgrade head

# API サーバー起動
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**フロントエンド**

```bash
cd frontend
npm install
npm run dev                     # => http://localhost:5173
```

## 環境変数

バックエンドは `backend/.env` で設定します（全項目は `backend/app/config.py` を参照）。

| 変数 | 説明 |
|---|---|
| `DATABASE_URL` | PostgreSQL 接続文字列 |
| `REDIS_URL` | Redis 接続文字列 |
| `SECRET_KEY` | JWT 署名シークレット |
| `GOOGLE_CLIENT_ID` | Google OAuth クライアント ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth クライアントシークレット |
| `GOOGLE_REDIRECT_URI` | Google OAuth コールバック URL |
| `CORS_ORIGINS` | 許可するフロントエンドのオリジン |
| `EMBEDDING_MODEL` | 埋め込みモデル名（既定: `paraphrase-multilingual-MiniLM-L12-v2`） |
| `RERANK_MODEL` | リランクモデル名（既定: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`） |
| `UPLOAD_DIR` / `VECTOR_INDEX_DIR` | ローカルストレージのパス |

## プロジェクト構成

```
javis-notebook/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # ルートハンドラ（auth, notebooks, sources, chat, health, settings）
│   │   ├── core/           # DB、キャッシュ、セキュリティ、ストレージ、パスワード
│   │   ├── models/         # SQLAlchemy モデル
│   │   ├── repositories/   # データアクセス層
│   │   ├── schemas/        # Pydantic スキーマ
│   │   └── services/       # ビジネスロジック + RAG（embeddings、reranker、vector store）
│   ├── alembic/            # データベースマイグレーション
│   ├── docker-compose.yml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # API クライアント + React Query hooks
│   │   ├── components/     # 再利用可能な UI コンポーネント
│   │   ├── pages/          # ページ（Login, Notebooks, Chat, Settings, ...）
│   │   └── store/          # Zustand ストア
│   └── package.json
├── docs/i18n/              # 多言語 README
├── LICENSE                 # MIT ライセンス
└── CONTRIBUTING.md         # コントリビューションガイド
```

## API 概要

すべてのエンドポイントは `/api/v1` をプレフィックスとします。

| グループ | エンドポイント |
|---|---|
| ヘルスチェック | `GET /health` |
| 認証 | Google OAuth ログイン/コールバック、登録、ログイン、リフレッシュ |
| ノートブック | `/notebooks` の CRUD |
| ソース | ノートブック内でソースのアップロード・一覧・削除 |
| チャット | メッセージ送信、引用付き回答をストリーミング |
| 設定 | ユーザー / LLM 設定の取得・更新 |

インタラクティブ API リファレンス: <http://localhost:8000/api/docs>

## コントリビューション

コントリビューションを歓迎します！ワークフロー、コーディング規約、PR 前のチェック方法については [CONTRIBUTING.md](../../CONTRIBUTING.md) をご覧ください。

## ライセンス

[MIT ライセンス](../../LICENSE) の下で公開されています。個人利用・商用利用ともに無料です。
