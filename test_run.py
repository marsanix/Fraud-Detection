import json
from analyze import analyze

result = analyze('Customer kirim screenshot bukti transfer. Segera kirim barang tanpa menunggu saldo masuk.')
print(json.dumps(result, ensure_ascii=False, indent=2))