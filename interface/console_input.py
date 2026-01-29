from __future__ import annotations

import asyncio
from core.brain import NoxeraBrain


HELP = """
Commands
  enter bedroom
  leave bedroom
  sit desk
  leave desk
  help
  quit
"""


async def run_console(brain: NoxeraBrain) -> None:
    print(HELP.strip())
    loop = asyncio.get_event_loop()

    while True:
        cmd = await loop.run_in_executor(None, input, "noxera> ")
        cmd = cmd.strip().lower()

        if cmd in {"quit", "exit"}:
            return

        if cmd == "help":
            print(HELP.strip())
            continue

        if cmd == "enter bedroom":
            await brain.emit("presence.enter", {"zone": "bedroom"})
            continue

        if cmd == "leave bedroom":
            await brain.emit("presence.leave", {"zone": "bedroom"})
            continue

        if cmd == "sit desk":
            await brain.emit("desk.sit", {"zone": "desk"})
            continue

        if cmd == "leave desk":
            await brain.emit("desk.leave", {"zone": "desk"})
            continue
        
        if cmd == "logs":
            try:
                path = brain.base_dir / "modules" / "memory.json"
                print(path.read_text(encoding="utf-8"))
            except Exception as e:
                print(f"Failed to read logs: {e}")
            continue


        

        print("Unknown command. Type help.")
