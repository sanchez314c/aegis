"""AEGIS Analysis Server — FastAPI Application"""
import os
import uuid
import asyncio
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends, Header, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .analyzer_registry import AnalyzerRegistry
from .analysis_manager import AnalysisManager

app = FastAPI(title="AEGIS Analysis Server", version="1.0.0")

# CORS for localhost Electron
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Singletons
registry = AnalyzerRegistry()
manager = AnalysisManager(registry)

# WebSocket connections for progress updates
ws_clients: set[WebSocket] = set()


# ── Auth Dependency ──
async def verify_token(authorization: Optional[str] = Header(None)):
    expected = os.environ.get("AEGIS_AUTH_TOKEN", "")
    if not expected:
        return True
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing auth token")
    token = authorization.replace("Bearer ", "")
    if token != expected:
        raise HTTPException(status_code=403, detail="Invalid auth token")
    return True


# ── Models ──
class AnalysisRequest(BaseModel):
    media_path: str
    analyzers: list[str]
    options: dict = {}


class AnalysisStatusResponse(BaseModel):
    id: str
    status: str
    progress: float
    current_analyzer: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None


class AnalysisResultResponse(BaseModel):
    id: str
    status: str
    results: dict = {}
    errors: dict = {}


# ── Routes ──
@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0", "timestamp": datetime.utcnow().isoformat()}


@app.get("/analyzers", dependencies=[Depends(verify_token)])
async def list_analyzers():
    return registry.list_analyzers()


@app.post("/analysis/start", dependencies=[Depends(verify_token)])
async def start_analysis(req: AnalysisRequest):
    analysis_id = str(uuid.uuid4())[:12]

    # Validate analyzers exist
    available = {a["id"] for a in registry.list_analyzers()}
    unknown = set(req.analyzers) - available
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown analyzers: {', '.join(unknown)}")

    # Validate media path
    media_path = req.media_path
    if not os.path.isfile(media_path):
        raise HTTPException(status_code=404, detail=f"Media file not found: {media_path}")

    # Start analysis in background
    asyncio.create_task(
        manager.run_analysis(analysis_id, media_path, req.analyzers, req.options, _broadcast_progress)
    )

    return {"id": analysis_id, "status": "started", "analyzers": req.analyzers}


@app.get("/analysis/{analysis_id}/status", dependencies=[Depends(verify_token)])
async def analysis_status(analysis_id: str):
    status = manager.get_status(analysis_id)
    if not status:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return AnalysisStatusResponse(**status)


@app.get("/analysis/{analysis_id}/result", dependencies=[Depends(verify_token)])
async def analysis_result(analysis_id: str):
    result = manager.get_result(analysis_id)
    if not result:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return AnalysisResultResponse(**result)


@app.post("/analysis/{analysis_id}/cancel", dependencies=[Depends(verify_token)])
async def cancel_analysis(analysis_id: str):
    success = manager.cancel(analysis_id)
    if not success:
        raise HTTPException(status_code=404, detail="Analysis not found or already completed")
    return {"id": analysis_id, "status": "cancelled"}


# ── WebSocket for real-time progress ──
@app.websocket("/ws/progress")
async def ws_progress(websocket: WebSocket):
    await websocket.accept()
    ws_clients.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_clients.discard(websocket)


async def _broadcast_progress(analysis_id: str, data: dict):
    """Broadcast progress to all connected WebSocket clients."""
    message = {"analysis_id": analysis_id, **data}
    dead = set()
    for ws in ws_clients:
        try:
            await ws.send_json(message)
        except Exception:
            dead.add(ws)
    ws_clients -= dead
