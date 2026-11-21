"""Comprehensive Automated Test Suite for Raksana AI Fraud Detection Engine.

Validates the full dataset of 30 real-world fraud cases in Indonesia
(phishing perbankan, kurir/APK, undian/e-commerce, loker like & share,
bukti transfer palsu, pinjol, dan pesan normal/kontrol).
"""

import os
import sys
import json
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Add fraud-detection to path
CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from analyze import analyze, mask_pii


def run_all_tests():
    cases_path = CURRENT_DIR / "30_cases.json"
    if not cases_path.exists():
        print(f"Error: {cases_path} not found.")
        sys.exit(1)

    with open(cases_path, "r", encoding="utf-8") as f:
        cases = json.load(f)

    total_cases = len(cases)
    passed_count = 0

    print("=" * 80)
    print(f"RAKSANA AI - DETERMINISTIC EVALUATION SUITE ({total_cases} CASES)")
    print("=" * 80)
    print(f"{'ID':<4} | {'Kategori':<22} | {'Expected':<8} | {'Hasil':<8} | {'Skor':<5} | {'Status':<6}")
    print("-" * 80)

    for case in cases:
        case_id = case["id"]
        category = case.get("category", "General")
        message = case["message"]
        expected_level = case["expected_level"]
        expected_min = case.get("expected_score_min", 0)
        expected_max = case.get("expected_score_max", 20)

        result = analyze(message)
        actual_level = result["risk_level"]
        actual_score = result["risk_score"]

        # Verification check
        level_match = (actual_level == expected_level)
        score_in_range = (expected_min <= actual_score <= expected_max)
        passed = level_match and score_in_range

        status_str = "PASS ✓" if passed else "FAIL ✗"
        if passed:
            passed_count += 1

        print(f"{case_id:<4} | {category:<22} | {expected_level:<8} | {actual_level:<8} | {actual_score:<5} | {status_str:<6}")

    accuracy = (passed_count / total_cases) * 100

    print("=" * 80)
    print("RINGKASAN HASIL EVALUASI:")
    print(f"• Total Kasus Uji : {total_cases}")
    print(f"• Lolos Verifikasi: {passed_count}")
    print(f"• Gagal           : {total_cases - passed_count}")
    print(f"• Tingkat Akurasi : {accuracy:.2f}%")
    print("=" * 80)

    # Test PII Masking
    print("\nPENGUJIAN SANITASI PRIVASI (PII MASKING):")
    sample_pii = "Transfer Rp 1.500.000 ke 1234-5678-9012 atau hubungi 0812 3456 7890 (email: user@test.com) dengan OTP 584920"
    masked = mask_pii(sample_pii)
    print(f"Input : {sample_pii}")
    print(f"Output: {masked}")
    assert "[NOMOR_REKENING_N]" in masked, "Rekening masking gagal"
    assert "[NOMOR_HP_N]" in masked, "HP masking gagal"
    assert "[EMAIL_N]" in masked, "Email masking gagal"
    assert "[OTP_N]" in masked, "OTP masking gagal"
    print("Status Sanitasi PII: 100% SUKSES (Mematuhi Ketentuan UU PDP) ✓")

    if passed_count != total_cases:
        sys.exit(1)


if __name__ == "__main__":
    run_all_tests()
