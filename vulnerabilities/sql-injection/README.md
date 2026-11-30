# SQL Injection (Pencarian, Detail Produk, Login)

Tiga titik yang sama rentan: query SQL dibangun dengan menggabungkan string langsung.

## Lokasi

- `/search?q=` (pencarian produk)
- `/produk?id=` (detail produk + komentar)
- `/login` (username & password)

## Kode Rentan (web-application/app.py)

```python
sql = "SELECT id,nama,harga FROM produk WHERE nama LIKE '%%%s%%' OR deskripsi LIKE '%%%s%%'" % (q, q)
rows = c.execute(sql).fetchall()
```

Input pengguna masuk tanpa pemisahan data vs kode SQL.

## Payload

```
' OR 1=1 --                # lihat semua stok di pencarian
' OR '1'='1' --            # di login: masuk tanpa password
1 UNION SELECT 1,3,username,4,5,password FROM users WHERE id=1   # ekstrak password
```

Pesan error SQL juga ditampilkan apa adanya (verbose error), jadi struktur tabel mudah
ditebak dengan `1' ORDER BY 1 --` dst.

## Versi Aman

```python
rows = c.execute(
    "SELECT id,nama,harga FROM produk WHERE nama LIKE ? OR deskripsi LIKE ?",
    ("%" + q + "%", "%" + q + "%"),
).fetchall()
```

- Selalu parameterized query (`?`) untuk nilai; tidak pernah f-string/konkatenasi
- Untuk bagian SQL yang dinamis (ORDER BY), pakai whitelist, bukan input mentah
- Pesan error ke pengguna dibuat generik; detail error hanya ke log
