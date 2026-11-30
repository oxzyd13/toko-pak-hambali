# Kelemahan Autentikasi & Otorisasi

Tiga kelemahan yang saling melengkapi dan membuka jalan ke panel admin.

## 1. Password Plain Text

```python
sql = "... WHERE username='%s' AND password='%s'" % (username, password)
```

Password tersimpan apa adanya di database (lihat `database/seed.sql` dan panel admin
yang menampilkannya). Versi aman: hash dengan `argon2`/`bcrypt`
(`hashlib.pbkdf2_hmac` minimal), simpan hash + salt, bandingkan dengan `hmac.compare_digest`.

## 2. Role Ikut di Cookie

```python
self.send_header("Set-Cookie", "sid=%s; Path=/; role=%s" % (sid, r[2]))
```

Struktur sesi mudah ditebak dan bocor informasi. Versi aman: cookie hanya berisi
token acak acak panjang; role disimpan server-side (dict/basis data sesi) dan
`Set-Cookie` dengan `HttpOnly; SameSite=Lax` (dan `Secure` di HTTPS).

## 3. Otorisasi Admin Bisa Ditembus via SQLi

Panel admin hanya cek `role == "admin"` dari sesi. Karena login rentan SQL injection
(lihat `vulnerabilities/sql-injection/`), `' OR '1'='1' -- ` mengembalikan baris
pengguna pertama (hambali, role admin) -> panel admin terbuka.

Versi aman (berlapis):
- Perbaiki SQLi (parameterized query) supaya bypass tidak mungkin
- Verifikasi ulang hak untuk halaman sensitif di setiap request (server-side)
- Kredensial admin tidak boleh jadi korban kelemahan enumerasi
  (pesan error login yang sama untuk user salah/sandi salah)

## Alur Serang Lengkap

```
login ' OR '1'='1' --  -> cookie admin -> panel admin -> lihat password semua user
                                                -> utilitas ping -> command injection
```
