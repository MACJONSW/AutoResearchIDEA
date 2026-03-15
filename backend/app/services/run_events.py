"""In-memory pub/sub for run progress events, consumed by WebSocket endpoint."""

import asyncio
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class RunEventBus:
    """Simple pub/sub for broadcasting run step updates to WebSocket clients."""

    def __init__(self):
        # run_id -> set of asyncio.Queue
        self._subscribers: dict[str, set[asyncio.Queue]] = defaultdict(set)

    def subscribe(self, run_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers[run_id].add(q)
        logger.debug(f"WS subscriber added for run {run_id}")
        return q

    def unsubscribe(self, run_id: str, q: asyncio.Queue):
        self._subscribers[run_id].discard(q)
        if not self._subscribers[run_id]:
            del self._subscribers[run_id]

    async def publish(self, run_id: str, event: dict):
        """Broadcast event to all subscribers of a run."""
        for q in list(self._subscribers.get(run_id, [])):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                logger.warning(f"Queue full for run {run_id}, dropping event")


run_event_bus = RunEventBus()
