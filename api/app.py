"""FastAPI application exposing the XMFuzz+ operator console APIs."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from api.models import InterfacesResponse, ModelsResponse, ProtocolsResponse, RunConfigInput, StartRunResponse
from api.services.runtime import manager
from config import BASE_DIR


app = FastAPI(title="XMFuzz+ API", version="1.0.0")
api_router = APIRouter(prefix="/api")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

frontend_dist = BASE_DIR / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/assets", StaticFiles(directory=frontend_dist / "assets"), name="assets")


@app.on_event("startup")
async def startup_event() -> None:
    manager.attach_loop(asyncio.get_running_loop())


@app.get("/", response_model=None)
def root() -> Response:
    index_file = frontend_dist / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return JSONResponse(
        {"message": "XMFuzz+ API is running. Start the frontend dev server on http://127.0.0.1:5173."}
    )


@api_router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@api_router.get("/protocols", response_model=ProtocolsResponse)
def get_protocols() -> ProtocolsResponse:
    return ProtocolsResponse(items=manager.list_protocols())


@api_router.get("/interfaces", response_model=InterfacesResponse)
def get_interfaces() -> InterfacesResponse:
    return InterfacesResponse(items=manager.list_interfaces())


@api_router.get("/ollama/models", response_model=ModelsResponse)
def get_models() -> ModelsResponse:
    items, connected = manager.get_models()
    return ModelsResponse(items=items, connected=connected)


@api_router.post("/run/start", response_model=StartRunResponse)
def start_run(config: RunConfigInput) -> StartRunResponse:
    try:
        status = manager.start_run(config)
        return StartRunResponse(accepted=True, run_id=status.current_run_id or "", status=status)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@api_router.post("/run/stop")
def stop_run() -> dict:
    status = manager.stop_run()
    return {"accepted": True, "status": status.model_dump(mode="json")}


@api_router.get("/run/status")
def run_status() -> dict:
    return manager.status().model_dump(mode="json")


@api_router.get("/run/history")
def run_history() -> list[dict]:
    return [item.model_dump(mode="json") for item in manager.run_history()]


@api_router.get("/run/{run_id}")
def run_details(run_id: str) -> dict:
    try:
        return manager.get_run_summary(run_id).model_dump(mode="json")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@api_router.get("/payloads")
def get_payloads() -> list[dict]:
    return [item.model_dump(mode="json") for item in manager.payloads()]


@api_router.get("/logs")
def get_logs() -> list[dict]:
    return [item.model_dump(mode="json") for item in manager.logs()]


@api_router.get("/artifacts")
def get_artifacts() -> list[dict]:
    return [item.model_dump(mode="json") for item in manager.artifacts()]


@api_router.get("/artifacts/file")
def get_artifact_file(path: str) -> FileResponse:
    artifact_path = (BASE_DIR / path).resolve()
    if not artifact_path.exists():
        raise HTTPException(status_code=404, detail="Artifact not found.")
    return FileResponse(artifact_path)


app.include_router(api_router)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()
    await websocket.send_json({"type": "status", "payload": manager.status().model_dump(mode="json")})
    async for queue in manager.event_bus.subscribe():
        try:
            while True:
                event = await queue.get()
                await websocket.send_json(event)
        except WebSocketDisconnect:
            break
