# Unrestricted File Upload (Bukti Transfer)

Form upload menerima berkas apa pun tanpa cek ekstensi/tipe, dan berkas disajikan
kembali dengan content-type aktif.

## Lokasi

- `/upload` (POST multipart) -> berkas disimpan di `uploads/` -> disajikan di `/uploads/<nama>`

## Kode Rentan

```python
nama_file = awal.decode()          # nama berkas dari pengguna
open(os.path.join(UPLOAD_DIR, os.path.basename(nama_file)), "wb").write(isi)
# penyajian: content-type ditebak dari ekstensi, termasuk text/html dan image/svg+xml
```

## Payload

Unggah `evil.html` berisi:

```html
<h1>ok</h1><script>alert(1)</script>
```

lalu buka `/uploads/evil.html` -> skrip dijalankan di origin aplikasi (XSS via upload).
Terverifikasi: berkas tersimpan dan skrip terlihat pada respons.

## Versi Aman

- Whitelist ekstensi + verifikasi magic bytes (bukan cuma Content-Type header)
- Simpan di luar webroot, sajikan dengan `Content-Type: application/octet-stream`
  + `Content-Disposition: attachment` dan `X-Content-Type-Options: nosniff`
- Ganti nama berkas dengan nama acak yang dihasilkan server
- Untuk gambar: proses ulang/re-encode di server sebelum menyimpan
