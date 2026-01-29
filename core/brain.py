from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.event_bus import Event, EventBus
from core.state import StateStore
from controllers.laptop import LaptopController
from controllers.tv_tcl import TclTvController
from modules.memory_store import MemoryStore


class NoxeraBrain:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir
        self.bus = EventBus()
        self.memory = MemoryStore(base_dir / "modules" / "memory.json")

        self.state_store = StateStore(base_dir / "modules" / "state.json")
        self.state: Dict[str, Any] = self.state_store.read()

        self._cooldowns: dict[str, float] = {}
        self._device_locks: dict[str, asyncio.Lock] = {}

        self.devices: Dict[str, Any] = {}
        self.rules: List[Dict[str, Any]] = []

    def _load_json(self, rel_path: str) -> Dict[str, Any]:
        path = self.base_dir / rel_path
        return json.loads(path.read_text(encoding="utf-8"))

    def _rule_key(self, rule: Dict[str, Any]) -> str:
        when = rule.get("when", {})
        do = rule.get("do", [])
        return json.dumps({"when": when, "do": do}, sort_keys=True)

    def _save_state(self) -> None:
        self.state_store.write(self.state)


    def _state_matches(self, required: Dict[str, Any]) -> bool:
        # NOT operator
        if "not" in required:
            return not self._state_matches(required["not"])

        # ALL_OF operator
        if "all_of" in required:
            conditions = required.get("all_of", [])
            return all(self._state_matches(cond) for cond in conditions)

        # ANY_OF operator
        if "any_of" in required:
            conditions = required.get("any_of", [])
            return any(self._state_matches(cond) for cond in conditions)

        # Simple key == value checks
        for key, expected in required.items():
            actual = self.state.get(key, None)
            if actual != expected:
                return False

        return True

    def _apply_state_update(self, event: Event) -> None:
        name = event.name
        data = event.data or {}
        zone = data.get("zone")

        if name == "presence.enter" and zone:
            self.state["current_zone"] = zone
            self.state[f"zone.{zone}.occupied"] = True

        if name == "presence.leave" and zone:
            self.state[f"zone.{zone}.occupied"] = False
            if self.state.get("current_zone") == zone:
                self.state["current_zone"] = None

        if name == "desk.sit":
            self.state["desk.occupied"] = True
            self.state["current_activity"] = "desk"

        if name == "desk.leave":
            self.state["desk.occupied"] = False
            if self.state.get("current_activity") == "desk":
                self.state["current_activity"] = None

        self._save_state()

    def load(self) -> None:
        devices_cfg = self._load_json("config/devices.json")
        rules_cfg = self._load_json("config/rules.json")

        self.rules = rules_cfg.get("rules", [])
        self.devices = {}

        for d in devices_cfg.get("devices", []):
            dtype = d.get("type")
            did = d.get("id")

            if dtype == "laptop":
                self.devices[did] = LaptopController(
                    device_id=did,
                    name=d.get("name", did),
                )
            elif dtype == "tv_tcl":
                self.devices[did] = TclTvController(
                    device_id=did,
                    name=d.get("name", did),
                    host=d.get("host"),
                )
            else:
                raise ValueError(f"Unknown device type: {dtype}")

    async def start(self) -> None:
        for evt in ["presence.enter", "presence.leave", "desk.sit", "desk.leave"]:
            await self.bus.subscribe(evt, self._on_event)

    async def emit(self, name: str, data: Optional[Dict[str, Any]] = None) -> None:
        await self.bus.publish(Event(name=name, data=data or {}))

    async def _on_event(self, event: Event) -> None:
        await self.memory.append_log({"event": event.name, "data": event.data})

        self._apply_state_update(event)

        for rule in self.rules:
            when = rule.get("when", {})
            if when.get("event") != event.name:
                continue

            for k, v in when.items():
                if k == "event":
                    continue
                if event.data.get(k) != v:
                    break
            else:
                required_state = rule.get("if_state", {})
                if required_state and not self._state_matches(required_state):
                    await self.memory.append_log(
                        {
                            "skipped": "state_mismatch",
                            "required": required_state,
                            "state": self.state,
                            "trigger": event.name,
                            "data": event.data,
                        }
                    )
                    continue

                cooldown_s = float(rule.get("cooldown_s", 0))
                key = self._rule_key(rule)
                now = time.time()
                last = self._cooldowns.get(key, 0.0)

                if cooldown_s > 0 and (now - last) < cooldown_s:
                    await self.memory.append_log(
                        {
                            "skipped": "cooldown",
                            "cooldown_s": cooldown_s,
                            "trigger": event.name,
                            "data": event.data,
                        }
                    )
                    continue

                self._cooldowns[key] = now

                for action in rule.get("do", []):
                    await self._run_action(action, event)

    async def _run_action(self, action: Dict[str, Any], event: Event) -> None:
        device_id = action.get("device_id")
        act = action.get("action")

        device = self.devices.get(device_id)
        if not device:
            await self.memory.append_log({"error": "device_missing", "device_id": device_id})
            return

        if device_id not in self._device_locks:
            self._device_locks[device_id] = asyncio.Lock()

        await self.memory.append_log({"action": act, "device_id": device_id, "trigger": event.name})

        async with self._device_locks[device_id]:
            await device.execute(act)
