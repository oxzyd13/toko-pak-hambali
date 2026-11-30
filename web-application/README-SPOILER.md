# Toko Pak Hambali - Lab Kerentanan Web

Toko kelontong online fiktif yang **sengaja dibuat rentan** untuk latihan keamanan web
(ala DVWA/bWAPP versi warung). HANYA untuk dijalankan di lingkungan terisolasi / localhost.
Jangan pernah di-host publik atau dipakai terhadap sistem yang bukan milikmu.

## Jalanin

```bash
python3 app.py
# buka http://localhost:8383
```

Gak butuh dependency apa-apa (Python 3 stdlib murni). Database SQLite dibuat otomatis di `hambali.db`.

Akun demo: `budi/budi123`, `siti/siti456`.

## Daftar Vuln (spoiler!)

Ditutup dulu kalau mau latihan blind. Semua bisa ditemukan secara manual tanpa scanner.

1. **SQL Injection - Pencarian** (`/search?q=`). Payload klasik: `' OR 1=1 --`. Error SQL juga bocor ke layar.
2. **SQL Injection - Detail Produk** (`/produk?id=`). Coba `?id=1 UNION SELECT ...`
3. **Stored XSS - Komentar produk**. Isi komentar dengan `<script>...</script>` atau `<img src=x onerror=...>`, dirender mentah.
4. **SQL Injection + bypass login** (`/login`). Username `' OR '1'='1' -- ` langsung masuk. Password tersimpan plain text.
5. **Role bocor di cookie** - cookie berisi `role=admin` (tidak di-encrypt/tanda tangan).
6. **IDOR - Invoice** (`/invoice?id=N`). Gak ada cek pemilik; invoice user lain bisa dibaca.
7. **Path Traversal - Download** (`/download?file=`). Coba `?file=../../../../etc/passwd` atau file nota user lain.
8. **Authz admin** - panel admin hanya ngecek role dari session yang bisa didapat lewat vuln #4. Setelah dapat admin, ada utilitas ping.
9. **Command Injection - Ping** (`/admin/ping`). Payload: `127.0.0.1; cat /etc/passwd` atau `$(whoami)`.
10. **Unrestricted File Upload** (`/upload` + serve di `/uploads/`). Gak ada cek ekstensi/tipe; file HTML/SVG disajikan dengan content-type aktif -> XSS via upload.
11. **Bebas bonus**: negatif harga/jumlah di `/beli` (integer tanpa validasi bisnis), user enumeration di login, dan pesan error verbose.

## Catatan desain

Tema warung kertas krem + hijau tua + merah bata, serif Georgia. Sengaja terasa seperti toko
kelontong lokal tahun 90-an, bukan template SaaS.
