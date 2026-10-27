import json
from analyze import analyze

# Test case from skill doc
result = analyze('Akun Tokopedia Anda akan diblokir. Klik https://tokopedia-verifikasi.info dan kirim OTP.')
print(json.dumps(result, ensure_ascii=False, indent=2))