# 🌍 AirSense — AI Air Quality Health Reasoning Assistant

> **AirSense** is a production-grade, AI-powered air-quality health reasoning assistant that transforms live atmospheric telemetry into personalized, WHO/EPA-grounded health recommendations and contextual action plans — built with React 18, TypeScript, FastAPI, and SQLAlchemy.

---

## 🌟 Core System Architecture

```
[ Frontend: React 18 + TS + Vite + Tailwind CSS ]
                       ↓  (HTTPS REST + Bearer JWT)
[ Backend: FastAPI Production API ]
       ├── [ Auth & Identity: Custom JWT + Google Identity Services ID-Token Verification ]
       ├── [ Location Engine: Coordinate-First Global Open-Meteo Integration ]
       ├── [ Personalization: 5 Canonical Health Profiles + 4 Activity Contexts ]
       ├── [ Storage: SQLAlchemy ORM (PostgreSQL / SQLite with connection pooling) ]
       └── [ AI Intelligence: RAG + OpenRouter + Deterministic WHO/EPA Grounded Fallback ]
```

---

## 🔒 Key Design Principles & Guarantees

1. **Recommendation-First Experience**: What the air means for your health precedes raw numeric data.
2. **Strict Telemetry Integrity**: 100% authentic atmospheric data from Open-Meteo with zero mock, synthetic, or hardcoded values.
3. **Location Separation**:
   - `selectedLocation`: Drives Dashboard, Chat, Trends, and Compare.
   - `alertMonitoringLocation`: Independently drives real-time safety threshold evaluations.
   - `homeLocation`: User's permanent profile default.
4. **Canonical Health Profiles**: `none`, `asthma`, `elderly`, `child`, `outdoor_worker`.
5. **Durable Persistence**: All user preferences and historical readings survive server restarts via SQLAlchemy connection pooling and durable relational databases.
6. **Zero Runtime Firebase**: Completely independent, cryptographically verified JWT & Google OAuth authentication.

---

## 🚀 Quick Setup & Local Execution

### Prerequisites
- **Node.js**: v18+ (Node v20+ recommended)
- **Python**: 3.11+

---

### 1. Backend Setup (FastAPI)

```bash
# 1. Navigate to backend
cd backend

# 2. Create virtual environment
python -m venv .venv

# 3. Activate virtual environment
# On Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Start development server
uvicorn app.main:app --reload --port 8000
```
- **API Base URL**: `http://localhost:8000`
- **Health & Readiness Check**: `http://localhost:8000/health`
- **Interactive Swagger Documentation**: `http://localhost:8000/docs`

---

### 2. Frontend Setup (React + Vite + TypeScript)

```bash
# 1. Navigate to frontend
cd frontend

# 2. Install dependencies
npm install

# 3. Start development server
npm run dev
```
- **Frontend App URL**: `http://localhost:5173`

---

### 3. Production Build & Test Commands

```bash
# Run complete backend pytest suite (115 tests)
cd backend
pytest tests/ -v

# Run frontend TypeScript check
cd frontend
npx tsc --noEmit

# Run frontend production build
npm run build
```

---

## ⚙️ Environment Variables Template (`.env.example`)

```ini
# Database (SQLite locally, PostgreSQL in managed cloud production)
DATABASE_URL=sqlite:///./airsense.db

# Authentication Security
JWT_SECRET=change_this_to_a_random_32_plus_character_string_in_production
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=10080

# Google OAuth Server-Side Verification
GOOGLE_CLIENT_ID=your_google_oauth_client_id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_google_oauth_client_secret

# OpenRouter AI Integration (with automatic grounded RAG fallback)
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=anthropic/claude-opus-5

# Vector Database Persistence
CHROMA_PERSIST_DIR=./chroma_db

# Frontend Config
VITE_API_BASE_URL=http://localhost:8000
BACKEND_URL=https://backend-two-blush-37.vercel.app
```

---

## 🎨 Design System & Tokens

| Token | Hex | Usage |
|---|---|---|
| **Deep Atmosphere** | `#0B1220` | Desktop sidebar, dark contrast surfaces |
| **Clear Sky** | `#4FA8E0` | Good AQI accent, primary CTA |
| **Hazy Amber** | `#E0A458` | Moderate AQI accent, warning badges |
| **Alert Rust** | `#D64545` | Unhealthy / Hazardous AQI, alert states |
| **Mist White** | `#F4F7FA` | Dominant light surface background |
| **Slate Ink** | `#64748B` | Secondary typography & border strokes |

---

## 📄 License
This project is proprietary and confidential — AirSense Engineering.
