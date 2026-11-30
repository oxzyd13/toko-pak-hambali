# IDOR (Invoice User Lain)

Endpoint invoice menerima parameter `id` tanpa mengecek pemiliknya.

## Lokasi

- `/invoice?id=N`

## Kode Rentan

```python
rows = c.execute("SELECT ... FROM invoice i ... WHERE i.id=%s" % iid).fetchall()
```

Kalau `id` diisi, invoice SIAPA PUN tampil, termasuk nama dan alamat pengguna lain.
Tanpa parameter, hanya invoice sendiri yang muncul, jadi kebocoran tersembunyi.

## Payload

```
GET /invoice?id=3        # sebagai budi, melihat invoice milik siti
```

Terverifikasi: `Invoice #3 (milik siti)` tampil meski sesi milik budi.

## Versi Aman

```python
rows = c.execute(
    "SELECT ... FROM invoice i WHERE i.id=? AND i.user_id=?",
    (iid, session_user["id"]),
).fetchall()
```

- Selalu tambahkan kondisi kepemilikan di query, bukan hanya di UI
- Sama untuk API: cek `user_id` di server, jangan percaya ID dari klien
- Kalau perlu akses lintas pemilik (admin), pisahkan endpoint dengan otorisasi eksplisit
