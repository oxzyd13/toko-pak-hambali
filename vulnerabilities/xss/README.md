# Stored XSS (Komentar Produk)

Komentar pembeli disimpan apa adanya dan dirender mentah di halaman produk.

## Lokasi

- `/produk?id=N` form komentar -> disimpan -> dirender untuk semua pengunjung

## Kode Rentan

```python
c.execute("INSERT INTO komentar(produk_id,nama,isi) VALUES(%s,'%s','%s')" % (pid, username, isi))
# saat render:
"<div class='komentar'><div class='siapa'>%s</div><div>%s</div>..." % (k[0], k[1])
```

Tidak ada escaping di input maupun output.

## Payload

```
<img src=x onerror=alert(document.cookie)>
<script>alert('xss')</script>
```

Terverifikasi: payload tersimpan dan dirender persis apa adanya di halaman produk.

## Versi Aman

```python
# saat render, escape semua data dinamis
"<div>%s</div>" % html.escape(k[1])
# atau gunakan templating autoescape (Jinja2/Django) dan jangan matikan autoescape
```

- Escape di output, bukan di input (data asli tetap tersimpan)
- Content Security Policy sebagai lapisan kedua, bukan pengganti escaping
