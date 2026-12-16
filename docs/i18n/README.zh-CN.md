# Javis Notebook

![Javis Notebook](../assets/social-preview.png)

[English](../../README.md) · 简体中文 · [日本語](README.ja.md) · [한국어](README.ko.md) · [Français](README.fr.md) · [Português (BR)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Bahasa Indonesia](README.id.md) · [Español](README.es.md) · [Tiếng Việt](README.vi.md)

> 开源的 NotebookLM 替代方案 —— 上传你的文档，通过 RAG 驱动的助手与文档对话，并获得带引用的可靠回答。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](../../LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-7-646cff.svg)](https://vite.dev/)

## 功能特性

- 🔐 **Google OAuth 2.0 + JWT** 身份认证
- 📚 **笔记本管理** —— 将资料整理到笔记本中
- 📄 **多格式文档支持** —— PDF、DOCX、PPTX、XLSX、TXT、Markdown 及代码文件
- 🤖 **RAG 驱动的对话**，回答附带来源引用
- 🔍 **FAISS 向量检索**，支持多语言嵌入与重排序阶段
- 💬 **流式响应**，使用 Copilot CLI
- 💾 **PostgreSQL** 持久化 + **Redis** 缓存
- 🐳 **Docker Compose** 本地与生产部署

## 为什么选择 Javis Notebook

| | Javis Notebook |
|---|---|
| 获取方式 | 自托管、开源（MIT） |
| 隐私 | 文档与向量保存在你自己的机器上 |
| RAG | FAISS + 多语言嵌入 + 交叉编码器重排序 + 引用 |
| LLM | 自带提供商（Copilot CLI） |
| 成本 | 无订阅 —— 本地运行即可免费使用 |

## 技术栈

| 层 | 技术 |
|---|---|
| **后端** | FastAPI、SQLAlchemy、Alembic、LangChain、FAISS、HuggingFace embeddings、sentence-transformers |
| **数据库** | PostgreSQL 15 |
| **缓存** | Redis 7 |
| **认证** | Google OAuth 2.0 + JWT |
| **文档解析** | PyMuPDF、pandas |
| **前端** | React 19、TypeScript、Vite 7、Tailwind CSS 4、TanStack Query、Zustand、react-router-dom |
| **部署** | Docker、Docker Compose、Nginx |

## 架构

```mermaid
flowchart LR
    U[浏览器 · React SPA] -->|REST /api/v1| B[FastAPI 后端]
    B --> DB[(PostgreSQL)]
    B --> R[(Redis)]
    B --> V[(FAISS 向量索引)]
    B --> E[嵌入与重排序模型]
    B --> L[LLM 提供商]
    B --> S[(本地存储)]
```

## 快速开始

### 1. 克隆仓库

```bash
git clone git@github.com:taikt/javis-notebook.git
cd javis-notebook
```

### 2. 使用 Docker Compose 运行（推荐）

```bash
cd backend
cp .env.example .env    # 然后填写配置（见“环境变量”）
docker compose up -d --build
```

- 前端：<http://localhost:3000>
- 后端 API 文档：<http://localhost:8000/api/docs>

### 3. 或本地开发运行

**后端**

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate
pip install -r requirements.txt

# 启动基础设施（Postgres + Redis）
docker compose up -d db redis

# 创建数据库表 / 执行迁移
alembic upgrade head

# 启动 API 服务
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**前端**

```bash
cd frontend
npm install
npm run dev                     # => http://localhost:5173
```

## 环境变量

后端通过 `backend/.env` 进行配置（完整列表见 `backend/app/config.py`）。

| 变量 | 说明 |
|---|---|
| `DATABASE_URL` | PostgreSQL 连接字符串 |
| `REDIS_URL` | Redis 连接字符串 |
| `SECRET_KEY` | JWT 签名密钥 |
| `GOOGLE_CLIENT_ID` | Google OAuth 客户端 ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth 客户端密钥 |
| `GOOGLE_REDIRECT_URI` | Google OAuth 回调地址 |
| `CORS_ORIGINS` | 允许的前端来源 |
| `EMBEDDING_MODEL` | 嵌入模型名称（默认：`paraphrase-multilingual-MiniLM-L12-v2`） |
| `RERANK_MODEL` | 重排序模型名称（默认：`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`） |
| `UPLOAD_DIR` / `VECTOR_INDEX_DIR` | 本地存储路径 |

## 项目结构

```
javis-notebook/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # 路由处理器（auth, notebooks, sources, chat, health, settings）
│   │   ├── core/           # 数据库、缓存、安全、存储、密码工具
│   │   ├── models/         # SQLAlchemy 模型
│   │   ├── repositories/   # 数据访问层
│   │   ├── schemas/        # Pydantic 模型
│   │   └── services/       # 业务逻辑 + RAG（embeddings、reranker、vector store）
│   ├── alembic/            # 数据库迁移
│   ├── docker-compose.yml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # API 客户端 + React Query hooks
│   │   ├── components/     # 可复用 UI 组件
│   │   ├── pages/          # 路由页面（Login, Notebooks, Chat, Settings, ...）
│   │   └── store/          # Zustand 状态
│   └── package.json
├── docs/i18n/              # 多语言 README
├── LICENSE                 # MIT 许可证
└── CONTRIBUTING.md         # 贡献指南
```

## API 概览

所有端点均以 `/api/v1` 为前缀。

| 分组 | 端点 |
|---|---|
| 健康检查 | `GET /health` |
| 认证 | Google OAuth 登录/回调、注册、登录、刷新 |
| 笔记本 | `/notebooks` 的增删改查 |
| 资料 | 在笔记本内上传、列出、删除资料 |
| 对话 | 发送消息，流式返回带引用的回答 |
| 设置 | 读取/更新用户与 LLM 设置 |

交互式 API 文档：<http://localhost:8000/api/docs>

## 参与贡献

欢迎贡献！请阅读 [CONTRIBUTING.md](../../CONTRIBUTING.md) 了解工作流程、编码规范，以及提交 PR 之前如何运行检查。

## 许可证

基于 [MIT 许可证](../../LICENSE) 发布。可免费用于个人与商业用途。
