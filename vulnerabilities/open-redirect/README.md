# Open Redirect

Tautan mitra lewat `/go?url=` yang mengalihkan ke URL apa pun tanpa validasi.

## Lokasi

- `/go?url=`

## Kode Rentan

```python
self.send_header("Location", url)   # url dari query string, apa adanya
```

## Payload

```
/go?url=https://contoh-phishing.example
```

Terverifikasi: respons 302 dengan `Location` persis seperti yang dikirim.
Header respons `X-Lab-Flag` berisi `FLAG01` (pelajari juga cara membaca header di curl/browser devtools).

## Kenapa Berbahaya

Phishing: tautan `localhost:8383/go?url=...` terlihat sah bagi korban, tapi mendarat
di situs penipu. Bisa juga dipakai melewati blacklist URL di scanner atau OAuth redirect_uri.

## Versi Aman

- Whitelist tujuan: simpan daftar mitra di server, terima ID (`/go?mitra=3`) bukan URL mentah
- Kalau harus terima URL: verifikasi host termasuk whitelist (perbandingan host persis,
  hindari bypass `https://trusted.com.evil.example`)
- Tampilkan halaman perantara "Anda akan keluar dari situs ini" untuk tautan luar
