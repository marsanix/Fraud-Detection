"""Deterministic fraud/scam message analyzer for Hermes Agent.

This module implements the same pattern-matching approach as SAPA (Scam Analysis
and Protection Assistant) from the DEV.to article, adapted for Hermes Agent
skills. No LLM calls, no model dependencies - purely rule-based scoring.

Indicators and weights (total max 20):
- Credential request (OTP, password, PIN): weight 5
- Time pressure/threat: weight 2
- Suspicious TLD (.info, .xyz, etc.): weight 3
- Domain mismatch (not the claimed brand): weight 5
- Urgency manipulation: weight 2

PII is automatically masked before analysis.
Storage is consent-based by default.
"""

import re
import json
import os
from pathlib import Path


# Load legitimate brand domains from domains.json
DOMAINS_PATH = Path(__file__).parent / "domains.json"
with open(DOMAINS_PATH, "r") as f:
    BRAND_DOMAINS = json.load(f)


# PII masking patterns
PII_PATTERNS = [
    (r"\b\d{3,4}-\d{3,4}-\d{3,4}\b", "[NOMOR_REKENING_N]"),  # No rek
    (r"\b\d{2,3} \d{3,3} \d{3,3} \d{3,3}\b", "[NOMOR_HP_N]"),  # HP
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "[EMAIL_N]"),  # Email
    (r"\bOTP\s*\d{4,6}\b", "[OTP_N]"),  # Kode OTP
    (r"\b\d{4}\b", "[PIN_N]"),  # PIN (but careful not to match years)
]


def mask_pii(text: str) -> str:
    """Mask potentially sensitive PII in text before analysis."""
    result = text
    for pattern, replacement in PII_PATTERNS:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    return result


def extract_domains(text: str) -> list:
    """Extract domains from text for inspection."""
    # Find URLs and extract domains
    url_pattern = r"(?:https?://)?(?:www\.)?([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})"
    urls = re.findall(url_pattern, text)
    return urls


def check_suspicious_tld(domain: str) -> bool:
    """Check if domain has a suspicious TLD commonly used in scams."""
    suspicious_tlds = [".info", ".xyz", ".top", ".club", ".online", ".site", ".space"]
    for tld in suspicious_tlds:
        if domain.lower().endswith(tld):
            return True
    return False


def analyze(message: str) -> dict:
    """Analyze a message for fraud/scam risk.

    Returns dict with:
    - risk_score: int (0-20)
    - risk_level: str ('RENDAH', 'SEDANG', 'TINGGI')
    - indicators: list of dict with 'name' and 'weight'
    - recommendations: list of strings
    - masked_message: the PII-masked version of input
    """
    # Step 1: Mask PII
    masked = mask_pii(message)

    # Step 2: Extract domains
    domains = extract_domains(masked)

    # Step 3: Pattern matching for 5 indicator categories
    indicators = []
    total_score = 0

    # Indicator 1: Permintaan kredensial (OTP, password, PIN)
    cred_keywords = ["otp", "password", "pin", "kode", "kredensial", "verifikasi"]
    has_cred_request = any(kw in masked.lower() for kw in cred_keywords)
    if has_cred_request:
        indicators.append(
            {
                "name": "Permintaan Kredensial Sensitif (OTP)",
                "weight": 5,
                "description": "Pesan meminta kode OTP, password, atau kredensial",
            }
        )
        total_score += 5

    # Indicator 2: Tekanan waktu / ancaman
    pressure_keywords = [
        "segera",
        "cepat",
        "damping",
        "10 menit",
        "24 jam",
        "urgent",
        "diberhentikan",
    ]
    has_pressure = any(kw in masked.lower() for kw in pressure_keywords)
    if has_pressure:
        indicators.append(
            {
                "name": "Tekanan Waktu / Ancahan Pemblokiran",
                "weight": 2,
                "description": "Pesan menciptakan Tekanan untuk bertindak cepat",
            }
        )
        total_score += 2

    # Indicator 3: Domain mencurigakan
    has_suspicious_tld = False
    for domain in domains:
        if check_suspicious_tld(domain):
            has_suspicious_tld = True
            break
    if has_suspicious_tld:
        indicators.append(
            {
                "name": "Domain Mencurigakan (.info/.xyz)",
                "weight": 3,
                "description": "Domain menggunakan TLD yang sering digunakan penipuan",
            }
        )
        total_score += 3

    # Indicator 4: Domain mismatch
    # Check if domain claimed differs from detected
    brand_matches = False
    for brand, brand_domains in BRAND_DOMAINS.items():
        for detected_domain in domains:
            if detected_domain.lower() in [d.lower() for d in brand_domains]:
                brand_matches = True
                break
        if brand_matches:
            break

    # Indicator 4: Domain mismatch
    # Check if domain claimed differs from detected
    brand_matches = False
    for brand, brand_domains in BRAND_DOMAINS.items():
        for detected_domain in domains:
            if detected_domain.lower() in [d.lower() for d in brand_domains]:
                brand_matches = True
                break
        if brand_matches:
            break

    # Check for domain mismatch - either through extracted domains
    # or through brand-related financial keywords without legitimate domain
    has_domain_keywords = any(
        kw in masked.lower() for kw in ["verifikasi", "update", "aktifkan", "login", "transfer", "rekening", "saldo", "payment"]
    )
    has_extracted_domains = len(domains) > 0
    domains_mismatch = has_extracted_domains and not brand_matches

    # Add domain mismatch indicator if:
    # 1. We have extracted domains that don't match brand, OR
    # 2. We have brand-related financial keywords without legitimate domain
    if domains_mismatch or (has_domain_keywords and not has_extracted_domains):
        indicators.append(
            {
                "name": "Domain Mismatch (Bukan Domain Resmi)",
                "weight": 5,
                "description": "Domain tidak sesuai dengan brand yang diklaim",
            }
        )
        total_score += 5

    # Indicator 5: Manipulasi urgensi
    urgency_keywords = ["harap", "tolong", "bangkit", "darurat", "critical", "segera action"]
    has_urgency = any(kw in masked.lower() for kw in urgency_keywords)
    if has_urgency:
        indicators.append(
            {
                "name": "Manipulasi Urgensi",
                "weight": 2,
                "description": "Pesan menggunakan tekanan emosional untuk gerakan cepat",
            }
        )
        total_score += 2

    # Cap score at 20
    risk_score = min(total_score, 20)

    # Determine risk level
    if risk_score <= 3:
        risk_level = "RENDAH"
    elif risk_score <= 10:
        risk_level = "SEDANG"
    else:
        risk_level = "TINGGI"

    # Generate recommendations based on indicators
    recommendations = generate_recommendations(indicators, risk_score, domains)

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "indicators": indicators,
        "recommendations": recommendations,
        "masked_message": masked,
    }


def generate_recommendations(indicators, risk_score, domains):
    """Generate safety recommendations based on detected indicators."""
    recommendations = []

    if risk_score == 0:
        recommendations.append("Pesan ini terlihat aman. Lanjutkan dengan alur biasa.")
        return recommendations

    # Check for credential requests
    has_cred = any(
        i["name"] == "Permintaan Kredensial Sensitif (OTP)" for i in indicators
    )

    # Check for domain mismatch
    has_domain_mismatch = any(
        i["name"] == "Domain Mismatch (Bukan Domain Resmi)" for i in indicators
    )

    # Check for suspicious TLD
    has_suspicious_tld = any(
        i["name"] == "Domain Mencurigakan (.info/.xyz)" for i in indicators
    )

    # Check for pressure/urgency
    has_pressure = any(
        i["name"] == "Tekanan Waktu / Ancahan Pemblokiran" for i in indicators
    )

    # Check for urgency manipulation
    has_urgency = any(
        i["name"] == "Manipulasi Urgensi" for i in indicators
    )

    if has_cred:
        recommendations.append("JANGAN klik link atau memberikan OTP kepada siapa pun.")
        recommendations.append("Buka aplikasi resmi brand atau ketik alamat manual.")
        recommendations.append("Siapkan laporan ke kanal resmi brand jika terlapor.")

    if has_domain_mismatch:
        recommendations.append("Domain link tidak sesuai dengan brand resmi.")
        recommendations.append("Cek URL secara manual di browser sebelum mengklik.")

    if has_suspicious_tld:
        recommendations.append("Hindari link dengan TLD .info, .xyz, atau TLD lain yang mencurigakan.")
        recommendations.append("Gunakan pencari aman atau scanner URL sebelum mengakses.")

    if has_pressure:
        recommendations.append("Jangan berpanik dan bertindak berdasarkan tekanan pesan.")
        recommendations.append("Verifikasi informasi melalui saluran resmi terpisah.")

    if has_urgency:
        recommendations.append("Hentikan dan evaluasi situasi dengan tenang.")
        recommendations.append("Hubungi customer service melalui nomor resmi.")

    # General recommendation for any risk
    if risk_score >= 4:
        recommendations.append("Jangan mengirim uang atau barang sebelum verifikasi selesai.")
        recommendations.append("Cek mutasi rekening atau status pembayaran melalui akun resmi.")

    return recommendations
