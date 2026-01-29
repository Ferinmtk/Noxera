from __future__ import annotations

import asyncio
import os
import shutil
import subprocess


def _has(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def _run(args: list[str]) -> tuple[int, str]:
    try:
        p = subprocess.run(args, capture_output=True, text=True, check=False)
        out = (p.stdout or "") + (p.stderr or "")
        return p.returncode, out.strip()
    except Exception as e:
        return 1, str(e)


class LaptopController:
    def __init__(self, device_id: str, name: str) -> None:
        self.device_id = device_id
        self.name = name

    async def execute(self, action: str) -> None:
        if action == "wake":
            await self._wake()
            return

        if action == "sleep":
            await self._sleep()
            return

        if action == "screen_off":
            await self._screen_off()
            return

        if action == "lock":
            await self._lock()
            return

        print(f"[Laptop] Unknown action {action} for {self.name}")
        await asyncio.sleep(0)

    async def _wake(self) -> None:
        print(f"[Laptop] Wake requested for {self.name}")

        # GNOME Wayland: try to deactivate screensaver if active (does not unlock)
        if _has("gdbus"):
            code, out = _run(
                [
                    "gdbus",
                    "call",
                    "--session",
                    "--dest",
                    "org.gnome.ScreenSaver",
                    "--object-path",
                    "/org/gnome/ScreenSaver",
                    "--method",
                    "org.gnome.ScreenSaver.SetActive",
                    "false",
                ]
            )
            if code == 0:
                print("[Laptop] ScreenSaver deactivate requested via gdbus")
                return
            print(f"[Laptop] gdbus failed: {out}")

        # X11 fallback (usually no-op on Wayland)
        if _has("xset") and os.environ.get("DISPLAY"):
            code, out = _run(["xset", "dpms", "force", "on"])
            if code == 0:
                print("[Laptop] Display on via xset")
                return
            print(f"[Laptop] xset failed: {out}")

        print("[Laptop] Wake fallback complete")

    async def _lock(self) -> None:
        print(f"[Laptop] Lock requested for {self.name}")

        # GNOME Wayland friendly: loginctl lock-session
        if _has("loginctl"):
            code, out = _run(["loginctl", "lock-session"])
            if code == 0:
                print("[Laptop] Locked via loginctl")
                return
            print(f"[Laptop] loginctl lock-session failed: {out}")

        # GNOME screensaver lock fallback (may not exist on all setups)
        if _has("gdbus"):
            code, out = _run(
                [
                    "gdbus",
                    "call",
                    "--session",
                    "--dest",
                    "org.gnome.ScreenSaver",
                    "--object-path",
                    "/org/gnome/ScreenSaver",
                    "--method",
                    "org.gnome.ScreenSaver.Lock",
                ]
            )
            if code == 0:
                print("[Laptop] Locked via gdbus ScreenSaver.Lock")
                return
            print(f"[Laptop] gdbus lock failed: {out}")

        print("[Laptop] Lock fallback complete")

    async def _screen_off(self) -> None:
        print(f"[Laptop] Screen off requested for {self.name}")

        # On Wayland we cannot reliably force DPMS off. Best practical behavior:
        # lock the session which turns the screen off soon depending on GNOME settings.
        await self._lock()

    async def _sleep(self) -> None:
        print(f"[Laptop] Sleep requested for {self.name}")

        # Guard so you do not accidentally suspend while testing.
        # Set NOXERA_ALLOW_SUSPEND=1 when you are ready.
        if os.environ.get("NOXERA_ALLOW_SUSPEND") != "1":
            print("[Laptop] Suspend blocked. Set NOXERA_ALLOW_SUSPEND=1 to allow.")
            return

        if _has("systemctl"):
            code, out = _run(["systemctl", "suspend"])
            if code == 0:
                print("[Laptop] Suspended via systemctl")
                return
            print(f"[Laptop] systemctl suspend failed: {out}")
            return

        print("[Laptop] systemctl not found. Cannot suspend.")
