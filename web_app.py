"""Standalone web interface for the fraud-detection analyzer.

Stdlib only (no Flask, no network dependencies). Serves
references/web-application.html and exposes POST /analyze which calls the same
deterministic analyzer as the CLI, so results are identical.

Usage:
    cd ~/fraud-detection
    python3 web_app.py [--port 5000] [--host 127.0.0.1]
"""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from analyze import analyze

BASE_DIR = Path(__file__).resolve().parent
HTML_PATH = BASE_DIR / "references" / "web-application.html"
MAX_BODY_BYTES = 64 * 1024


class Handler(BaseHTTPRequestHandler):
    server_version = "FraudDetection/1.0"

    def log_message(self, fmt, *args):
        print("[web] " + (fmt % args))

    def _send(self, status, body, content_type="application/json"):
        payload = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            if not HTML_PATH.exists():
                self._send(500, json.dumps({"success": False, "error": "HTML UI tidak ditemukan"}))
                return
            self._send(200, HTML_PATH.read_bytes(), "text/html")
        elif self.path == "/health":
            self._send(200, json.dumps({"success": True, "status": "ok"}))
        else:
            self._send(404, json.dumps({"success": False, "error": "Not found"}))

    def do_POST(self):
        if self.path != "/analyze":
            self._send(404, json.dumps({"success": False, "error": "Not found"}))
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY_BYTES:
            self._send(400, json.dumps({"success": False, "error": "Body tidak valid"}))
            return
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            message = (data.get("message") or "").strip()
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send(400, json.dumps({"success": False, "error": "JSON tidak valid"}))
            return
        if not message:
            self._send(400, json.dumps({"success": False, "error": "Pesan kosong"}))
            return

        result = analyze(message)
        self._send(
            200,
            json.dumps(
                {
                    "success": True,
                    "risk_score": result["risk_score"],
                    "risk_level": result["risk_level"],
                    "indicators": result["indicators"],
                    "recommendations": result["recommendations"],
                    "masked_message": result["masked_message"],
                },
                ensure_ascii=False,
            ),
        )


def main():
    parser = argparse.ArgumentParser(description="Fraud detection web UI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Fraud Detection web UI: http://{args.host}:{args.port}")
    print("Tekan Ctrl+C untuk berhenti.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBerhenti.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
