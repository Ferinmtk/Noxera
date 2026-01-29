from __future__ import annotations
from importlib.resources import path
import json
import os

from fastapi import FastAPI
from pydantic import BaseModel
from core.brain import NoxeraBrain
from pathlib import Path


class EventIn(BaseModel):
    name: str
    data: dict = {}


def create_app(brain: NoxeraBrain) -> FastAPI:
    app = FastAPI(title="Noxera", version="0.1")

    @app.get("/health")
    async def health():
        return {"ok": True}

    @app.post("/event")
    async def post_event(payload: EventIn):
        await brain.emit(payload.name, payload.data)
        return {"ok": True, "emitted": payload.name, "data": payload.data}

    @app.post("/quick/{cmd}")
    async def quick(cmd: str):
        cmd = cmd.lower().strip()

        mapping = {
            "enter_bedroom": ("presence.enter", {"zone": "bedroom"}),
            "leave_bedroom": ("presence.leave", {"zone": "bedroom"}),
            "sit_desk": ("desk.sit", {"zone": "desk"}),
            "leave_desk": ("desk.leave", {"zone": "desk"}),
        }

        if cmd not in mapping:
            return {"ok": False, "error": "unknown_command", "allowed": list(mapping.keys())}

        name, data = mapping[cmd]
        await brain.emit(name, data)
        return {"ok": True, "emitted": name, "data": data}
    
    @app.get("/logs")
    async def logs(limit: int = 50):
        path = brain.base_dir / "modules" / "memory.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        logs = data.get("logs", [])
        return {"count": len(logs), "latest": logs[-limit:]}
    

    @app.get("/state")
    async def state():
        return {
            "allow_suspend": os.environ.get("NOXERA_ALLOW_SUSPEND") == "1",
            "noxera_state": brain.state,
        }
    
    
  



    return app
