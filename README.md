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
│   └── seed.sql              # data awal (users, produk, invoice, komentar, rahasia)
├── vulnerabilities/          # writeup per kerentanan
│   ├── sql-injection/        # search, detail produk, login
│   ├── xss/                  # stored XSS di komentar
│   ├── idor/                 # invoice user lain
│   ├── path-traversal/       # download file
│   ├── command-injection/    # ping admin
│   ├── file-upload/          # upload tanpa validasi
│   ├── ssti/                 # kartu ucapan (eval template)
│   ├── ssrf/                 # webhook mitra
│   ├── csrf/                 # edit profil tanpa token
│   ├── open-redirect/        # tautan mitra
│   └── auth/                 # plaintext password, role cookie, authz lemah
├── flag_discovery/           # berkas target untuk challenge traversal & command injection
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

## Sistem Flag (CTF)

10 flag berformat `HAMBALI{...}` tersembunyi di seluruh aplikasi. Kirim temuanmu
di halaman **Papan Flag** (`/flag`) untuk mencatat progres. Jangan baca folder
`vulnerabilities/` kalau mau blind practice — di situ semua jawabannya.

## Roadmap Berjenjang

### Level 1 - Pemanasan (tanpa prasyarat)
1. FLAG01: buka halaman Mitra, periksa header respons redirect (`curl -i` / devtools)
2. FLAG06: download berasal dari folder uploads; coba `?file=../` dan naikkan levelnya
3. FLAG05: masuk sebagai budi, lalu lihat invoice milik orang lain (parameter `id`)

### Level 2 - Injection dasar
4. FLAG02: pencarian & detail produk bocor SQL error; pakai UNION baca tabel `rahasia`
5. FLAG03: bypass login `' OR '1'='1' -- ` -> masuk panel admin

### Level 3 - Eksekusi kode
6. FLAG07: utilitas ping di panel admin; shell escape klasik, jelajahi dulu dengan `;pwd;ls` lalu baca berkas flag di folder `flag_discovery/`
7. FLAG09: kartu ucapan mendukung `{{ekspresi}}` -> ekspresi Python
8. FLAG08: dengan sesi admin, webhook fetch URL apa pun -> halaman internal

### Level 4 - Browser & logika
9. FLAG04: komentar produk dirender mentah; cookie spesial muncul setelah login
10. FLAG10: form edit profil tanpa token; buat halaman penyerang di luar aplikasi

Semua writeup (kode rentan + versi aman) ada di folder `vulnerabilities/`.

## Perbandingan Rentan vs Aman

Setiap folder di `vulnerabilities/` menutup dengan versi aman: parameterized query,
`html.escape` pada output, pengecekan kepemilikan sumber daya, normalisasi path,
`shlex.quote` atau ganti ke library, whitelist ekstensi + penyimpanan di luar webroot.
Gunakan pola itu saat membangun aplikasi sungguhan.

## Disclaimer

Repositori ini adalah laboratorium pelatihan keamanan siber yang sengaja rentan,
hanya untuk pendidikan di lingkungan lokal terkontrol. Jangan pernah menjalankannya
publik atau menggunakannya terhadap sistem yang bukan milikmu.
