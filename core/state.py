from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


class StateStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text(json.dumps({"state": {}}, indent=2), encoding="utf-8")

    def read(self) -> Dict[str, Any]:
        return json.loads(self.path.read_text(encoding="utf-8")).get("state", {})

    def write(self, state: Dict[str, Any]) -> None:
        payload = {"state": state, "ts": datetime.utcnow().isoformat()}
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
