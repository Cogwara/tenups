# TENUPS — Installation & Local Development Guide

## Prerequisites

- **Python** 3.12+
- **Node.js** 20+ & **npm** 10+
- **PostgreSQL** 16+ (or **Docker** + **Docker Compose**)

---

## Option A: Quick Start with Docker Compose (Recommended)

1. Copy the environment template:
   ```bash
   cp .env.example .env
   ```
   *(Optional: add your free-tier `GEMINI_API_KEY` or `GROQ_API_KEY` in `.env`.)*

2. Launch PostgreSQL, Django API, and Next.js Web App:
   ```bash
   docker compose up --build
   ```
   If ports `5432`, `8000`, or `3000` are already used on your machine, override them:
   ```bash
   POSTGRES_HOST_PORT=5442 BACKEND_HOST_PORT=8010 FRONTEND_HOST_PORT=3010 docker compose up --build
   ```

3. Open in your browser:
   - **Public Website**: `http://localhost:3000`
   - **SaaS Admin Dashboard**: `http://localhost:3000/admin`
   - **Swagger OpenAPI Docs**: `http://localhost:8000/api/docs/`
   - **ReDoc API Docs**: `http://localhost:8000/api/redoc/`
   - **Health Check**: `http://localhost:8000/api/v1/health/`

---

## Option B: Manual Local Setup

### 1. Start PostgreSQL

```bash
POSTGRES_HOST_PORT=5442 docker compose up -d db
```
Or point `POSTGRES_*` / `DATABASE_URL` in `.env` to your local PostgreSQL or Supabase instance.

### 2. Backend Setup (Django + DRF)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Apply migrations & seed demonstration data
python manage.py migrate
python manage.py seed_tenups

# Run API server
python manage.py runserver 0.0.0.0:8010
```

### 3. Frontend Setup (Next.js + TypeScript)

```bash
cd frontend
npm install

# Configure API URL in frontend/.env.local
# NEXT_PUBLIC_API_BASE_URL=http://localhost:8010/api/v1
# INTERNAL_API_BASE_URL=http://127.0.0.1:8010/api/v1

npm run dev
```

---

## Running Automated Tests

### Backend (Pytest + Django + PostgreSQL)
```bash
cd backend
.venv/bin/pytest
```

### Frontend (TypeScript + Vitest + Production Build)
```bash
cd frontend
npm run typecheck
npm run test
npm run build
```

## Scheduled Publishing Cron

To automatically publish due scheduled articles, run on a 5-minute cron:
```bash
cd backend && .venv/bin/python manage.py publish_scheduled_articles
```
