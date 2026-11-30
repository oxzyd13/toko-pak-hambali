# SSRF (Server-Side Request Forgery)

Fitur "Monitor Webhook Mitra" mengambil URL apa pun langsung dari server.

## Lokasi

- `/admin/webhook` (perlu sesi admin, dapat lewat SQLi login)

## Kode Rentan

```python
with urllib.request.urlopen(url, timeout=5) as r:
    hasil = r.read(4000).decode()
```

Tidak ada whitelist host/protokol. Server mengakses URL pilihan pengguna,
termasuk alamat internal yang tidak bisa dijangkau dari luar.

## Payload

```
url = http://127.0.0.1:8383/internal/status    # halaman internal yang tak ter-link
url = file:///etc/passwd                       # baca berkas lokal lewat skema file
```

Terverifikasi: halaman internal (berisi flag `FLAG08`) tampil di hasil webhook.

## Versi Aman

- Whitelist skema (hanya https) dan domain mitra yang diizinkan
- Blokir alamat internal: 127.0.0.0/8, 10.0.0.0/8, 169.254.169.254 (metadata cloud), dst
  - PENTING: blokir berdasarkan hasil resolve DNS, bukan cuma string URL (DNS rebinding)
- Jangan kembalikan isi respons mentah ke pengguna; cukup status
