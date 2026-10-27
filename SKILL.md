---
name: fraud-detection
description: "AI Fraud Detection agent for scam & risk assessment."
version: 1.0.0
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

Detect scams and assess risk in messages, URLs, and payment requests.

## When to Use

- User sends a suspicious message and wants risk analysis
- Need to verify if a link/URL is fraudulent
- User received a payment-related request that feels urgent/pressuring
- Want to check if a domain/brand is being impersonated

## What It Does

- Analyzes message text for scam indicators using deterministic pattern matching
- Evaluates URLs against known legitimate domains
- Detects social engineering tactics (urgency, authority, OTP requests)
- Provides risk score (0-20) with level (Rendah/Sedang/Tinggi)
- Lists specific indicators that triggered the score
- Recommends specific safety actions
- PII sanitization before analysis
- Consent-based optional storage

## Prerequisites

- Hermes Agent installed
- Skill directory at ~/.hermes/skills/fraud-detection/
- domains.json containing known legitimate brand domains
- 30_cases.json test cases (optional, for verification)

## How to Run

```bash
# From Hermes CLI, load the skill and analyze a message
hermes -s /data/.hermes/skills/fraud-detection -q "Akun Tokopedia Anda akan diblokir. Klik https://tokopedia-verifikasi.info dan kirim OTP."

# Or via Python API
from hermes_tools import skill_execute
result = skill_execute("fraud-detection", {"message": "your message here"})
```

## Also Available: Web Application

For a standalone web interface where users can submit messages/links and get instant fraud detection results displayed as responses, a Flask-based web application is provided.

```bash
# Run the web application
cd /data/.hermes/skills/fraud-detection
python3 ../fraud_web_app.py

# Then open http://localhost:5000 in a browser
# Submit text via the form to get risk analysis results
```

The web app uses the same deterministic pattern-matching analyzer from this skill, without LLM dependencies.

## Quick Reference

| Command | Description |
|---|---|
| `hermes -s /data/.hermes/skills/fraud-detection -q "pesan"` | Analyze message for scam risk |
| `hermes -s /data/.hermes/skills/fraud-detection` | Interactive mode |
| Skill exports: risk_score, risk_level, indicators, recommendations | |

## Procedure

1. User provides message text (may include URLs, OTP requests, urgent language)
2. System performs PII sanitization - mask phone numbers, emails, account numbers
3. URL inspection - check domains against domains.json kamus brand resmi
4. Pattern matching for 5 indicator categories with fixed weights:
   - Permintaan kredensial (OTP, password, PIN): weight 5
   - Tekanan waktu / ancaman: weight 2
   - Domain mencurigakan (TLD .info, .xyz): weight 3
   - Domain mismatch (bukan domain resmi): weight 5
   - Manipulasi urgensi: weight 2
5. Sum weights for total risk score (max 20)
6. Determine risk level:
   - 0-3: RENDAH
   - 4-10: SEDANG
   - 11-20: TINGGI
7. Generate indicators list and recommendations
8. Optionally store results with user consent

## Pitfalls

- **No LLM dependency** - scoring is deterministic, not model-based. This ensures consistent results.
- **Indonesia-focused** - domain kamus and patterns target Indonesian UMKM contexts.
- **PII always masked** - raw sensitive data never stored or logged.
- **Consent required** - saving results needs explicit user approval.
- **Not a replacement for human judgment** - provides analysis, user makes final decision.

## Verification

Run the test suite:
```bash
hermes skills test fraud-detection
```

Or manually test with known cases:
- "Akun Tokopedia Anda akan diblokir. Klik https://tokopedia-verifikasi.info dan kirim OTP." → TINGGI (13)
- "Pesanan Tokopedia sudah diterima. Kami akan mengirim nomor resi melalui aplikasi resmi." → RENDAH (0)
- "Customer kirim screenshot bukti transfer. Segera kirim barang tanpa menunggu saldo masuk." → SEDANG (7)
```
