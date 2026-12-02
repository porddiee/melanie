# GeoPredict Architecture Overview

GeoPredict is structured as two decoupled applications sharing a Supabase PostgreSQL database:

- `frontend/`: Next.js App Router (TypeScript, Tailwind CSS, shadcn/ui, Lucide React, Recharts, React Leaflet)
- `backend/`: Python FastAPI service (Pandas, NumPy, Scikit-learn, Psycopg)

## Communication Flow

1. Frontend service modules in `frontend/services/` call the FastAPI backend through the centralized `apiRequest` client in `frontend/lib/api-client.ts`.
2. Backend routes in `backend/routes/` delegate to domain services in `backend/services/` and validate payloads with Pydantic schemas in `backend/schemas/`.
3. Global exception handlers in `backend/utils/exceptions.py` return a consistent JSON error envelope (`{ success: false, error: { code, message, details }, timestamp }`).
