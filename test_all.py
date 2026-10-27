import json
from analyze import analyze

# Test case 1 from skill doc - expected TINGGI (15)
result1 = analyze('Akun Tokopedia Anda akan diblokir. Klik https://tokopedia-verifikasi.info dan kirim OTP.')
print("TEST 1 - Expected: TINGGI (15)")
print(json.dumps(result1, ensure_ascii=False, indent=2))
print()

# Test case 2 from skill doc - expected RENDAH (0)
result2 = analyze('Pesanan Tokopedia sudah diterima. Kami akan mengirim nomor resi melalui aplikasi resmi.')
print("TEST 2 - Expected: RENDAH (0)")
print(json.dumps(result2, ensure_ascii=False, indent=2))
print()

# Test case 3 from skill doc - expected SEDANG (6)
result3 = analyze('Customer kirim screenshot bukti transfer. Segera kirim barang tanpa menunggu saldo masuk.')
print("TEST 3 - Expected: SEDANG (6)")
print(json.dumps(result3, ensure_ascii=False, indent=2))