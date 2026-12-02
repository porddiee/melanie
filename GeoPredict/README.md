# GeoPredict

**GeoPredict** is a Philippine-focused geographic analytics and regional development prediction platform.

## Project Structure

```text
GeoPredict/
├── frontend/          # Next.js App Router + TypeScript + Tailwind + shadcn/ui
│   ├── app/
│   ├── components/
│   ├── hooks/
│   ├── lib/
│   ├── services/
│   └── types/
├── backend/           # FastAPI + Pandas + NumPy + Scikit-learn
│   ├── app/
│   ├── routes/
│   ├── services/
│   ├── models/
│   ├── schemas/
│   ├── utils/
│   ├── datasets/
│   └── tests/
├── docs/              # Architecture and technical documentation
└── README.md
```

## Technology Stack

- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS, shadcn/ui, Lucide React, Recharts, React Leaflet
- **Backend:** Python, FastAPI, Pandas, NumPy, Scikit-learn
- **Database:** Supabase PostgreSQL

## Prerequisites

- Node.js 20+ and npm
- Python 3.11+
- A Supabase PostgreSQL project (for database-backed phases)

## Setup & Installation

### 1. Backend Setup

```bash
cd GeoPredict/backend
python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS/Linux:**
  ```bash
  source .venv/bin/activate
  ```

Install dependencies and configure environment variables:

```bash
pip install -r requirements.txt
cp .env.example .env
```

Update `.env` with your Supabase PostgreSQL credentials when ready.

### 2. Frontend Setup

```bash
cd GeoPredict/frontend
npm install
cp .env.example .env.local
```

Ensure `NEXT_PUBLIC_API_BASE_URL` in `.env.local` points to the FastAPI server (default: `http://localhost:8000`).

## Running the Applications

### Start the Backend (FastAPI)

From `GeoPredict/backend` (with `.venv` activated):

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API root: `http://localhost:8000/`
- Liveness check: `http://localhost:8000/api/v1/health`
- Readiness check: `http://localhost:8000/api/v1/health/ready`
- Interactive OpenAPI docs: `http://localhost:8000/docs`

### Start the Frontend (Next.js)

From `GeoPredict/frontend`:

```bash
npm run dev
```

- Frontend URL: `http://localhost:3000`

## Running Tests & Checks

### Backend Tests

From `GeoPredict/backend`:

```bash
pytest -v
```

### Frontend Build & Lint

From `GeoPredict/frontend`:

```bash
npm run lint
npm run build
```
