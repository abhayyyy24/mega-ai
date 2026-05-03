# MegaAI — Real-Time Face Detection Video Streaming System

A containerised full-stack application that accepts a live webcam feed, detects faces using MediaPipe, draws axis-aligned bounding boxes using Pillow (no OpenCV), stores ROI data in PostgreSQL, and streams the processed video back to the browser in real time.

---

## Stack

| Layer | Technology |
|---|---|
| Frontend | React 18 + Vite, served via nginx |
| Backend | FastAPI + Uvicorn (async) |
| Face Detection | MediaPipe Tasks API |
| Drawing | Pillow (PIL) — no OpenCV |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2 async + Alembic |
| Containerisation | Docker + docker-compose |

---

## Prerequisites

- Docker Desktop (Windows/Mac) or Docker Engine + docker-compose (Linux)
- Git

That's it. Everything else runs inside containers.

---

## Quick Start (Five Minutes)

```bash
# 1. Clone the repo
git clone https://github.com/your-username/mega-ai.git
cd mega-ai

# 2. Copy env files
cp .env.example .env
cp backend/.env.example backend/.env

# 3. Start everything
docker compose up --build
```

Once the build completes:

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API docs | http://localhost:8000/docs |
| Backend health | http://localhost:8000/health |
| PostgreSQL | localhost:5432 |

Open http://localhost:5173, click **Start Stream**, allow camera access, and the face detection pipeline starts immediately.

---

## Running Locally Without Docker

### Backend

```bash
cd backend

python -m venv .venv
# Windows
.venv\Scripts\activate
# Mac/Linux
source .venv/bin/activate

pip install -r requirements.txt

# Start PostgreSQL separately (or use Docker just for the DB)
docker compose up db -d

# Run migrations
python -m alembic upgrade head

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend will be at http://localhost:5173.

---

## Environment Variables

### Root `.env` (docker-compose substitution)

| Variable | Default | Description |
|---|---|---|
| `POSTGRES_USER` | `megaai` | PostgreSQL username |
| `POSTGRES_PASSWORD` | `megaai_secret` | PostgreSQL password |
| `POSTGRES_DB` | `megaai_db` | PostgreSQL database name |

### `backend/.env`

| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `development` | Environment name |
| `DEBUG` | `true` | Enables SQL echo and debug logs |
| `DATABASE_URL` | see `.env.example` | Async SQLAlchemy connection string |
| `ALLOWED_ORIGINS` | `["http://localhost:5173"]` | CORS allowed origins (JSON array) |
| `MAX_DETECTION_CONFIDENCE` | `0.5` | MediaPipe minimum detection confidence |

### `frontend/.env` (optional)

| Variable | Default | Description |
|---|---|---|
| `VITE_API_URL` | `http://localhost:8000` | Backend HTTP base URL |
| `VITE_WS_URL` | `ws://localhost:8000` | Backend WebSocket base URL |

---

## API Reference

### WebSocket — Ingest feed
```
WS /api/v1/ws/ingest/{session_id}
```
Accepts raw JPEG frames as binary messages. Returns `DetectionResult` JSON on each frame:
```json
{
  "face_detected": true,
  "session_id": "uuid",
  "bounding_box": { "x": 120, "y": 80, "width": 200, "height": 220 },
  "confidence": 0.94,
  "frame_meta": { "frame_width": 640, "frame_height": 480 }
}
```

### WebSocket — Processed stream
```
WS /api/v1/ws/stream/{session_id}
```
Pushes processed JPEG frames (with bounding box drawn) as binary messages at 30fps.

### REST — ROI records
```
GET /api/v1/roi?session_id=<id>&page=1&page_size=50
```
Returns paginated face detection records for a session.

### REST — Sessions list
```
GET /api/v1/roi/sessions
```
Returns all session IDs that have at least one detection record.

### REST — Snapshot
```
GET /api/v1/stream/{session_id}/snapshot
```
Returns the latest processed frame as a static JPEG.

### Health check
```
GET /health
```

Full interactive docs available at http://localhost:8000/docs.

---

## Project Structure

```
mega-ai/
├── backend/
│   ├── app/
│   │   ├── api/routes/       # ingest.py, stream.py, roi.py
│   │   ├── core/             # config.py, logging.py
│   │   ├── db/               # database.py, models.py
│   │   ├── schemas/          # roi.py (pydantic)
│   │   ├── services/         # detection.py, drawing.py, roi_service.py
│   │   └── main.py
│   ├── alembic/              # migrations
│   ├── tests/                # 22 tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # VideoPanel, ROIPanel, StatusBar, SessionPicker
│   │   ├── hooks/            # useWebcam, useIngestSocket, useStreamSocket, useROIData
│   │   ├── pages/            # Dashboard
│   │   └── config/           # constants.js
│   ├── nginx.conf
│   └── Dockerfile
└── docker-compose.yml
```

---

## Running Tests

```bash
cd backend

# Activate venv first
python -m pytest tests/ -v
```

22 tests covering face detection service, Pillow drawing service, and all REST endpoints.

---

## Database Schema

```sql
CREATE TABLE roi_records (
  id            UUID PRIMARY KEY,
  session_id    VARCHAR(64) NOT NULL,
  roi_x         INTEGER NOT NULL,
  roi_y         INTEGER NOT NULL,
  roi_width     INTEGER NOT NULL,
  roi_height    INTEGER NOT NULL,
  frame_width   INTEGER NOT NULL,
  frame_height  INTEGER NOT NULL,
  confidence    FLOAT NOT NULL,
  detected_at   TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX ix_roi_records_session_id ON roi_records (session_id);
CREATE INDEX ix_roi_records_session_detected ON roi_records (session_id, detected_at);
```

---

## Key Design Decisions

**No OpenCV** — Face detection uses the MediaPipe Tasks API. Bounding box drawing uses `Pillow.ImageDraw.rectangle()`. No OpenCV dependency anywhere in the codebase.

**WebSocket architecture** — Two separate WebSocket connections per session: one ingest socket (browser → backend, sends raw frames) and one stream socket (backend → browser, receives processed frames). This separates concerns cleanly and allows the stream endpoint to serve any consumer, not just the sender.

**In-memory frame buffer** — Processed frames are stored in a Python dict keyed by session ID. This is intentional — the assignment scope is a single-process server. A production system would use Redis.

**Single worker** — Uvicorn runs with `--workers 1` because the frame buffer is in-process memory. Multiple workers would break the stream endpoint.

**MediaPipe model auto-download** — The `.tflite` model file is downloaded on first startup if not present. In Docker this happens at container build time via the first run.

---

## AI Collaboration Attestation

This project was built with AI assistance (Claude by Anthropic). The following documents where and how:

| Area | AI Role |
|---|---|
| Project structure | AI proposed the initial folder layout and file order |
| Boilerplate files | AI generated `requirements.txt`, `.env.example`, `alembic.ini`, `pytest.ini` |
| Core implementation | AI wrote first drafts of all files; reviewed, corrected and adapted by developer |
| Bug fixes | MediaPipe API migration (0.10.35 Tasks API), numpy/Python 3.13 compatibility, pydantic-settings env parsing — all diagnosed and fixed collaboratively |
| Tests | AI wrote test scaffolding; developer verified coverage and logic |
| UI design | AI applied tactical HUD aesthetic across all components |
| README | AI drafted; developer reviewed for accuracy |

All code was read, understood, and verified by the developer before committing. Git history reflects incremental, file-by-file development mirroring the actual build order.