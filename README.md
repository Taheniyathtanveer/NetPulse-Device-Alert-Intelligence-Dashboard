# NetPulse Capstone 7

An independent FastAPI + SQLAlchemy + SQLite service and React + Vite + TypeScript dashboard. This workspace was empty when Capstone 7 began, so the prior-capstone baseline has been recreated from the requested feature summary rather than extended from existing source.

## Run

Backend (from `backend/`):

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API listens on `http://127.0.0.1:8000`; OpenAPI docs are at `/docs`. The default database is `backend/netpulse.db`. Set `DATABASE_URL` to use another SQLite file. The database is created on application startup and is never reset.

Frontend (from `frontend/`):

```bash
npm install
npm run dev
```

Vite proxies `/api` requests to the backend. Run tests from `backend/` with `python -m pytest -q`; all tests use an in-memory SQLite database.

## Analytics

`GET /api/analytics/devices` reports inventory totals, counts grouped by device type and status, alert totals and per-device counts, devices with repeated alerts, and each device's latest alert. Analytics uses read-only SQLAlchemy SELECT queries. The schema contains `devices(id, name, ip_address, device_type, status, created_at)` and `alerts(id, device_id, message, created_at)`, with `alerts.device_id` referencing `devices.id`.