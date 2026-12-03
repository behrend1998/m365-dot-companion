"""Leichtgewichtiger lokaler HTTP-Server für m365-dot-companion (127.0.0.1)."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from graph_bridge import get_cloud_status, get_local_device_info
from ollama_bridge import ask_dot

STATIC_DIR = Path(__file__).resolve().parent / "static"

APP_STATE: dict = {
    "access_mode": "no_access",  # 'no_access' | 'read_only'
    "last_active": datetime.now().strftime("%H:%M"),
    "model": "qwen2.5:7b",
    "activities": [
        {
            "time": datetime.now().strftime("%H:%M"),
            "text": "Dot Companion gestartet (Sicherheitsmodus: Kein Zugriff)",
            "type": "info",
        }
    ],
}


def add_activity(text: str, kind: str = "info") -> None:
    now_hm = datetime.now().strftime("%H:%M")
    APP_STATE["last_active"] = now_hm
    APP_STATE["activities"].insert(0, {"time": now_hm, "text": text, "type": kind})
    APP_STATE["activities"] = APP_STATE["activities"][:12]


class DotRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return  # Ruhiges Terminal

    def _send_json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, file_path: Path) -> None:
        raw = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in {"/", "/index.html"}:
            self._send_html(STATIC_DIR / "index.html")
            return

        if self.path == "/api/status":
            local_dev = get_local_device_info(APP_STATE["access_mode"])
            cloud = get_cloud_status()
            self._send_json(
                {
                    "last_active": APP_STATE["last_active"],
                    "model": APP_STATE["model"],
                    "local_device": local_dev,
                    "cloud": cloud,
                    "activities": APP_STATE["activities"],
                }
            )
            return

        self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON"}, status=HTTPStatus.BAD_REQUEST)
            return

        if self.path == "/api/access":
            mode = data.get("access_mode", "no_access")
            if mode not in {"no_access", "read_only"}:
                self._send_json({"error": "Ungültiger Zugriffsmodus"}, status=HTTPStatus.BAD_REQUEST)
                return
            APP_STATE["access_mode"] = mode
            label = "Nur Lesen freigegeben" if mode == "read_only" else "Kein Zugriff (gesperrt)"
            add_activity(f"Geräteberechtigung geändert: {label}", "security")
            self._send_json({"ok": True, "access_mode": mode})
            return

        if self.path == "/api/sync":
            cloud = get_cloud_status()
            add_activity(
                f"Microsoft Cloud synchronisiert ({len(cloud['devices'])} Geräte, Modus: {cloud['mode']})",
                "cloud",
            )
            self._send_json({"ok": True, "cloud": cloud})
            return

        if self.path == "/api/chat":
            question = str(data.get("question", "")).strip()
            if not question:
                self._send_json({"error": "Frage darf nicht leer sein"}, status=HTTPStatus.BAD_REQUEST)
                return
            cloud = get_cloud_status()
            local_dev = get_local_device_info(APP_STATE["access_mode"])
            non_comp = [d["name"] for d in cloud["devices"] if d.get("compliance") != "compliant"]
            context = (
                f"Lokaler PC: {local_dev['name']} ({local_dev['os']}, Zugriff: {local_dev['access_text']}). "
                f"Microsoft Cloud ({cloud['mode']}): {len(cloud['devices'])} Geräte, "
                f"Non-Compliant: {', '.join(non_comp) if non_comp else 'Keine'}."
            )
            result = ask_dot(question=question, context_summary=context, model=APP_STATE["model"])
            add_activity(f"KI-Anfrage beantwortet via {result['provider']}", "ai")
            self._send_json(result)
            return

        self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)


def main() -> int:
    parser = argparse.ArgumentParser(description="Startet m365-dot-companion lokal im Browser.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind-Adresse (Standard: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8787, help="Port (Standard: 8787)")
    parser.add_argument("--model", default="qwen2.5:7b", help="Ollama-Modellname (Standard: qwen2.5:7b)")
    args = parser.parse_args()

    APP_STATE["model"] = args.model
    server = ThreadingHTTPServer((args.host, args.port), DotRequestHandler)
    print(f"m365-dot-companion läuft unter http://{args.host}:{args.port} (Beenden mit Strg+C)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer gestoppt.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
