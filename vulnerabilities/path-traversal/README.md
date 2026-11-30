# Path Traversal (Unduh Berkas)

Endpoint download menggabungkan nama berkas dari query string langsung ke path.

## Lokasi

- `/download?file=`

## Kode Rentan

```python
path = os.path.join(UPLOAD_DIR, f)
with open(path, "rb") as fh:
    isi = fh.read()
```

`os.path.join` tidak menahan `..`, jadi path keluar dari folder uploads.

## Payload

```
GET /download?file=../../../../etc/passwd
```

(4 level karena `uploads/` berada dua tingkat di bawah root aplikasi; hitung
kedalaman sendiri saat mencoba di struktur folder lain.)
Terverifikasi: isi `/etc/passwd` dikembalikan.

## Versi Aman

```python
import os
base = os.path.realpath(UPLOAD_DIR)
target = os.path.realpath(os.path.join(base, f))
if not target.startswith(base + os.sep):
    raise PermissionError("di luar folder yang diizinkan")
```

- Normalisasi dengan `realpath` lalu bandingkan dengan base
- Lebih aman lagi: jangan pakai nama berkas dari klien; gunakan ID -> lookup di database
- Batasi ke whitelist ekstensi yang boleh diunduh
