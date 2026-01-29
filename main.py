from __future__ import annotations
from pathlib import Path

import asyncio
import uvicorn
import json

from core.brain import NoxeraBrain
from interface.console_input import run_console
from interface.http_api import create_app
from modules.bluetooth_presence import BluetoothPresence


async def run_api(brain: NoxeraBrain) -> None:
    app = create_app(brain)
    config = uvicorn.Config(app, host="0.0.0.0", port=8000, log_level="info")
    server = uvicorn.Server(config)
    await server.serve()


async def main() -> None:
    base_dir = Path(__file__).parent
    brain = NoxeraBrain(base_dir=base_dir)

    brain.load()
    await brain.start()

    presence_cfg = json.loads(
        (base_dir / "config" / "presence.json").read_text(encoding="utf-8")
    )

    for dev in presence_cfg.get("devices", []):
        if dev.get("type") == "bluetooth":
            watcher = BluetoothPresence(brain, dev)
            asyncio.create_task(watcher.run())




    print("Noxera is running.")
    await asyncio.gather(
        run_api(brain),
        run_console(brain),
    )


if __name__ == "__main__":
    asyncio.run(main())
