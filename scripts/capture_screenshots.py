#!/usr/bin/env python3
"""Capture polished dashboard screenshots using Brave (Flatpak) over Chrome DevTools Protocol.

The script:
1. Ensures the ERP database exists (seeds the synthetic dataset if needed).
2. Starts a temporary Streamlit server (login screen capture uses auth, page captures disable it).
3. Drives headless Brave via CDP, waiting for Streamlit to finish rendering.
4. Saves PNG files under ``assets/screenshots``.

Usage:
    .venv/bin/python scripts/capture_screenshots.py            # all screenshots
    .venv/bin/python scripts/capture_screenshots.py --only overview,assistant
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import signal
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

import requests
import websockets

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

CDP_PORT = 9223
OUT_DIR = ROOT / "assets" / "screenshots"
LOG_DIR = ROOT / "data" / "logs"

# name -> (page title, path/query, height, full_page, wait_chat)
PAGE_SHOTS: dict[str, dict] = {
    "overview": {"title": "Executive Dashboard", "query": "page=Executive%20Dashboard", "height": 1750, "full": False, "max_height": 2400},
    "assistant": {
        "title": "AI Business Assistant",
        "query": "page=AI%20Business%20Assistant&ask=" + urllib.parse.quote("Give me a complete business performance analysis."),
        "height": 1550, "full": False, "wait_chat": True,
    },
    "sales": {"title": "Sales Management", "query": "page=Sales%20Management", "height": 1450, "full": False},
    "inventory": {"title": "Inventory Management", "query": "page=Inventory%20Management", "height": 1450, "full": False},
    "finance": {"title": "Financial Management", "query": "page=Financial%20Management", "height": 1500, "full": False},
    "hr": {"title": "Human Resources", "query": "page=Human%20Resources", "height": 1500, "full": False},
    "procurement": {"title": "Procurement Management", "query": "page=Procurement%20Management", "height": 1500, "full": False},
    "reports": {"title": "Reports & Exports", "query": "page=Reports%20%26%20Exports", "height": 1600, "full": False},
    "data_management": {"title": "Data Management", "query": "page=Data%20Management", "height": 1400, "full": False},
}


def _wait_http(url: str, timeout: float = 90.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            response = requests.get(url, timeout=3)
            if response.status_code < 500:
                return True
        except Exception:
            pass
        time.sleep(0.7)
    return False


def _start_streamlit(port: int, auth: bool, db_url: str) -> subprocess.Popen:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["AUTH_ENABLED"] = "true" if auth else "false"
    env["DATABASE_URL"] = db_url
    env["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
    env.setdefault("STREAMLIT_SERVER_HEADLESS", "true")
    log_path = LOG_DIR / f"streamlit_capture_{port}.log"
    log_file = open(log_path, "w", encoding="utf-8")
    process = subprocess.Popen(
        [str(ROOT / ".venv" / "bin" / "streamlit"), "run", "app.py", "--server.headless", "true", "--server.port", str(port)],
        cwd=str(ROOT), env=env, stdout=log_file, stderr=subprocess.STDOUT, start_new_session=True,
    )
    if not _wait_http(f"http://127.0.0.1:{port}/_stcore/health", timeout=120):
        _stop_process(process)
        raise RuntimeError(f"Streamlit did not start on port {port}. See {log_path}")
    return process


def _stop_process(process: subprocess.Popen | None) -> None:
    if process is None:
        return
    try:
        os.killpg(os.getpgid(process.pid), signal.SIGTERM)
    except Exception:
        try:
            process.terminate()
        except Exception:
            pass
    try:
        process.wait(timeout=10)
    except Exception:
        pass


def _start_brave() -> subprocess.Popen | None:
    # Reuse an already-running DevTools endpoint (avoids conflicting instances).
    if _wait_http(f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=1.5):
        return None
    profile = Path.home() / ".var" / "app" / "com.brave.Browser" / "cdp-profile"
    process = subprocess.Popen(
        [
            "flatpak", "run", "com.brave.Browser", "--headless=new", "--disable-gpu", "--no-sandbox",
            "--hide-scrollbars", f"--remote-debugging-port={CDP_PORT}", "--remote-allow-origins=*",
            f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check", "about:blank",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
    )
    if not _wait_http(f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=45):
        _stop_process(process)
        raise RuntimeError("Brave did not expose its DevTools endpoint. Is Flatpak Brave installed?")
    return process


async def _close_brave() -> None:
    """Ask Brave to shut down cleanly through the browser-level DevTools endpoint."""
    try:
        version = requests.get(f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=5).json()
        ws_url = version.get("webSocketDebuggerUrl")
        if not ws_url:
            return
        async with websockets.connect(ws_url, max_size=8 * 1024 * 1024, open_timeout=8) as ws:
            await ws.send(json.dumps({"id": 1, "method": "Browser.close"}))
            try:
                await asyncio.wait_for(ws.recv(), timeout=3)
            except Exception:
                pass
    except Exception:
        pass


class CDP:
    def __init__(self, ws_url: str) -> None:
        self.ws_url = ws_url
        self.ws = None
        self._id = 0

    async def __aenter__(self) -> "CDP":
        self.ws = await websockets.connect(self.ws_url, max_size=64 * 1024 * 1024)
        return self

    async def __aexit__(self, *_exc) -> None:
        if self.ws is not None:
            await self.ws.close()

    async def send(self, method: str, params: dict | None = None) -> dict:
        self._id += 1
        message_id = self._id
        await self.ws.send(json.dumps({"id": message_id, "method": method, "params": params or {}}))
        while True:
            raw = await self.ws.recv()
            message = json.loads(raw)
            if message.get("id") == message_id:
                if "error" in message:
                    raise RuntimeError(f"{method}: {message['error']}")
                return message.get("result", {})

    async def evaluate(self, expression: str) -> object:
        result = await self.send("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
        return result.get("result", {}).get("value")


READY_JS = """(() => {
  const titleEl = document.querySelector('.page-title');
  const loginEl = document.querySelector('.login-title');
  const title = titleEl ? titleEl.textContent.trim() : (loginEl ? loginEl.textContent.trim() : '');
  const spinners = document.querySelectorAll('[data-testid="stSpinner"]').length;
  const chats = document.querySelectorAll('[data-testid="stChatMessage"]').length;
  const errors = document.querySelectorAll('[data-testid="stException"]').length;
  return JSON.stringify({title, spinners, chats, errors, state: document.readyState});
})()"""


async def _capture_tab(url: str, out_path: Path, expected_title: str, height: int, full: bool,
                       max_height: int, wait_chat: bool, extra_wait: float, timeout: float = 90.0) -> bool:
    target = requests.put(f"http://127.0.0.1:{CDP_PORT}/json/new?about:blank", timeout=10).json()
    target_id = target.get("id")
    ws_url = target.get("webSocketDebuggerUrl")
    if not ws_url:
        raise RuntimeError(f"Could not create a Brave tab: {target}")
    ok = False
    try:
        async with CDP(ws_url) as cdp:
            await cdp.send("Page.enable")
            await cdp.send("Runtime.enable")
            await cdp.send("Emulation.setDeviceMetricsOverride", {"width": 1600, "height": height, "deviceScaleFactor": 1, "mobile": False})
            await cdp.send("Page.navigate", {"url": url})

            deadline = time.time() + timeout
            last = None
            while time.time() < deadline:
                try:
                    raw = await cdp.evaluate(READY_JS)
                    last = json.loads(raw) if raw else None
                except Exception:
                    last = None
                if last:
                    title_ok = last["title"] == expected_title
                    chats_ok = (not wait_chat) or last["chats"] >= 3
                    if title_ok and chats_ok and last["spinners"] == 0:
                        break
                await asyncio.sleep(0.6)
            else:
                print(f"  warning: page not ready in time (last state: {last})")

            await asyncio.sleep(extra_wait)

            if full:
                try:
                    scroll_height = await cdp.evaluate("Math.max(document.body.scrollHeight, document.documentElement.scrollHeight)")
                    target_height = min(max(height, int(scroll_height or height)), max_height)
                    if target_height != height:
                        await cdp.send("Emulation.setDeviceMetricsOverride", {"width": 1600, "height": target_height, "deviceScaleFactor": 1, "mobile": False})
                        await asyncio.sleep(2.0)
                except Exception:
                    pass

            shot = await cdp.send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            data = base64.b64decode(shot["data"])
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(data)
            ok = True
            print(f"  saved {out_path.name} ({len(data) / 1024:.0f} KB)")
    finally:
        if target_id:
            try:
                requests.get(f"http://127.0.0.1:{CDP_PORT}/json/close/{target_id}", timeout=5)
            except Exception:
                pass
    return ok


async def _capture_all(args) -> None:
    from config.settings import settings
    from database.connection import get_engine
    from database.seed import ensure_database

    os.environ["DATABASE_URL"] = args.db_url
    with_status = ensure_database(get_engine())
    print(f"Database ready: {with_status.get('total_records', with_status.get('counts', {}))}")

    only = [item.strip() for item in args.only.split(",") if item.strip()] if args.only else None
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    brave = None
    server = None
    try:
        brave = _start_brave()
        print("Brave DevTools ready")

        # ------------------------------------------------------------- login page
        if not only or "login" in only:
            print("Capturing login.png")
            server = _start_streamlit(8503, auth=True, db_url=args.db_url)
            await _capture_tab(
                "http://127.0.0.1:8503/", OUT_DIR / "login.png", "Sign in to your workspace",
                height=1000, full=False, max_height=1000, wait_chat=False, extra_wait=3.0,
            )
            _stop_process(server)
            server = None

        # -------------------------------------------------------------- app pages
        names = [name for name in PAGE_SHOTS if (not only or name in only)]
        if names:
            server = _start_streamlit(8504, auth=False, db_url=args.db_url)
            for name in names:
                spec = PAGE_SHOTS[name]
                print(f"Capturing {name}.png")
                await _capture_tab(
                    f"http://127.0.0.1:8504/?{spec['query']}", OUT_DIR / f"{name}.png", spec["title"],
                    height=spec.get("height", 1250), full=spec.get("full", False),
                    max_height=spec.get("max_height", 2400), wait_chat=spec.get("wait_chat", False),
                    extra_wait=3.2 if name == "assistant" else 2.8,
                )
            _stop_process(server)
            server = None
    finally:
        _stop_process(server)
        if brave is not None:
            await _close_brave()
            _stop_process(brave)


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture NexusERP dashboard screenshots.")
    parser.add_argument("--only", default="", help="Comma-separated names: login,overview,assistant,sales,inventory,finance,hr,procurement,reports,data_management")
    parser.add_argument("--db-url", default=f"sqlite:///{(ROOT / 'data' / 'erp.db').as_posix()}")
    args = parser.parse_args()
    asyncio.run(_capture_all(args))


if __name__ == "__main__":
    main()
