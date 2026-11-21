#!/usr/bin/env python3
"""Tests for the optional Hermes Agent narrative layer.

Uses a local fake OpenAI-compatible server, so no real Hermes instance or API
key is needed. Run with:  python test_narrative.py
"""

import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from analyze import analyze  # noqa: E402

import narrative  # noqa: E402

RAW_MESSAGE = (
    "Akun BCA Anda diblokir. Klik https://bca-verifikasi.com dan kirim OTP 123456 segera!"
)
FAKE_NARRATIVE = (
    "Pesan ini mengandung permintaan OTP dan tautan yang bukan domain resmi BCA. "
    "Mesin aturan deterministik memberi skor 12 dari 20 (TINGGI), jadi jangan klik "
    "tautan atau membagikan kode OTP Anda."
)

captured = {}


class FakeHermesHandler(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        captured.update({
            "path": self.path,
            "authorization": self.headers.get("Authorization"),
            "body": body,
        })
        payload = {
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "model": "hermes-agent-test",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": FAKE_NARRATIVE},
                "finish_reason": "stop",
            }],
        }
        data = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def start_fake_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeHermesHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def set_hermes_env(base_url, api_key="test-key", model="hermes-agent"):
    os.environ["HERMES_BASE_URL"] = base_url
    os.environ["HERMES_API_KEY"] = api_key
    os.environ["HERMES_MODEL"] = model
    os.environ["HERMES_TIMEOUT"] = "5"
    os.environ.pop("HERMES_NARRATIVE", None)


def clear_hermes_env():
    for key in ("HERMES_BASE_URL", "HERMES_API_KEY", "HERMES_MODEL", "HERMES_TIMEOUT"):
        os.environ.pop(key, None)
    os.environ.pop("HERMES_NARRATIVE", None)


def check(name, condition, detail=""):
    if condition:
        print(f"  PASS  {name}")
        return True
    print(f"  FAIL  {name} {detail}")
    return False


def main():
    failures = 0
    result = analyze(RAW_MESSAGE)
    server = start_fake_server()
    base_url = f"http://127.0.0.1:{server.server_address[1]}/v1"

    try:
        print("[1] Narrative layer calls Hermes chat completions")
        set_hermes_env(base_url)
        ai = narrative.generate_narrative(result)
        failures += not check("returns generated text", ai and ai["text"] == FAKE_NARRATIVE)
        failures += not check("engine is hermes", ai and ai["engine"] == "hermes")
        failures += not check("path is /v1/chat/completions", captured.get("path") == "/v1/chat/completions", captured.get("path"))
        failures += not check("bearer token sent", captured.get("authorization") == "Bearer test-key", captured.get("authorization"))
        failures += not check("model forwarded", captured.get("body", {}).get("model") == "hermes-agent")
        failures += not check("stream disabled", captured.get("body", {}).get("stream") is False)

        user_prompt = captured.get("body", {}).get("messages", [{}, {}])[1].get("content", "")
        failures += not check(
            "prompt carries deterministic score",
            f'"risk_score": {result["risk_score"]}' in user_prompt,
            user_prompt[:300],
        )
        failures += not check("prompt uses masked message", "[OTP_N]" in user_prompt)
        failures += not check("raw OTP never sent to LLM", "123456" not in user_prompt)

        print("[2] Flask endpoint returns score + AI narrative")
        from app import app
        client = app.test_client()
        response = client.post("/api/analyze", json={"message": RAW_MESSAGE})
        payload = response.get_json()
        failures += not check("HTTP 200", response.status_code == 200, response.status_code)
        failures += not check("narrative present", payload.get("narrative") == FAKE_NARRATIVE, payload.get("narrative"))
        failures += not check("narrative engine reported", payload.get("narrative_engine") == "hermes")
        failures += not check("deterministic score unchanged", payload.get("risk_score") == result["risk_score"], payload.get("risk_score"))
        failures += not check("deterministic level unchanged", payload.get("risk_level") == result["risk_level"])
        failures += not check("indicators still deterministic", payload.get("indicators") == result["indicators"])

        print("[3] Hermes disabled -> no narrative, analysis still works")
        clear_hermes_env()
        failures += not check("layer disabled", narrative.is_enabled() is False)
        response = client.post("/api/analyze", json={"message": RAW_MESSAGE})
        payload = response.get_json()
        failures += not check("HTTP 200", response.status_code == 200)
        failures += not check("narrative is null", payload.get("narrative") is None)
        failures += not check("score still returned", payload.get("risk_score") == result["risk_score"])
        health = client.get("/api/health").get_json()
        failures += not check("health reports disabled", health.get("hermes_narrative") is False)

        print("[4] Hermes unreachable -> graceful fallback")
        set_hermes_env("http://127.0.0.1:1/v1")
        failures += not check("returns None", narrative.generate_narrative(result) is None)
        response = client.post("/api/analyze", json={"message": RAW_MESSAGE})
        payload = response.get_json()
        failures += not check("HTTP 200", response.status_code == 200)
        failures += not check("narrative is null", payload.get("narrative") is None)
        failures += not check("score still returned", payload.get("risk_score") == result["risk_score"])
    finally:
        server.shutdown()
        server.server_close()
        clear_hermes_env()

    print()
    if failures:
        print(f"RESULT: {failures} check(s) FAILED")
        return 1
    print("RESULT: ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
