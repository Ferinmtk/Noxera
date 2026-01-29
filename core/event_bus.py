from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, List


@dataclass
class Event:
    name: str
    data: Dict[str, Any]


Handler = Callable[[Event], Awaitable[None]]


class EventBus:
    def __init__(self) -> None:
        self._handlers: Dict[str, List[Handler]] = {}
        self._lock = asyncio.Lock()

    async def subscribe(self, event_name: str, handler: Handler) -> None:
        async with self._lock:
            self._handlers.setdefault(event_name, []).append(handler)

    async def publish(self, event: Event) -> None:
        async with self._lock:
            handlers = list(self._handlers.get(event.name, []))

        for handler in handlers:
            await handler(event)
