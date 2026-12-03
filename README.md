# PentTestAi

PentestAI — vulnerability scanning workspace (plugin + backend).

## Structure

- `plugin/` — React + Vite frontend
- `backend/` — FastAPI + Supabase Postgres API

## Local setup

### Backend
1. Copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL`
2. `cd backend && pip install -r requirements.txt`
3. `python main.py`

### Plugin
1. Copy `plugin/.env.example` to `plugin/.env` (`VITE_BACKEND=http://localhost:5032`)
2. `cd plugin && npm install && npm run dev`
