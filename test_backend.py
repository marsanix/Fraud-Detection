"""Automated Test Suite for Raksana AI Backend & API Router.

Performs rigorous tests across all required scenarios:
1. GET / (Landing page placeholder)
2. POST /api/analyze (Phishing message)
3. POST /api/analyze (Normal message)
4. Empty input validation
5. Invalid input validation (non-string, missing field, oversized payload)
6. Consistency check with direct analyze() execution
7. Error safety and security check (no internal leakage)
"""

import sys
import json
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Add directories to path
BASE_DIR = Path(__file__).resolve().parent
FRAUD_DETECTION_DIR = BASE_DIR
sys.path.insert(0, str(FRAUD_DETECTION_DIR))

from app import app
from analyze import analyze


def run_tests():
    print("=" * 70)
    print("RAKSANA AI BACKEND TEST SUITE - EXECUTION REPORT")
    print("=" * 70)

    client = app.test_client()
    passed_count = 0
    total_tests = 8

    # ---------------------------------------------------------
    # TEST 1: GET / (Landing Page Placeholder)
    # ---------------------------------------------------------
    print("\n[TEST 1] GET / (Landing Page Placeholder)")
    res1 = client.get("/")
    print(f"Status Code: {res1.status_code}")
    print(f"Content-Type: {res1.headers.get('Content-Type')}")
    assert res1.status_code == 200, f"Expected 200, got {res1.status_code}"
    assert "Raksana AI" in res1.get_data(as_text=True), "Expected 'Raksana AI' in response body"
    print("Result: PASSED ✓")
    passed_count += 1

    # ---------------------------------------------------------
    # TEST 2: POST /api/analyze with Phishing Message
    # ---------------------------------------------------------
    phishing_msg = "Akun Tokopedia Anda akan diblokir. Klik https://tokopedia-verifikasi.info dan kirim OTP."
    print(f"\n[TEST 2] POST /api/analyze (Phishing Message)")
    print(f"Input: \"{phishing_msg}\"")
    res2 = client.post(
        "/api/analyze",
        data=json.dumps({"message": phishing_msg}),
        content_type="application/json"
    )
    print(f"Status Code: {res2.status_code}")
    data2 = res2.get_json()
    print("Response JSON:")
    print(json.dumps(data2, indent=2, ensure_ascii=False))

    assert res2.status_code == 200, f"Expected 200, got {res2.status_code}"
    assert data2["success"] is True, "Expected success == True"
    assert data2["risk_level"] == "TINGGI", f"Expected TINGGI, got {data2['risk_level']}"
    assert data2["risk_score"] == 13, f"Expected 13, got {data2['risk_score']}"
    print("Result: PASSED ✓")
    passed_count += 1

    # ---------------------------------------------------------
    # TEST 3: POST /api/analyze with Normal Message
    # ---------------------------------------------------------
    normal_msg = "Pesanan Tokopedia sudah diterima. Kami akan mengirim nomor resi melalui aplikasi resmi."
    print(f"\n[TEST 3] POST /api/analyze (Normal Message)")
    print(f"Input: \"{normal_msg}\"")
    res3 = client.post(
        "/api/analyze",
        data=json.dumps({"message": normal_msg}),
        content_type="application/json"
    )
    print(f"Status Code: {res3.status_code}")
    data3 = res3.get_json()
    print("Response JSON:")
    print(json.dumps(data3, indent=2, ensure_ascii=False))

    assert res3.status_code == 200, f"Expected 200, got {res3.status_code}"
    assert data3["success"] is True, "Expected success == True"
    assert data3["risk_level"] == "RENDAH", f"Expected RENDAH, got {data3['risk_level']}"
    assert data3["risk_score"] == 0, f"Expected 0, got {data3['risk_score']}"
    print("Result: PASSED ✓")
    passed_count += 1

    # ---------------------------------------------------------
    # TEST 4: Empty / Whitespace Input
    # ---------------------------------------------------------
    print("\n[TEST 4] POST /api/analyze (Empty & Whitespace Inputs)")
    res4_empty = client.post(
        "/api/analyze",
        data=json.dumps({"message": ""}),
        content_type="application/json"
    )
    res4_spaces = client.post(
        "/api/analyze",
        data=json.dumps({"message": "    "}),
        content_type="application/json"
    )
    data4_empty = res4_empty.get_json()
    data4_spaces = res4_spaces.get_json()

    print(f"Empty string status: {res4_empty.status_code}, error: {data4_empty.get('error')}")
    print(f"Whitespace status: {res4_spaces.status_code}, error: {data4_spaces.get('error')}")

    assert res4_empty.status_code == 400 and data4_empty["success"] is False
    assert res4_spaces.status_code == 400 and data4_spaces["success"] is False
    print("Result: PASSED ✓")
    passed_count += 1

    # ---------------------------------------------------------
    # TEST 5: Invalid Input Types & Missing Fields
    # ---------------------------------------------------------
    print("\n[TEST 5] POST /api/analyze (Invalid Input Types)")
    # Case A: Integer instead of string
    res5_int = client.post(
        "/api/analyze",
        data=json.dumps({"message": 12345678}),
        content_type="application/json"
    )
    data5_int = res5_int.get_json()
    print(f"Integer payload status: {res5_int.status_code}, error: {data5_int.get('error')}")
    assert res5_int.status_code == 400 and data5_int["success"] is False

    # Case B: Missing message field
    res5_missing = client.post(
        "/api/analyze",
        data=json.dumps({"other_field": "test"}),
        content_type="application/json"
    )
    data5_missing = res5_missing.get_json()
    print(f"Missing field status: {res5_missing.status_code}, error: {data5_missing.get('error')}")
    assert res5_missing.status_code == 400 and data5_missing["success"] is False

    # Case C: Not a JSON body
    res5_plain = client.post(
        "/api/analyze",
        data="raw plain string",
        content_type="text/plain"
    )
    data5_plain = res5_plain.get_json()
    print(f"Non-JSON status: {res5_plain.status_code}, error: {data5_plain.get('error')}")
    assert res5_plain.status_code == 400 and data5_plain["success"] is False
    print("Result: PASSED ✓")
    passed_count += 1

    # ---------------------------------------------------------
    # TEST 6: Input Size Limit (DoS/ReDoS Protection)
    # ---------------------------------------------------------
    print("\n[TEST 6] POST /api/analyze (Oversized Input > 5000 chars)")
    oversized_msg = "A" * 5001
    res6 = client.post(
        "/api/analyze",
        data=json.dumps({"message": oversized_msg}),
        content_type="application/json"
    )
    data6 = res6.get_json()
    print(f"Oversized payload status: {res6.status_code}, error: {data6.get('error')}")
    assert res6.status_code == 400 and data6["success"] is False
    print("Result: PASSED ✓")
    passed_count += 1

    # ---------------------------------------------------------
    # TEST 7: Consistency Check with Direct analyze() Call
    # ---------------------------------------------------------
    print("\n[TEST 7] Consistency Verification (API vs Direct analyze.py)")
    test_cases = [
        "Akun Tokopedia Anda akan diblokir. Klik https://tokopedia-verifikasi.info dan kirim OTP.",
        "Customer kirim screenshot bukti transfer. Segera kirim barang tanpa menunggu saldo masuk.",
        "Pesanan Tokopedia sudah diterima. Kami akan mengirim nomor resi melalui aplikasi resmi.",
        "Bank Mandiri: Transfer gagal. Klik https://bca-verifikasi.com untuk memperbaiki."
    ]

    all_matched = True
    for idx, msg in enumerate(test_cases, 1):
        direct_result = analyze(msg)
        api_res = client.post(
            "/api/analyze",
            data=json.dumps({"message": msg}),
            content_type="application/json"
        )
        api_data = api_res.get_json()

        score_match = (api_data["risk_score"] == direct_result["risk_score"])
        level_match = (api_data["risk_level"] == direct_result["risk_level"])
        indicators_match = (api_data["indicators"] == direct_result["indicators"])
        recommendations_match = (api_data["recommendations"] == direct_result["recommendations"])
        masked_match = (api_data["masked_message"] == direct_result["masked_message"])

        matched = all([score_match, level_match, indicators_match, recommendations_match, masked_match])
        print(f"  Case {idx}: Score={api_data['risk_score']}, Level={api_data['risk_level']} -> Matches Direct: {matched}")
        if not matched:
            all_matched = False

    assert all_matched, "API output diverged from direct analyze() execution"
    print("Result: PASSED ✓ (100% Consistent)")
    passed_count += 1

    # ---------------------------------------------------------
    # TEST 8: Error Safety & Confidentiality Check
    # ---------------------------------------------------------
    print("\n[TEST 8] Error Safety Check (404 and API Error Messages)")
    res8_404 = client.get("/api/nonexistent_endpoint")
    data8_404 = res8_404.get_json()
    print(f"404 API status: {res8_404.status_code}, response: {data8_404}")
    assert res8_404.status_code == 404
    assert data8_404["success"] is False
    assert "tidak ditemukan" in data8_404["error"]
    # Verify no stack trace or internal paths leaked
    assert "Traceback" not in json.dumps(data8_404)
    assert "/Users/" not in json.dumps(data8_404)
    print("Result: PASSED ✓ (No sensitive details leaked)")
    passed_count += 1

    print("\n" + "=" * 70)
    print(f"FINAL RESULT: {passed_count}/{total_tests} TESTS PASSED SUCCESSFULLY!")
    print("=" * 70)


if __name__ == "__main__":
    run_tests()
