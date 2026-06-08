# XMFuzz+ GUI

## Backend
- Install Python requirements: `pip install -r requirements.txt`
- Start API: `python -m uvicorn api.app:app --host 127.0.0.1 --port 8000 --reload`

## Frontend
- `cd frontend`
- `npm install`
- `npm run dev -- --host 127.0.0.1 --port 5173`

## One-command helper
- Run `./start_xmfuzz_gui.ps1` from the repo root to launch backend and frontend in separate PowerShell windows.

## Notes
- The frontend expects the FastAPI backend on `127.0.0.1:8000`.
- Live updates stream over `/ws`.
- If you build the frontend with `npm run build`, the backend can serve `frontend/dist` at `http://127.0.0.1:8000/`.
