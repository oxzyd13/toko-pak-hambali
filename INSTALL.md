# Install Toko Pak Hambali HomeLab

Laboratorium keamanan web yang **sengaja rentan**. Jalankan di laptop/VM masing-masing.
Jangan pernah di-host publik.

## Docker (paling gampang)

```bash
docker build -t toko-pak-hambali:lab .
docker run --rm -p 8383:8383 toko-pak-hambali:lab
```

Atau dengan docker compose:

```bash
docker compose up --build
```

## Tanpa Docker

Python 3.10+, tanpa package:

```bash
python3 web-application/app.py
```

Buka **http://localhost:8383**.

## Akun demo

- `budi` / `budi123`
- `siti` / `siti456`
- Akun admin: temukan sendiri lewat SQL injection (writeup di `vulnerabilities/`).

## Materi belajar

- Writeup per kerentanan (payload + versi aman): folder `vulnerabilities/`
- Struktur & data database: `database/schema.sql` dan `database/seed.sql`
- Daftar lengkap + spoiler: `web-application/README-SPOILER.md`

Urutan latihan yang disarankan ada di `README.md`.
