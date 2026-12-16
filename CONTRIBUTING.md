# Contributing to Javis Notebook

Thanks for your interest in contributing! This guide covers how to set up the project, the conventions we follow, and how to submit a great pull request.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Project Structure](#project-structure)
- [Development Workflow](#development-workflow)
- [Coding Conventions](#coding-conventions)
- [Commit Messages](#commit-messages)
- [Pull Request Process](#pull-request-process)
- [Reporting Bugs](#reporting-bugs)
- [Requesting Features](#requesting-features)

## Code of Conduct

Be respectful and constructive. Harassment, discriminatory language, or hostile behavior will not be tolerated. By participating, you agree to keep every discussion civil and focused on the project.

## Getting Started

1. **Fork** the repository and clone your fork:

   ```bash
   git clone git@github.com:<your-username>/javis-notebook.git
   cd javis-notebook
   ```

2. **Create a branch** for your change:

   ```bash
   git checkout -b feat/short-description
   ```

3. **Set up the backend** (see the [README](README.md#quick-start) for details):

   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate        # Windows: .\venv\Scripts\activate
   pip install -r requirements.txt
   docker compose up -d db redis
   alembic upgrade head
   python -m uvicorn app.main:app --reload
   ```

4. **Set up the frontend**:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

5. **Verify your change** before opening a pull request (see [Development Workflow](#development-workflow)).

## Project Structure

| Directory | Purpose |
|---|---|
| `backend/app/api/v1` | FastAPI route handlers |
| `backend/app/core` | Database, cache, security, storage helpers |
| `backend/app/models` | SQLAlchemy models |
| `backend/app/repositories` | Data-access layer |
| `backend/app/schemas` | Pydantic request/response schemas |
| `backend/app/services` | Business logic and RAG pipeline |
| `backend/alembic` | Database migrations |
| `frontend/src` | React + TypeScript single-page app |
| `docs/i18n` | Localized READMEs |

## Development Workflow

- Keep changes small and focused; one logical change per pull request.
- Run the linters and build before pushing.
- Add or update tests for new logic when applicable.
- Update documentation (including the README if behavior or setup changes).

### Checks

**Frontend**

```bash
cd frontend
npm run lint
npm run build
```

**Backend**

```bash
cd backend
python -m compileall app        # quick syntax check
# Run your test suite if you added tests
```

### Database migrations

If you change models, create a migration:

```bash
cd backend
alembic revision --autogenerate -m "describe your change"
alembic upgrade head
```

Never edit an already-applied migration; add a new one instead.

## Coding Conventions

### General

- Write clear, self-documenting code and keep functions small.
- Prefer descriptive names over comments; use comments only to explain *why*.
- Do not commit secrets, `.env` files, or generated artifacts (see `.gitignore`).

### Backend (Python)

- Follow PEP 8 and keep the existing layering (api → service → repository → model).
- Use Pydantic schemas for request/response validation.
- Keep route handlers thin; business logic belongs in `services/`.
- Use async endpoints where you perform I/O.

### Frontend (TypeScript / React)

- Use function components and hooks.
- Use TanStack Query for server state and Zustand for local client state.
- Keep API calls in `src/api/`.
- Follow the existing Tailwind CSS styling patterns.
- Ensure TypeScript passes (`npm run build`) with no errors.

## Commit Messages

Use [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <short summary>
```

Common types: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`.

Examples:

```
feat(chat): stream answers with source citations
fix(auth): handle expired Google OAuth tokens
docs(readme): add multi-language links
```

## Pull Request Process

1. Make sure your branch is up to date with `main`.
2. Verify `npm run lint`, `npm run build`, and backend checks pass.
3. Fill in the pull request template: what changed, why, and how it was tested.
4. Link related issues (e.g. `Closes #12`).
5. Be responsive to review feedback. Maintainers may request changes or ask questions.
6. A maintainer will merge once the PR is approved and CI is green.

## Reporting Bugs

Open an issue with:

- A clear, descriptive title
- Steps to reproduce
- Expected vs. actual behavior
- Environment (OS, browser, Python/Node versions)
- Logs, stack traces, or screenshots when possible

Please search existing issues first to avoid duplicates.

## Requesting Features

Open an issue describing:

- The problem you're trying to solve
- Your proposed solution
- Any alternatives you considered

For larger changes, discuss the approach in an issue before writing code so we can align early.

---

Thanks for helping make Javis Notebook better!
