# Fraud Detection (Hermes skill project)

Deterministic scam/risk analyzer for Indonesian UMKM messages, links, and payment requests.
Rule-based scoring only - no LLM calls, no network calls.

## Lokasi

- Proyek (semua kode & data): `/opt/data/fraud-detection` (home directory akun `hermes` menurut `/etc/passwd`)
- Manifest skill Hermes: `/data/.hermes/skills/fraud-detection/SKILL.md` -> symlink ke `SKILL.md` di proyek ini
- Catatan: `$HOME` di shell di-override Hermes menjadi `/data/.hermes/home`, jadi `~/fraud-detection`
  tidak menunjuk ke sini - pakai path absolut.

## Pakai cepat

```bash
cd /opt/data/fraud-detection

# 1. Analisis satu pesan
python3 -c "from analyze import analyze; import json; print(json.dumps(analyze('Klik https://tokopedia-verifikasi.info dan kirim OTP'), ensure_ascii=False, indent=2))"

# 2. Web UI
python3 web_app.py --port 5000     # buka http://127.0.0.1:5000

# 3. API
curl -s -X POST http://127.0.0.1:5000/analyze \
  -H 'Content-Type: application/json' \
  -d '{"message":"Akun Anda diblokir, kirim OTP ke https://bank-verifikasi.xyz"}'

# 4. Verifikasi
python3 test_all.py                # exit 0 = semua lulus
```

## Struktur

```
fraud-detection/
├── analyze.py                       # mesin skoring (deterministik)
├── domains.json                     # kamus domain brand resmi
├── web_app.py                       # web UI + API (stdlib http.server)
├── references/web-application.html  # UI browser
├── 30_cases.json                    # kumpulan kasus uji
├── test_all.py                      # verifikasi 30 kasus (level + rentang skor)
├── test_case1.py, test_run.py       # contoh pemakaian
├── telegram_bot.py                  # bot Telegram mandiri (stdlib)
├── LICENSE                          # lisensi MIT
├── SKILL.md                         # manifest skill (symlink dari /data/.hermes/skills/fraud-detection)
├── laporan_proyek.md                # laporan proyek
└── README.md
```

## Aturan skor

| Indikator | Bobot |
|---|---|
| Permintaan kredensial (OTP/password/PIN) | 5 |
| Tekanan waktu / ancaman | 2 |
| Domain TLD mencurigakan (.info, .xyz, ...) | 3 |
| Domain mismatch (bukan domain resmi) | 5 |
| Manipulasi urgensi | 2 |

Total maksimum 20. Tingkat risiko: 0-3 RENDAH, 4-10 SEDANG, 11-20 TINGGI.

## Catatan

- `analyze.py` memuat `domains.json` dari folder `__file__`, jadi jalankan script dari folder ini
  (atau tambahkan folder ini ke `sys.path`).
- PII dimasking sebelum analisis dan sebelum penyimpanan.
