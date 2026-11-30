# Toko Pak Hambali HomeLab

Laboratorium keamanan web buatan sendiri yang **sengaja dibuat rentan**, dikemas sebagai
toko kelontong online fiktif. Terinspirasi format homelab seperti Web-Security-HomeLab:
setiap kerentanan punya writeup (payload + versi aman) supaya belajar bukan cuma
"jalanin exploit", tapi paham kenapa rentan dan cara perbaikinya.

## Gambaran Proyek

Aplikasi toko online sederhana (Python stdlib murni, tanpa dependency) berisi kerentanan
klasik yang direproduksi dalam lab lokal terkontrol. Setiap kerentanan punya folder
writeup di `vulnerabilities/` berisi:
- Penjelasan penyebab (kode rentan)
- Payload contoh
- Implementasi aman (perbandingan)

## Struktur Proyek

```
toko-pak-hambali/
├── web-application/          # aplikasi toko (sengaja rentan)
│   ├── app.py                # satu file: server + semua vuln
│   └── README-SPOILER.md     # daftar vuln (spoiler lengkap)
├── database/
│   ├── schema.sql            # struktur tabel
│   └── seed.sql              # data awal (users, produk, invoice, komentar)
├── vulnerabilities/          # writeup per kerentanan
│   ├── sql-injection/        # search, detail produk, login
│   ├── xss/                  # stored XSS di komentar
│   ├── idor/                 # invoice user lain
│   ├── path-traversal/       # download file
│   ├── command-injection/    # ping admin
│   ├── file-upload/          # upload tanpa validasi
│   └── auth/                 # plaintext password, role cookie, authz lemah
├── uploads/                  # berkas publik aplikasi
├── Dockerfile
├── docker-compose.yml
└── INSTALL.md                # cara install (Docker / python3)
```

## Topik Keamanan

- SQL Injection (search, parameter id, login) + verbose error
- Cross-Site Scripting (stored, komentar produk)
- Insecure Direct Object Reference / IDOR (invoice)
- Path Traversal / Local File Read (download)
- Command Injection (utilitas ping admin)
- Unrestricted File Upload (bukti transfer)
- Authentication & Authorization lemah (plaintext password, role di cookie, akses admin)

## Cara Menjalankan

```bash
# Docker
docker build -t toko-pak-hambali:lab .
docker run --rm -p 8383:8383 toko-pak-hambali:lab

# Tanpa Docker (Python 3.10+, tanpa package)
python3 web-application/app.py
```

Buka http://localhost:8383. Akun demo: `budi/budi123`, `siti/siti456`.
Akun admin sengaja tidak diumumkan: temukan lewat SQL injection.

## Alur Latihan yang Disarankan

1. Coba form pencarian dengan tanda kutip -> lihat error SQL bocor
2. `%' OR 1=1 --` -> lihat semua stok
3. UNION di halaman produk -> ekstrak password user
4. Bypass login -> masuk sebagai user pertama yang cocok
5. Dengan sesi admin, buka Panel Admin -> utilitas ping -> command injection
6. Sebagai user biasa: IDOR invoice, path traversal download, upload HTML -> XSS

## Perbandingan Rentan vs Aman

Setiap folder di `vulnerabilities/` menutup dengan versi aman: parameterized query,
`html.escape` pada output, pengecekan kepemilikan sumber daya, normalisasi path,
`shlex.quote` atau ganti ke library, whitelist ekstensi + penyimpanan di luar webroot.
Gunakan pola itu saat membangun aplikasi sungguhan.

## Disclaimer

Repositori ini adalah laboratorium pelatihan keamanan siber yang sengaja rentan,
hanya untuk pendidikan di lingkungan lokal terkontrol. Jangan pernah menjalankannya
publik atau menggunakannya terhadap sistem yang bukan milikmu.
