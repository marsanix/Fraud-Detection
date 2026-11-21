"""Optional AI narrative layer backed by a Hermes Agent API server.

The risk score, risk level, indicators and recommendations are produced by the
deterministic rule engine in analyze.py and are never altered
here. Hermes (an LLM agent) only rewrites those results into a friendlier
Indonesian explanation.

Configuration (environment variables):
    HERMES_BASE_URL   e.g. http://127.0.0.1:8642/v1  (required to enable)
    HERMES_API_KEY    Bearer token (API_SERVER_KEY on the Hermes side)
    HERMES_MODEL      model name announced by the Hermes API server
    HERMES_TIMEOUT    seconds, default 25
    HERMES_NARRATIVE  set to 0/false/off to disable even when a URL is set

Hermes API server reference: OpenAI-compatible `POST /v1/chat/completions`.
Privacy: only the PII-masked message is sent, never the raw user input.
"""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request

logger = logging.getLogger("raksana_narrative")

DEFAULT_MODEL = "hermes-agent"
DEFAULT_TIMEOUT = 25.0
MAX_NARRATIVE_CHARS = 1500

_FALSY = {"0", "false", "no", "off"}

SYSTEM_PROMPT = (
    "Anda adalah asisten keamanan digital Raksana AI. Tugas Anda HANYA menyusun ulang "
    "hasil analisis deterministik menjadi penjelasan berbahasa Indonesia yang jelas, "
    "tenang, dan mudah dipahami pengguna awam.\n"
    "Aturan wajib:\n"
    "1. JANGAN mengubah, menambah, atau mengurangi skor risiko, level risiko, "
    "indikator, maupun rekomendasi yang diberikan.\n"
    "2. JANGAN mengarang fakta, nomor telepon, tautan, atau nama organisasi baru.\n"
    "3. JANGAN memanggil tool atau fungsi apa pun; cukup tulis penjelasannya.\n"
    "4. Maksimal 4 kalimat atau 90 kata. Gunakan teks biasa tanpa judul atau markdown.\n"
    "5. Sebut bahwa penilaian berasal dari mesin aturan deterministik, bukan tebakan model."
)


def _read_config() -> dict:
    """Read configuration from the environment on every call."""
    base_url = os.environ.get("HERMES_BASE_URL", "").strip()
    enabled = bool(base_url) and os.environ.get("HERMES_NARRATIVE", "1").strip().lower() not in _FALSY
    try:
        timeout = float(os.environ.get("HERMES_TIMEOUT", DEFAULT_TIMEOUT))
    except ValueError:
        timeout = DEFAULT_TIMEOUT
    return {
        "enabled": enabled,
        "base_url": base_url,
        "api_key": os.environ.get("HERMES_API_KEY", "").strip(),
        "model": os.environ.get("HERMES_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL,
        "timeout": timeout,
    }


def is_enabled() -> bool:
    """True when a Hermes API server is configured."""
    return _read_config()["enabled"]


def _chat_endpoint(base_url: str) -> str:
    """Normalize a Hermes base URL to its chat completions endpoint."""
    url = base_url.rstrip("/")
    if url.endswith("/chat/completions"):
        return url
    if url.endswith("/v1"):
        return f"{url}/chat/completions"
    return f"{url}/v1/chat/completions"


def _build_user_prompt(result: dict) -> str:
    """Serialize the deterministic result for the agent (masked text only)."""
    payload = {
        "risk_score": result.get("risk_score"),
        "risk_level": result.get("risk_level"),
        "indicators": [
            {
                "name": ind.get("name"),
                "weight": ind.get("weight"),
                "description": ind.get("description", ""),
            }
            for ind in result.get("indicators", [])
        ],
        "recommendations": result.get("recommendations", []),
        "masked_message": result.get("masked_message", ""),
    }
    return (
        "Berikut hasil analisis dari mesin deterministik (jangan diubah):\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + "\n\nTulis penjelasan singkat untuk pengguna berdasarkan data di atas."
    )


def _post_completion(cfg: dict, messages: list, include_max_tokens: bool = True) -> dict:
    """Call the Hermes OpenAI-compatible chat completions endpoint."""
    body = {
        "model": cfg["model"],
        "messages": messages,
        "temperature": 0.3,
        "stream": False,
    }
    if include_max_tokens:
        body["max_tokens"] = 350

    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if cfg["api_key"]:
        headers["Authorization"] = f"Bearer {cfg['api_key']}"

    request = urllib.request.Request(
        _chat_endpoint(cfg["base_url"]),
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=cfg["timeout"]) as response:
        return json.loads(response.read().decode("utf-8"))


def _extract_text(data: dict) -> str:
    """Pull the assistant text out of an OpenAI-compatible response."""
    choices = data.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, list):  # some gateways return content parts
        content = " ".join(
            part.get("text", "") for part in content if isinstance(part, dict)
        )
    if not isinstance(content, str):
        content = choices[0].get("text") or ""
    return content.strip()


def generate_narrative(result: dict) -> dict | None:
    """Return {"text", "engine", "model"} from Hermes, or None if unavailable.

    This function never raises: any transport/parse problem degrades to None so
    the deterministic analysis response is always returned to the user.
    """
    cfg = _read_config()
    if not cfg["enabled"]:
        return None

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": _build_user_prompt(result)},
    ]

    try:
        try:
            data = _post_completion(cfg, messages)
        except urllib.error.HTTPError as exc:
            # Older gateways may reject max_tokens; retry once with a minimal body.
            if exc.code == 400:
                data = _post_completion(cfg, messages, include_max_tokens=False)
            else:
                raise
        text = _extract_text(data)
    except urllib.error.HTTPError as exc:
        logger.warning("Hermes narrative HTTP error: %s %s", exc.code, exc.reason)
        return None
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        logger.warning("Hermes narrative unreachable: %s", exc)
        return None
    except (ValueError, json.JSONDecodeError) as exc:
        logger.warning("Hermes narrative response not parseable: %s", exc)
        return None

    if not text:
        logger.warning("Hermes narrative returned an empty response")
        return None

    if len(text) > MAX_NARRATIVE_CHARS:
        text = text[:MAX_NARRATIVE_CHARS].rstrip() + "…"

    return {
        "text": text,
        "engine": "hermes",
        "model": data.get("model") or cfg["model"],
    }
