# -*- coding: utf-8 -*-
"""
COMPAS-AI - پنل محلی برای اجرای اسکریپت‌های اتوماسیون

اجرا:
    python panel.py

سپس مرورگر خودکار روی http://127.0.0.1:8765 باز می‌شود.
این سرور فقط روی همین کامپیوتر (127.0.0.1) گوش می‌دهد و از اینترنت قابل دسترسی نیست.
"""

import json
import os
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

BASE_DIR = Path(__file__).parent.resolve()
AUTOMATION_DIR = BASE_DIR / "automation"
ENV_FILE = AUTOMATION_DIR / ".env"
PORT = 8765

SCRIPTS = {
    "razi": {
        "label": "اتوماسیون رازی",
        "file": "razi_ai_automation.py",
        "desc": "جستجو و اولویت‌بندی دارو در پنل رازی (Playwright)",
    },
    "darupakhsh": {
        "label": "ورود خودکار داروپخش",
        "file": "darupakhsh_login.py",
        "desc": "ورود خودکار به پنل داروپخش (Playwright)",
    },
    "google": {
        "label": "اتوماسیون گوگل",
        "file": "google_automation.py",
        "desc": "باز کردن گوگل‌درایو یا جیمیل در کروم (Selenium)",
    },
    "darupakhsh_manual": {
        "label": "داروپخش (ورود دستی)",
        "file": "darupakhsh_win7.py",
        "desc": "باز کردن مرورگر برای ورود دستی (Selenium)",
    },
    "razi_manual": {
        "label": "رازی (ورود دستی)",
        "file": "pharmacy_automation.py",
        "desc": "باز کردن مرورگر برای ورود دستی به رازی (Selenium)",
    },
}

ENV_KEYS = ["RAZI_USER", "RAZI_PASS", "DARUPAKHSH_USER", "DARUPAKHSH_PASS"]

lock = threading.Lock()
state = {"busy": False, "key": None, "proc": None, "lines": [], "started": 0.0}


def _append(line: str) -> None:
    with lock:
        state["lines"].append(line)
        if len(state["lines"]) > 3000:
            state["lines"] = state["lines"][-3000:]


def _reader(proc: subprocess.Popen) -> None:
    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            _append(line.rstrip("\r\n"))
        proc.wait()
        _append(f"[پایان اجرا - کد {proc.returncode}]")
    finally:
        with lock:
            if state["proc"] is proc:
                state["busy"] = False
                state["key"] = None
                state["proc"] = None


def _base_env() -> dict:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def _creation_flags() -> int:
    if os.name == "nt":
        return getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    return 0


def start_script(key: str):
    if key not in SCRIPTS:
        return False, "اسکریپت نامعتبر است."
    with lock:
        if state["busy"]:
            return False, "یک برنامه دیگر در حال اجراست. اول آن را متوقف کنید."
        info = SCRIPTS[key]
        script_path = AUTOMATION_DIR / info["file"]
        if not script_path.is_file():
            return False, "فایل اسکریپت پیدا نشد."
        state.update(busy=True, key=key, lines=[], started=time.time())
        proc = subprocess.Popen(
            [sys.executable, "-u", str(script_path)],
            cwd=str(AUTOMATION_DIR),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=_base_env(),
            creationflags=_creation_flags(),
        )
        state["proc"] = proc
    threading.Thread(target=_reader, args=(proc,), daemon=True).start()
    return True, "برنامه شروع شد."


def start_install():
    with lock:
        if state["busy"]:
            return False, "یک برنامه دیگر در حال اجراست. اول آن را متوقف کنید."
        state.update(busy=True, key="install", lines=[], started=time.time())

    def worker():
        commands = [
            [sys.executable, "-m", "pip", "install", "-r", str(BASE_DIR / "requirements.txt")],
            [sys.executable, "-m", "playwright", "install", "chromium"],
        ]
        try:
            for cmd in commands:
                _append("$ " + " ".join(cmd))
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(BASE_DIR),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=_base_env(),
                    creationflags=_creation_flags(),
                )
                with lock:
                    state["proc"] = proc
                _reader(proc)
            _append("[نصب پیش‌نیازها تمام شد.]")
        except Exception as e:
            _append(f"[خطا در نصب: {e}]")
        finally:
            with lock:
                state["busy"] = False
                state["key"] = None
                state["proc"] = None

    threading.Thread(target=worker, daemon=True).start()
    return True, "نصب پیش‌نیازها شروع شد."


def send_input(text: str):
    with lock:
        proc = state["proc"]
        busy = state["busy"]
    if not busy or not proc or proc.poll() is not None or not proc.stdin:
        return False, "برنامه‌ای در حال اجرا نیست."
    try:
        proc.stdin.write(text + "\n")
        proc.stdin.flush()
        return True, "ارسال شد."
    except Exception as e:
        return False, f"خطا در ارسال: {e}"


def stop_script():
    with lock:
        proc = state["proc"]
        busy = state["busy"]
    if not busy or not proc or proc.poll() is not None:
        return False, "برنامه‌ای در حال اجرا نیست."
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
            )
        else:
            proc.terminate()
        return True, "درخواست توقف ارسال شد."
    except Exception as e:
        return False, f"خطا در توقف: {e}"


def read_env() -> dict:
    values = {key: "" for key in ENV_KEYS}
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            k = k.strip()
            if k in values:
                values[k] = v.strip()
    return values


def write_env(values: dict) -> None:
    lines = []
    for key in ENV_KEYS:
        value = str(values.get(key, "")).replace("\n", "").replace("\r", "")
        lines.append(f"{key}={value}")
    AUTOMATION_DIR.mkdir(exist_ok=True)
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


PANEL_HTML = (BASE_DIR / "panel_ui.html").read_text(encoding="utf-8")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def _send(self, code: int, body: bytes, content_type: str = "application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, code: int = 200):
        self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 100000:
                return {}
            if "application/json" not in self.headers.get("Content-Type", ""):
                return {}
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def do_GET(self):
        parsed = urlparse(self.path)
        route = parsed.path

        if route == "/":
            self._send(200, PANEL_HTML.encode("utf-8"), "text/html; charset=utf-8")
            return

        if route == "/api/scripts":
            self._json({k: {"label": v["label"], "desc": v["desc"]} for k, v in SCRIPTS.items()})
            return

        if route == "/api/env":
            self._json({"values": read_env()})
            return

        if route == "/api/state":
            qs = parse_qs(parsed.query)
            try:
                since = int(qs.get("since", ["0"])[0])
            except ValueError:
                since = 0
            with lock:
                lines = state["lines"][since:]
                total = len(state["lines"])
                busy = state["busy"]
                key = state["key"]
            label = SCRIPTS.get(key, {}).get("label", "نصب پیش‌نیازها" if key == "install" else "")
            self._json({"busy": busy, "key": key, "label": label, "lines": lines, "total": total})
            return

        self._send(404, b"not found", "text/plain; charset=utf-8")

    def do_POST(self):
        parsed = urlparse(self.path)
        route = parsed.path
        data = self._read_json()

        if route == "/api/run":
            ok, message = start_script(str(data.get("key", "")))
            self._json({"ok": ok, "message": message})
            return

        if route == "/api/install":
            ok, message = start_install()
            self._json({"ok": ok, "message": message})
            return

        if route == "/api/input":
            ok, message = send_input(str(data.get("text", "")))
            self._json({"ok": ok, "message": message})
            return

        if route == "/api/stop":
            ok, message = stop_script()
            self._json({"ok": ok, "message": message})
            return

        if route == "/api/env":
            values = data.get("values", {})
            if not isinstance(values, dict):
                self._json({"ok": False, "message": "داده نامعتبر است."}, 400)
                return
            try:
                write_env(values)
                self._json({"ok": True, "message": "ذخیره شد."})
            except Exception as e:
                self._json({"ok": False, "message": str(e)}, 500)
            return

        self._send(404, b"not found", "text/plain; charset=utf-8")


def main():
    port = PORT
    server = None
    for candidate in range(PORT, PORT + 10):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", candidate), Handler)
            port = candidate
            break
        except OSError:
            continue
    if server is None:
        print("هیچ پورت آزادی پیدا نشد.")
        sys.exit(1)

    url = f"http://127.0.0.1:{port}/"
    print(f"پنل COMPAS-AI روی {url} آماده است. برای بستن Ctrl+C بزنید.")
    threading.Thread(target=lambda: (time.sleep(1), webbrowser.open(url)), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nپنل بسته شد.")
    finally:
        stop_script()
        server.server_close()


if __name__ == "__main__":
    main()
