from __future__ import annotations

import asyncio


class TclTvController:
    def __init__(self, device_id: str, name: str, host: str | None) -> None:
        self.device_id = device_id
        self.name = name
        self.host = host

    async def execute(self, action: str) -> None:
        if action == "power_on":
            print(f"[TCL TV] Power on requested for {self.name}")
            return

        if action == "power_off":
            print(f"[TCL TV] Power off requested for {self.name}")
            return

        print(f"[TCL TV] Unknown action {action} for {self.name}")
        await asyncio.sleep(0)
