<p align="center">
  <img src="assets/banner.svg" alt="AirSense Banner" width="100%" />
</p>

<h1 align="center">AirSense</h1>

<p align="center">
  <strong>AI-powered air-quality health reasoning assistant transforming live Open-Meteo telemetry into personalized, WHO/EPA-grounded action plans.</strong>
</p>

<p align="center">
  <a href="https://frontend-bice-xi-29.vercel.app/"><img src="https://img.shields.io/badge/Live_Demo-frontend--bice--xi--29.vercel.app-6366F1?style=flat-square&logo=vercel&logoColor=white" alt="Live Demo" /></a>
  <img src="https://img.shields.io/badge/React-19_%2B_Vite-0F172A?style=flat-square&logo=react&logoColor=61DAFB" alt="React and Vite" />
  <img src="https://img.shields.io/badge/FastAPI-Python_3.11-0F172A?style=flat-square&logo=fastapi&logoColor=009688" alt="FastAPI" />
  <img src="https://img.shields.io/badge/SQLAlchemy-2.x-0F172A?style=flat-square" alt="SQLAlchemy" />
  <img src="https://img.shields.io/badge/Data-Open--Meteo-0F172A?style=flat-square" alt="Open-Meteo" />
</p>

---

## Live Demo

- **Web Application:** [https://frontend-bice-xi-29.vercel.app/](https://frontend-bice-xi-29.vercel.app/)
- **Repository:** [https://github.com/Tusharjadhav2316-dev/AirSense](https://github.com/Tusharjadhav2316-dev/AirSense)

---

## Application Screenshots

Live UI screenshots are queued in [`assets/screenshots/`](assets/screenshots/README.md) for capture from an active session:

| View | Planned File | Description | Status |
| :--- | :--- | :--- | :--- |
| **AQI Health Dashboard** | `assets/screenshots/dashboard.png` | Live AQI & personalized guidance card | Pending capture |
| **RAG Chat Reasoning** | `assets/screenshots/chat-reasoning.png` | WHO/EPA-grounded Q&A response | Pending capture |
| **Alerts & Trends** | `assets/screenshots/alerts.png` | Alert monitoring & Recharts trend view | Pending capture |

---

## Problem Statement

Raw Air Quality Index (AQI) numbers rarely tell people *what action to take* for their specific health profile or activity level. AirSense pairs live atmospheric readings with user sensitivity profiles and public WHO/EPA guidance so recommendations stay grounded in real telemetry rather than generic advice.

---

## Key Features

1. **Coordinate-First Live Telemetry (Open-Meteo):** Fetches real-time air-quality and weather measurements (`backend/app/services/openmeteo.py`) with 10-minute caching and zero synthetic/mock sensor data.
2. **Independent Location State Separation:** Separates `selectedLocation` (Dashboard, Chat, Trends, Compare), `alertMonitoringLocation` (real-time alert threshold checks), and `homeLocation` (permanent user default).
3. **Five Canonical Health Profiles:** Personalizes advice across `none`, `asthma`, `elderly`, `child`, and `outdoor_worker` profiles plus activity context.
4. **WHO/EPA-Grounded RAG + Deterministic Fallback:** Retrieves guidance from processed WHO/EPA chunks and a prebuilt vector index (`backend/app/rag/`), generating OpenRouter responses with a deterministic rule-based fallback when LLM calls are unavailable.
5. **JWT & Google OAuth + SQLAlchemy Persistence:** Custom JWT (`python-jose`, `passlib[bcrypt]`) and Google Identity Services verification (`google-auth`) persisted in SQLite locally or PostgreSQL in production (`backend/app/models/`).

---

## Architecture & Reasoning Workflow

```mermaid
flowchart LR
    UI["React + TypeScript + Vite UI<br/>(TanStack Query & Recharts)"] -->|Bearer JWT / HTTPS| API["FastAPI Backend (/api/v1)<br/>(Auth, AQI, Agent, Chat, Alerts)"]
    API --> OM["Open-Meteo Geocoding & AQI APIs"]
    API --> DB["SQLAlchemy 2.x ORM<br/>(SQLite / PostgreSQL)"]
    API --> RAG["WHO/EPA RAG Retriever<br/>(backend/rag_sources/)"]
    RAG --> Reason{"OpenRouter LLM<br/>Available?"}
    Reason -->|Yes| LLM["OpenRouter Grounded Reasoning"]
    Reason -->|No / Fallback| Det["Deterministic WHO/EPA Guidance"]
```

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React (via Vite `8.2.0` & `@types/react ^19.2`), TypeScript `~6.0`, Tailwind CSS v4, TanStack React Query, React Router, Recharts, Lucide React |
| **Backend** | Python 3.11+, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.x, Pandas, HTTPX |
| **Auth & Security** | `python-jose[cryptography]`, `passlib[bcrypt]`, `google-auth` (Google Identity Services ID-token verification) |
| **AI & Data** | Open-Meteo API, OpenRouter API, custom RAG pipeline (`backend/app/rag/`) |
| **Testing** | Pytest (115 tests across 15 `backend/tests/test_*.py` modules) |

---

## API Endpoint Overview

All routers are mounted under `/api/v1` (and also exposed at root level in `backend/app/main.py`):

| Group | Method & Path | Purpose |
| :--- | :--- | :--- |
| **Health** | `GET /api/v1/health` | Service health & readiness check |
| **Auth** | `POST /api/v1/auth/register`, `POST /api/v1/auth/login` | Account registration & JWT login |
| **OAuth & Profile** | `GET / POST /api/v1/auth/oauth`, `GET /api/v1/auth/me`, `PATCH /api/v1/auth/profile` | Google OAuth verification & health-profile updates |
| **Air Quality** | `GET /api/v1/aqi/locations`, `/current`, `/forecast`, `/trend` | Geocoding, live AQI, 24–48h forecast, trend analytics |
| **Agent & Chat** | `POST /api/v1/agent/advice`, `POST /api/v1/agent/compare`, `POST /api/v1/chat` | Health action plans, city comparisons, RAG chat |
| **Alerts** | `GET /api/v1/alerts`, `DELETE /api/v1/alerts/{alert_id}` | Active AQI alerts & alert dismissal |

Interactive Swagger docs are available locally at `http://localhost:8000/docs`.

---

## Local Installation & Setup

### 1. Backend (`backend/`)

```bash
git clone https://github.com/Tusharjadhav2316-dev/AirSense.git
cd AirSense/backend

python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux:       source .venv/bin/activate

pip install -r requirements.txt
cp ../.env.example .env
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (`frontend/`)

```bash
cd ../frontend
npm ci
cp .env.example .env
npm run dev
```

Frontend runs at `http://localhost:5173`.

---

## Environment Variables

Use [`.env.example`](.env.example) and [`frontend/.env.example`](frontend/.env.example) with placeholder values only:

### Backend (`.env`)

| Variable | Purpose | Placeholder |
| :--- | :--- | :--- |
| `DATABASE_URL` | SQLAlchemy connection string (auto-uses `/tmp/airsense.db` on Vercel) | `sqlite:///./airsense.db` |
| `JWT_SECRET` | HS256 signing secret (32+ chars in production) | `change_this_to_a_random_32_plus_character_string` |
| `JWT_ALGORITHM` / `JWT_EXPIRE_MINUTES` | Token algorithm & expiry | `HS256` / `10080` |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | Google OAuth verification | `your_google_oauth_client_id` |
| `OPENROUTER_API_KEY` | OpenRouter reasoning key (falls back deterministically if unset) | `your_openrouter_api_key_here` |
| `OPENROUTER_BASE_URL` / `LLM_MODEL` | OpenRouter endpoint & model identifier | `https://openrouter.ai/api/v1` |
| `CHROMA_PERSIST_DIR` | Vector store directory path | `./chroma_db` |

### Frontend (`frontend/.env`)

| Variable | Purpose | Placeholder |
| :--- | :--- | :--- |
| `VITE_API_BASE_URL` / `VITE_BACKEND_URL` | FastAPI backend base URL | `http://localhost:8000` |
| `VITE_GOOGLE_CLIENT_ID` | Google Identity Services client ID | `your_google_oauth_client_id` |

---

## Testing

```bash
# Backend pytest suite (115 tests across 15 test modules)
cd backend
pytest tests/ -v

# Frontend TypeScript check & production build
cd ../frontend
npx tsc --noEmit
npm run build
```

---

## Security & Data-Handling Notes

- **Not Medical Advice:** AirSense provides informational air-quality guidance grounded in public WHO/EPA thresholds; recommendations are **not** medical diagnoses.
- **Authentication & Storage:** Passwords are hashed with `passlib[bcrypt]`, sessions use signed JWTs, and Google OAuth tokens are verified server-side via `google-auth`.
- **Serverless SQLite Caveat:** In Vercel serverless deployments (`api/index.py`), SQLite defaults to `/tmp/airsense.db` (ephemeral across cold starts); managed PostgreSQL via `DATABASE_URL` is recommended for durable cloud persistence.

---

## Limitations & Future Improvements

- **Known Limitations:** Frontend unit tests (Vitest) and automated GitHub Actions CI are not yet configured; serverless SQLite persistence is non-durable without an external PostgreSQL `DATABASE_URL`.
- **Future Improvements:** Add Alembic migrations for PostgreSQL deployments, configure GitHub Actions CI for backend `pytest` and frontend builds, and add scheduled background alert notifications.
