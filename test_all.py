"""Verification suite for the fraud-detection analyzer.

Runs the documented sample cases and asserts the exact deterministic scores.
Exit code 0 = semua lulus, 1 = ada yang gagal.

    cd ~/fraud-detection && python3 test_all.py
"""

import json
import sys

from analyze import analyze

CASES = [
    (
        "Akun Tokopedia Anda akan diblokir. Klik https://tokopedia-verifikasi.info dan kirim OTP.",
        "TINGGI",
        13,
    ),
    (
        "Pesanan Tokopedia sudah diterima. Kami akan mengirim nomor resi melalui aplikasi resmi.",
        "RENDAH",
        0,
    ),
    (
        "Customer kirim screenshot bukti transfer. Segera kirim barang tanpa menunggu saldo masuk.",
        "SEDANG",
        7,
    ),
]


def main() -> int:
    failures = 0
    for index, (message, expected_level, expected_score) in enumerate(CASES, start=1):
        result = analyze(message)
        ok = result["risk_level"] == expected_level and result["risk_score"] == expected_score
        print(f"TEST {index}: {'PASS' if ok else 'FAIL'} "
              f"- expected {expected_level} ({expected_score}), "
              f"got {result['risk_level']} ({result['risk_score']})")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print()
        if not ok:
            failures += 1

    if failures:
        print(f"{failures} tes gagal.")
        return 1
    print(f"Semua {len(CASES)} tes lulus.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
