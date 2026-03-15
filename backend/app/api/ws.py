"""WebSocket endpoint for real-time run progress."""

import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.run_events import run_event_bus

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/runs/{run_id}/ws")
async def run_progress_ws(websocket: WebSocket, run_id: str):
    await websocket.accept()
    queue = run_event_bus.subscribe(run_id)
    try:
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=30.0)
                await websocket.send_text(json.dumps(event))
                if event.get("type") == "completed" or event.get("type") == "failed":
                    break
            except asyncio.TimeoutError:
                # Send keepalive ping
                await websocket.send_text(json.dumps({"type": "ping"}))
    except WebSocketDisconnect:
        logger.debug(f"WS client disconnected for run {run_id}")
    finally:
        run_event_bus.unsubscribe(run_id, queue)
