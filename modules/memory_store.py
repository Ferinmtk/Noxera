from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


class MemoryStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text(json.dumps({"logs": []}, indent=2), encoding="utf-8")

    def _read(self) -> Dict[str, Any]:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, data: Dict[str, Any]) -> None:
        self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    async def append_log(self, item: Dict[str, Any]) -> None:
        data = self._read()
        logs: List[Dict[str, Any]] = data.get("logs", [])
        item["ts"] = datetime.utcnow().isoformat()
        logs.append(item)
        data["logs"] = logs[-500:]
        self._write(data)
