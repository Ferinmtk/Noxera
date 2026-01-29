from __future__ import annotations

import asyncio
from typing import Dict

from bleak import BleakScanner
from core.brain import NoxeraBrain


class BluetoothPresence:
    def __init__(self, brain: NoxeraBrain, cfg: Dict):
        self.brain = brain
        self.mac = cfg["mac"].lower()
        self.zone = cfg["zone"]
        self.enter_event = cfg["enter_event"]
        self.leave_event = cfg["leave_event"]
        self.scan_interval = cfg.get("scan_interval_s", 5)
        self.leave_after = cfg.get("leave_after_misses", 3)

        self._present = False
        self._misses = 0

    async def run(self) -> None:
        while True:
            try:
                devices = await BleakScanner.discover(timeout=3)
                found = any(
                    d.address and d.address.lower() == self.mac
                    for d in devices
                )

                print(
                    f"[BLE] mac={self.mac} "
                    f"found={found} "
                    f"misses={self._misses} "
                    f"present={self._present}"
                )

                if found:
                    self._misses = 0
                    if not self._present:
                        self._present = True
                        print(
                            f"[BLE] EMIT {self.enter_event} "
                            f"zone={self.zone}"
                        )
                        await self.brain.emit(
                            self.enter_event,
                            {"zone": self.zone},
                        )
                else:
                    self._misses += 1
                    if self._present and self._misses >= self.leave_after:
                        self._present = False
                        print(
                            f"[BLE] EMIT {self.leave_event} "
                            f"zone={self.zone}"
                        )
                        await self.brain.emit(
                            self.leave_event,
                            {"zone": self.zone},
                        )

            except Exception as e:
                print(f"[BLE] ERROR: {e}")

            await asyncio.sleep(self.scan_interval)
