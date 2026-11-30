CREATE TABLE users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT, password TEXT, role TEXT, saldo INTEGER DEFAULT 50000)
CREATE TABLE produk(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT, deskripsi TEXT, harga INTEGER, stok INTEGER, kategori TEXT)
CREATE TABLE komentar(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        produk_id INTEGER, nama TEXT, isi TEXT, waktu TEXT DEFAULT (datetime('now','localtime')))
CREATE TABLE invoice(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, produk_id INTEGER, jumlah INTEGER, total INTEGER, alamat TEXT)
