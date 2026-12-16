## Check database
docker exec -it notebook_backend printenv DATABASE_URL
brew install graphviz pkg-config
pip install eralchemy2 graphviz
pip install pygraphviz
eralchemy2 -i "postgresql://notebook_user:notebook_pass@db:5432/notebooklm" -o erd.png
open erd.png
### Schema
``` ddl
-- users
CREATE TABLE users (
  id UUID PRIMARY KEY,
  email VARCHAR(255) UNIQUE NOT NULL,
  password_hash VARCHAR(255),
  google_id VARCHAR(255) UNIQUE,
  display_name VARCHAR(255),
  avatar_url TEXT,
  is_verified BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- notebooks
CREATE TABLE notebooks (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title VARCHAR(512) NOT NULL,
  description TEXT,
  emoji VARCHAR(8),
  is_featured BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- sources (file uploads / vector index meta)
CREATE TABLE sources (
  id UUID PRIMARY KEY,
  notebook_id UUID NOT NULL REFERENCES notebooks(id) ON DELETE CASCADE,
  file_name TEXT NOT NULL,
  file_type VARCHAR(50),
  file_size BIGINT,
  file_url TEXT,
  status VARCHAR(32) DEFAULT 'processing',
  index_name VARCHAR(255),
  chunk_count INTEGER DEFAULT 0,
  error_message TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- conversations
CREATE TABLE conversations (
  id UUID PRIMARY KEY,
  notebook_id UUID NOT NULL REFERENCES notebooks(id) ON DELETE CASCADE,
  title VARCHAR(512),
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- messages
CREATE TABLE messages (
  id UUID PRIMARY KEY,
  conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  role VARCHAR(16) NOT NULL,
  content TEXT,
  status VARCHAR(32) DEFAULT 'completed',
  error TEXT,
  metadata JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- tokens
CREATE TABLE tokens (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token VARCHAR(128) UNIQUE NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
  expires_at TIMESTAMP WITH TIME ZONE
);

```


## How to design a new schema (e.g. a chat system)

1) Step-by-step thinking
- Start from use cases: the behaviors users need (send messages, edit/delete, conversation flow, search history, realtime, security, retention).
- Derive the core entities from use cases (User, Conversation/Thread, Message, Attachment, Session/Token, Metadata/Citation).
- For each entity define: required/optional, data type, constraints (FK), relationships (1‑n, n‑m).
- Think in terms of real queries: index the fields you query or filter by (user_id, conversation_id, created_at, status).
- Decide trade-offs: normalization vs denormalization for read performance; JSONB for flexible metadata.
- Add non‑functional requirements: audit, retention, soft delete, partition/archiving, separate storage for blobs/vector index.

2) Basic tables for chat (minimal structure)
- users: user info (id, email, name, avatar, created_at)
- sessions/tokens: persistent token or session (token, user_id, expires_at)
- conversations: a thread (id, title, notebook_id?, created_at, updated_at)
- messages: content (id, conversation_id, sender_id, role, content, status, metadata JSONB, created_at, updated_at)
- attachments: if storing files (id, message_id, file_name, file_url, file_size, mime)
- indexes/vector_meta: if using retrieval, store index_name/path and chunk_count per source
- sources (optional): file uploads linked to a notebook (id, notebook_id, file_url, status, index_name)

3) Important technical decisions
- PK: UUID (easy to merge/distribute) or serial depending on scale.
- Timestamps: created_at, updated_at; updated_at via the app or a DB trigger.
- Metadata: JSONB for provenance/citations/LLM info.
- Status/role: DB-level ENUM or VARCHAR + application-level validation.
- FK ON DELETE CASCADE for dependent relationships (delete conversation -> delete messages).
- Indexes: (conversation_id, created_at), (user_id, updated_at), full‑text/GIN if searching content.
- Soft delete vs hard delete: keep audit/history or delete permanently.
- Sharding/partitioning: messages can be partitioned by time if there are very many.

4) Sample DDL (short)
```sql
CREATE TABLE users (
  id UUID PRIMARY KEY,
  email VARCHAR(255) UNIQUE,
  display_name VARCHAR(255),
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE conversations (
  id UUID PRIMARY KEY,
  title VARCHAR(512),
  created_at TIMESTAMPTZ DEFAULT now(),
  updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE messages (
  id UUID PRIMARY KEY,
  conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
  sender_id UUID REFERENCES users(id),
  role VARCHAR(32) NOT NULL, -- 'user'|'assistant'|'system'
  content TEXT,
  status VARCHAR(32) DEFAULT 'completed',
  metadata JSONB, -- citations, sources, LLM tokens, etc.
  created_at TIMESTAMPTZ DEFAULT now(),
  updated_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX idx_messages_conversation_created ON messages(conversation_id, created_at);
```

5) Verify before implementing
- Write a few real queries (list messages of a conversation, keyword search, delete user) and make sure the schema is fast for those queries.
- Create the migration (Alembic) from the final schema.
- Add non‑functional scenarios (backup, retention, restore, GDPR).


# Database — Overview for BA

## 1. Purpose
Schema overview for BAs: entities, relationships, business rules, and a few sample queries.

## 2. ERD
- File: docs/erd.png (or the `erd.png` attached in this folder)
![ERD](./erd.png)

## 3. Entities (Data dictionary)
### users
- id (UUID) — PK, NOT NULL  
- email (VARCHAR(255)) — UNIQUE, NOT NULL — used for login  
- display_name (VARCHAR(255)) — shown in the UI  
- is_verified (BOOLEAN) — email verified  
- created_at (TIMESTAMPTZ) — e.g. 2025-01-01T12:00:00Z

### notebooks
- id (UUID) — PK  
- user_id (UUID) — FK -> users.id, NOT NULL (owner)  
- title (VARCHAR(512)) — NOT NULL  
- description (TEXT)  
- created_at (TIMESTAMPTZ)

### conversations
- id (UUID) — PK  
- notebook_id (UUID) — FK -> notebooks.id, NOT NULL  
- title (VARCHAR(512))

### messages
- id (UUID) — PK  
- conversation_id (UUID) — FK -> conversations.id, NOT NULL  
- role (VARCHAR) — 'user'|'assistant'|'system'  
- content (TEXT)  
- metadata (JSONB) — provenance, citations

(Add other entities similarly)

## 4. Business rules (summary)
- Deleting a notebook => cascade deletes conversations and messages.  
- Email must be unique; must not be null.  
- Messages ordered by created_at; index on (conversation_id, created_at).

## 5. Sample queries (for BA testing)
- Fetch a conversation and its 50 most recent messages:
  SELECT * FROM conversations WHERE id = :id;
  SELECT * FROM messages WHERE conversation_id = :id ORDER BY created_at DESC LIMIT 50;

## 6. Where to find DDL / migrations
- Migrations: backend/migrations/ (Alembic)  
- Snapshot schema: backend/schema.sql

## 7. Acceptance criteria / Test data
- Create user A, create a notebook, create a conversation + 10 messages — the UI shows them in the right order, deleting the notebook deletes all children.


# 1-n vs 0-n
## 1‑n (one‑to‑many)
- A parent has ≥ 1 child.  
- In the DB: the FK is on the child side.
  - If child.column IS NOT NULL (FK NOT NULL) then every child MUST reference a parent (a child is required to have a parent).  
  - But FK NOT NULL does NOT force a parent to have a child — a parent can still have 0 children unless you add an extra rule.
- To truly guarantee "a parent must have ≥1 child" you need another mechanism (application logic when creating a parent, complex trigger/constraint, or a batch check).

## 0‑n (zero‑to‑many)
- A parent can have 0 or many children.  
- In the DB:
  - If child.column IS NULLABLE (FK nullable) then a child may not reference a parent → representing 0..* from the parent.  
  - If child.column NOT NULL then every child must still have a parent, but the parent can still have 0..* children.
- Conclusion: the main difference in the DB is the nullability of the FK (whether a child can have no parent). The requirement "a parent has ≥0 children" is always semantically true and usually needs no special constraint.
- 1 child is always <= 1 parent in both 1-n and 0-n