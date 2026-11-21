---
name: fraud-detection
description: "AI Fraud Detection agent for scam & risk assessment."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [fraud, scam, risk, security, detection, umkm, indonesia]
    related_skills: [hermes-agent]
    config:
      - risk_score_threshold
---
# Fraud Detection Skill

Detect scams and assess risk in messages, URLs, and payment requests using deterministic
pattern matching - no LLM calls, so the same input always yields the same score. Tuned for
Indonesian UMKM contexts; it reports indicators and recommendations, it does not block anything
on its own and never replaces human judgement. The optional `narrative.py` layer uses Hermes only
to rephrase results; it never changes the score.

## Layout

This `SKILL.md` is the Hermes manifest. Every script, data file, and doc lives in one project
directory outside the skills tree:

- Project root: `/opt/data/fraud-detection` (user home directory of the `hermes` account; this is
  `$HOME` per `/etc/passwd`)
- `/data/.hermes/skills/fraud-detection/SKILL.md` is a symlink to the project's `SKILL.md`, so the
  skill loads normally while the manifest stays editable in the project.
- Note: the shell's `$HOME` is overridden to `/data/.hermes/home` by Hermes, so `~/fraud-detection`
  does NOT resolve here - always use the absolute path.

| File | Purpose |
|---|---|
| `analyze.py` | Analyzer: `analyze(message) -> dict` (score, level, indicators, recommendations, masked_message) |
| `domains.json` | Dictionary of legitimate brand domains |
| `web_app.py` | Standalone web UI (stdlib `http.server`): serves `references/web-application.html` + `POST /analyze` |
| `app.py`, `templates/`, `static/`, `narrative.py` | Flask UI + REST API for the public deployment (`/api/analyze`, `/api/health`, `/api/brands`) |
| `references/web-application.html` | Dark-theme browser UI |
| `30_cases.json`, `test_all.py`, `test_case1.py`, `test_run.py` | Sample cases and verification |
| `laporan_proyek.md`, `README.md` | Project report and quick start |

## When to Use

- User sends a suspicious message and wants risk analysis
- Need to verify whether a link/URL is fraudulent
- User received a payment-related request that feels urgent/pressuring
- Want to check if a domain/brand is being impersonated

## Prerequisites

- Hermes Agent installed
- Project directory at `/opt/data/fraud-detection` (all files, no external deps beyond Python 3 stdlib)
- `domains.json` next to `analyze.py` (loaded at import time)

## How to Run

Always run from the project directory (or add it to `sys.path`), because `analyze.py` loads
`domains.json` from its own folder:

```bash
cd /opt/data/fraud-detection

# Analyze one message
python3 -c "from analyze import analyze; import json; print(json.dumps(analyze('Akun Tokopedia Anda akan diblokir. Klik https://tokopedia-verifikasi.info dan kirim OTP.'), ensure_ascii=False, indent=2))"

# Web UI (stdlib server, no Flask needed)
python3 web_app.py --port 5000
# open http://127.0.0.1:5000
```

Through Hermes:

```bash
hermes -s /data/.hermes/skills/fraud-detection -q "Akun Tokopedia Anda akan diblokir. Klik https://tokopedia-verifikasi.info dan kirim OTP."
```

## Quick Reference

| Command | Description |
|---|---|
| `cd /opt/data/fraud-detection && python3 test_all.py` | Verification suite (30 cases, verifies level and score range) |
| `cd /opt/data/fraud-detection && python3 web_app.py --port 5000` | Web UI at http://127.0.0.1:5000 |
| `curl -X POST http://127.0.0.1:5000/analyze -H 'Content-Type: application/json' -d '{"message":"kirim OTP ke https://bank-verifikasi.xyz"}'` | JSON API |
| `hermes -s /data/.hermes/skills/fraud-detection -q "pesan"` | Analyze via Hermes |
| Skill output keys: `risk_score`, `risk_level`, `indicators`, `recommendations`, `masked_message` | |

## Procedure

1. User provides message text (may include URLs, OTP requests, urgent language)
2. PII sanitization - mask phone numbers, emails, account numbers, OTP codes, PINs
3. URL inspection - extract domains and compare against `domains.json`
4. Pattern matching across 5 indicator categories with fixed weights:
   - Permintaan kredensial (OTP, password, PIN): weight 5
   - Tekanan waktu / ancaman: weight 2
   - Domain mencurigakan (TLD `.info`, `.xyz`, `.top`, ...): weight 3
   - Domain mismatch (bukan domain resmi): weight 5
   - Manipulasi urgensi: weight 2
5. Sum weights, capped at 20
6. Risk level: 0-3 RENDAH, 4-10 SEDANG, 11-20 TINGGI
7. Return indicators + recommendations; optionally store results only with explicit consent

## Pitfalls

- **No LLM dependency** - scoring is deterministic; changing weights changes every past result, so update `test_all.py` in the same edit.
- **Run from the project dir** - `analyze.py` reads `domains.json` relative to `__file__`; a stray copy elsewhere breaks imports.
- **Indonesia-focused** - domain dictionary and keyword lists target Indonesian UMKM phrasing.
- **PII always masked** - `masked_message` is what gets analysed and logged; raw sensitive data is never stored.
- **Consent required** - saving results needs explicit user approval.
- **Not a replacement for human judgement** - it reports indicators, the user decides.
- **Manifest is a symlink by design** - `/data/.hermes/skills/fraud-detection/SKILL.md` points at `/opt/data/fraud-detection/SKILL.md`. Edit the project file (or use `skill_manage(action='patch')`, which follows the link); never replace the link with a copy, the two manifests drift. To relocate again, keep the skills dir real and repoint the link - see the `hermes-skill-project-layout` skill.
- **Web UI binding** - `web_app.py` listens on `127.0.0.1` by default; use `--host 0.0.0.0` only on a trusted network.

## Verification

```bash
cd /opt/data/fraud-detection && python3 test_all.py
```

Expected (`exit 0`):

- "Akun Tokopedia Anda akan diblokir. Klik https://tokopedia-verifikasi.info dan kirim OTP." -> TINGGI (13)
- "Pesanan Tokopedia sudah diterima. Kami akan mengirim nomor resi melalui aplikasi resmi." -> RENDAH (0)
- "Customer kirim screenshot bukti transfer. Segera kirim barang tanpa menunggu saldo masuk." -> SEDANG (7)
