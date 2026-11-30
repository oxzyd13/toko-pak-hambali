#!/usr/bin/env python3
# Toko Pak Hambali - Lab Kerentanan Web (secara MENYENGAJA banyak vuln)
# Hanya untuk latihan keamanan di lingkungan terisolasi. JANGAN di-host publik.
import http.server, socketserver, sqlite3, urllib.parse, subprocess, os, json, secrets, html, re, urllib.request

# ===== Sistem Flag (CTF) =====
# 10 flag tersembunyi di seluruh aplikasi. Format: HAMBALI{...}
FLAGS = [
    ("FLAG01", "Tautan mitra: periksa header respons redirect", "HAMBALI{sqli_master_pasar}"),
    ("FLAG02", "Ekstrak isi tabel rahasia via UNION",           "HAMBALI{union_kopi_tubruk}"),
    ("FLAG03", "Bypass login sampai panel admin",               "HAMBALI{login_plek_ketan}"),
    ("FLAG04", "XSS: baca cookie spesial di halaman produk",    "HAMBALI{xss_kerupuk_renyah}"),
    ("FLAG05", "IDOR: flag di invoice milik orang lain",        "HAMBALI{idor_nota_sebelah}"),
    ("FLAG06", "Path traversal: temukan berkas rahasia",        "HAMBALI{traversal_lorong_pas}"),
    ("FLAG07", "Command injection sebagai admin",               "HAMBALI{cmd_ping_garing}"),
    ("FLAG08", "SSRF: intip halaman internal lewat webhook",    "HAMBALI{ssrf_mata_meling}"),
    ("FLAG09", "SSTI: kartu ucapan jalanin kode",               "HAMBALI{ssti_kartu_terbalik}"),
    ("FLAG10", "CSRF: ubah profil orang lain dari situs lain",  "HAMBALI{csrf_tokopaledang}"),
]
SOLVED = {}  # sid -> set(flagid)

def cek_flag(kode):
    kode = (kode or "").strip()
    for fid, _, fl in FLAGS:
        if kode == fl:
            return fid
    return None

PORT = 8383
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hambali.db")
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# --- database (password disimpan plain text: itu juga salah satu "temuan") ---
def seed():
    c = sqlite3.connect(DB)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT, password TEXT, role TEXT, saldo INTEGER DEFAULT 50000);
    CREATE TABLE IF NOT EXISTS rahasia(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        isi TEXT);
    CREATE TABLE IF NOT EXISTS profil_web(
        user_id INTEGER, nama_tampilan TEXT);
    CREATE TABLE IF NOT EXISTS produk(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT, deskripsi TEXT, harga INTEGER, stok INTEGER, kategori TEXT);
    CREATE TABLE IF NOT EXISTS komentar(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        produk_id INTEGER, nama TEXT, isi TEXT, waktu TEXT DEFAULT (datetime('now','localtime')));
    CREATE TABLE IF NOT EXISTS invoice(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, produk_id INTEGER, jumlah INTEGER, total INTEGER, alamat TEXT);
    """)
    if not c.execute("SELECT 1 FROM rahasia LIMIT 1").fetchone():
        c.execute("INSERT INTO rahasia(isi) VALUES('HAMBALI{union_kopi_tubruk}')")
    if not c.execute("SELECT 1 FROM users LIMIT 1").fetchone():
        c.executemany("INSERT INTO users(username,password,role) VALUES(?,?,?)", [
            ("hambali", "kopiGulaPlek123", "admin"),
            ("budi", "budi123", "customer"),
            ("siti", "siti456", "customer"),
        ])
    if not c.execute("SELECT 1 FROM produk LIMIT 1").fetchone():
        c.executemany("INSERT INTO produk(nama,deskripsi,harga,stok,kategori) VALUES(?,?,?,?,?)", [
            ("Kopi Bubuk Cap Pak Hambali", "Kopi robusta giling kasar, pahit mantap, cocok buat begadang nunggu scanner selesai. Isi 200gr.", 18000, 42, "minuman"),
            ("Gula Pasir Mega Manis", "Gula pasir putih berkualitas pasar lama. Sekilo cukup buat seminggu minum teh.", 14500, 80, "sembako"),
            ("Mie Instan Rasa Rawon", "Mie instan kuah rawon, isi 5. Favorit anak kos dan bug bounty hunter.", 12500, 120, "makanan"),
            ("Kerupuk Udang Super", "Kerupuk udang renyah, sekilo. Jangan disimpan dekat monitor, bikin keyboard lengket.", 22000, 35, "makanan"),
            ("Minyak Goreng Bungkus", "Minyak kelapa sawit 1 liter, bungkus praktis.", 17000, 60, "sembako"),
            ("Teh Celup 25 Kantong", "Teh melati celup, wangi. Teman setia kopi jam 2 pagi.", 9500, 90, "minuman"),
            ("Sarden Kaleng Pedas", "Sarden pedas level warung. Buka pakai pembuka kaleng, bukan SQL injection.", 13500, 48, "makanan"),
            ("Sabun Cuci Piring Kentang", "Sabun lemonsari wangi kentang, bawaannya ngantuk. Salah produksi, tetap laku.", 8000, 55, "kebersihan"),
        ])
    if not c.execute("SELECT 1 FROM komentar LIMIT 1").fetchone():
        c.execute("INSERT INTO komentar(produk_id,nama,isi) VALUES(1,'Budi','Kopinya mantap, langsung repeat order!')")
    if not c.execute("SELECT 1 FROM invoice LIMIT 1").fetchone():
        c.executemany("INSERT INTO invoice(user_id,produk_id,jumlah,total,alamat) VALUES(?,?,?,?,?)", [
            (2, 1, 2, 36000, "Jl. Melati No. 7, Bandung"),
            (2, 3, 5, 62500, "Jl. Melati No. 7, Bandung"),
            (3, 6, 3, 28500, "Perum Griya Asri Blok C2, Surabaya - catatan: HAMBALI{idor_nota_sebelah}"),
            (3, 4, 1, 22000, "Perum Griya Asri Blok C2, Surabaya"),
        ])
    c.commit(); c.close()

SESSIONS = {}  # token -> user dict (token di-generate aman, tapi mekanisme lain rentan)

# --- kerangka HTML ---
STYLE = """
:root{--krem:#f6efe2;--tinta:#2b2318;--hijau:#1e4d38;--hijau2:#153a2a;--merah:#b23a2a;--kuning:#e8b34b;}
*{box-sizing:border-box;margin:0}
body{font-family:Georgia,'Times New Roman',serif;background:var(--krem);color:var(--tinta);line-height:1.55}
.wrap{max-width:900px;margin:0 auto;padding:20px}
header{background:var(--hijau);color:#f6efe2;padding:14px 20px;display:flex;align-items:baseline;gap:16px;flex-wrap:wrap}
header .toko{font-size:1.5rem;font-weight:bold;letter-spacing:.5px}
header .toko span{color:var(--kuning)}
header nav{margin-left:auto;display:flex;gap:14px;flex-wrap:wrap}
header a{color:#f6efe2;text-decoration:none;border-bottom:1px dotted var(--kuning)}
header a:hover{color:var(--kuning)}
h1{font-size:1.9rem;margin:18px 0 6px;color:var(--hijau)}
h2{font-size:1.25rem;margin:22px 0 8px;color:var(--hijau)}
.sub{font-style:italic;color:#6b5c45;margin-bottom:14px}
.produk{display:flex;gap:14px;padding:14px;border:1px solid #d8c9a8;background:#fdf8ec;margin-bottom:10px}
.produk .nama{font-weight:bold;color:var(--hijau);font-size:1.05rem}
.produk .harga{color:var(--merah);font-weight:bold;white-space:nowrap}
.produk .ket{font-style:italic;color:#6b5c45;font-size:.9rem}
.badge{display:inline-block;background:var(--kuning);color:var(--tinta);font-size:.75rem;padding:1px 8px;border-radius:2px;margin-left:8px;font-family:Arial,sans-serif}
input,textarea,select{font-family:inherit;font-size:1rem;padding:7px 9px;border:1px solid #a5906a;background:#fff;width:100%;max-width:420px;margin:4px 0 10px}
button,a.btn{background:var(--merah);color:#fff;border:none;padding:8px 18px;font-family:inherit;font-size:1rem;cursor:pointer;text-decoration:none;display:inline-block}
button:hover,a.btn:hover{background:#932e20}
table{border-collapse:collapse;width:100%;margin:10px 0;background:#fdf8ec}
th,td{border:1px solid #d8c9a8;padding:7px 10px;text-align:left;font-size:.95rem}
th{background:#eadfc4;color:var(--hijau)}
.kotak{border:1px solid #d8c9a8;background:#fdf8ec;padding:14px;margin:12px 0}
.err{color:var(--merah);font-weight:bold}
.ok{color:var(--hijau);font-weight:bold}
footer{margin-top:30px;padding:14px 20px;background:var(--hijau2);color:#cfe0d6;font-size:.85rem}
pre{background:#1d1a14;color:#e8dfc8;padding:12px;overflow-x:auto;font-size:.85rem}
.komentar{border-left:3px solid var(--kuning);padding:6px 12px;margin:10px 0;background:#fdf8ec}
.komentar .siapa{font-weight:bold;color:var(--hijau)}
.komentar .kapan{font-size:.8rem;color:#8a7a5f}
@media(max-width:600px){.produk{flex-direction:column}header{padding:12px}}
"""

def page(title, body, user=None):
    nav = '<a href="/">Katalog</a><a href="/search">Cari</a><a href="/kartu">Kartu Ucapan</a><a href="/go">Mitra</a><a href="/flag">Papan Flag</a><a href="/invoice">Invoice Saya</a><a href="/upload">Kirim Bukti Transfer</a><a href="/profile">Profil</a>'
    if user:
        nav += '<a href="/logout">Keluar (%s)</a>' % user["username"]
        if user["role"] == "admin":
            nav += '<a href="/admin">Panel Admin</a>'
    else:
        nav += '<a href="/login">Masuk</a>'
    return ("<!DOCTYPE html><html lang='id'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>%s | Toko Pak Hambali</title><style>%s</style></head><body>"
            "<header><div class='toko'>Toko <span>Pak Hambali</span><span class='badge'>sejak 1998</span></div><nav>%s</nav></header>"
            "<div class='wrap'>%s</div>"
            "<footer>Toko Pak Hambali, Jl. Pasar Lama No. 21. Buka 06.00-21.00 WIB. Halaman ini adalah aplikasi latihan keamanan yang sengaja rentan; jangan pernah dijalankan publik.</footer></body></html>"
            % (title, STYLE, nav, body))

class Handler(http.server.BaseHTTPRequestHandler):

    def log_message(self, *a):  # sunyikan log
        pass

    # --- helper ---
    def cookie(self):
        c = self.headers.get("Cookie", "")
        for part in c.split(";"):
            if "=" in part:
                k, v = part.strip().split("=", 1)
                if k == "sid":
                    return v
        return None

    def user(self):
        sid = self.cookie()
        return SESSIONS.get(sid)

    def send(self, body, status=200, headers=None):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, path):
        self.send_response(302)
        self.send_header("Location", path)
        self.end_headers()

    def qs(self):
        return urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)

    # --- GET ---
    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        u = self.user()
        if path == "/":
            return self.halaman_katalog(u)
        if path == "/search":
            return self.halaman_cari(u)
        if path == "/produk":
            return self.halaman_produk(u)
        if path == "/login":
            return self.halaman_login()
        if path == "/logout":
            SESSIONS.pop(self.cookie(), None)
            return self.redirect("/")
        if path == "/invoice":
            return self.halaman_invoice(u)
        if path == "/download":
            return self.halaman_download(u)
        if path == "/profile":
            return self.halaman_profil(u)
        if path == "/profile/edit":
            return self.halaman_edit_profil(u)
        if path == "/flag":
            return self.halaman_flag(u)
        if path == "/kartu":
            return self.halaman_kartu(u)
        if path == "/go":
            return self.halaman_go()
        if path == "/internal/status":
            return self.halaman_internal()
        if path == "/admin":
            return self.halaman_admin(u)
        if path == "/admin/ping":
            return self.halaman_ping(u)
        if path == "/admin/webhook":
            return self.halaman_webhook(u)
        if path.startswith("/uploads/"):
            return self.serve_upload(path)
        self.send(page("404", "<h1>404</h1><p class='err'>Halaman tidak ketemu. Mungkin ukan disuntik SQL. Sengaja aja.</p>", u), 404)

    # --- POST ---
    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        u = self.user()
        panjang = int(self.headers.get("Content-Length", 0))
        body_bytes = self.rfile.read(panjang)
        form = urllib.parse.parse_qs(body_bytes.decode("utf-8", "replace"))
        g = lambda k: form.get(k, [""])[0]
        if path == "/login":
            return self.proses_login(g("username"), g("password"))
        if path == "/komentar":
            return self.proses_komentar(u, g)
        if path == "/beli":
            return self.proses_beli(u, g)
        if path == "/upload":
            return self.proses_upload(u, body_bytes)
        if path == "/admin/ping":
            return self.proses_ping(u, g)
        if path == "/admin/webhook":
            return self.proses_webhook(u, g)
        if path == "/profile/edit":
            return self.proses_edit_profil(u, g)
        if path == "/flag":
            return self.proses_flag(g)
        self.send(page("404", "<h1>404</h1>", u), 404)

    # ===== halaman-halaman =====
    def halaman_katalog(self, u):
        c = sqlite3.connect(DB)
        rows = c.execute("SELECT id,nama,deskripsi,harga,stok,kategori FROM produk ORDER BY id").fetchall()
        c.close()
        kartu = "".join(
            "<div class='produk'><div style='flex:1'><div class='nama'><a href='/produk?id=%d'>%s</a>"
            "<span class='badge'>%s</span></div><div class='ket'>%s</div></div>"
            "<div><div class='harga'>Rp%d</div><div>stok %d</div>"
            "<form method='post' action='/beli'><input type='hidden' name='id' value='%d'>"
            "<label for='j%d'>Jumlah</label><input id='j%d' name='jumlah' value='1' style='width:70px'>"
            "<button>Beli</button></form></div></div>"
            % (r[0], r[1], r[5], r[2], r[3], r[4], r[0], r[0], r[0])
            for r in rows)
        body = "<h1>Katalog Barang</h1><p class='sub'>Semua harga pasaran pasar lama, gak bisa ditawar (coba aja).</p>" + kartu
        if not u:
            body += "<div class='kotak'>Belum masuk? <a class='btn' href='/login'>Masuk dulu</a> biar bisa beli dan lihat invoice.</div>"
        self.send(page("Katalog", body, u))

    def halaman_cari(self, u):
        q = self.qs().get("q", [""])[0]
        hasil, err = "", ""
        if q:
            c = sqlite3.connect(DB)
            # VULN 1: SQL Injection pada pencarian (string digabung langsung)
            try:
                sql = "SELECT id,nama,harga FROM produk WHERE nama LIKE '%%%s%%' OR deskripsi LIKE '%%%s%%'" % (q, q)
                rows = c.execute(sql).fetchall()
                hasil = "".join("<div class='produk'><div style='flex:1'><div class='nama'><a href='/produk?id=%d'>%s</a></div></div><div class='harga'>Rp%d</div></div>" % (r[0], r[1], r[2]) for r in rows) or "<p>Tidak ada yang cocok.</p>"
            except Exception as e:
                # VULN: pesan error SQL bocor ke pengguna
                err = "<p class='err'>Query gagal: %s</p>" % html.escape(str(e))
            c.close()
        body = ("<h1>Cari Barang</h1>"
                "<form action='/search' method='get'><label for='q'>Kata kunci</label>"
                "<input id='q' name='q' value='%s' placeholder='misal: kopi'><button>Cari</button></form>"
                "<p class='ket'>Tips pemilik toko: tulis <code>' OR 1=1 --</code> kalau mau lihat semua stok (hehe, gak sengaja).</p>" % html.escape(q)
                + err + hasil)
        self.send(page("Cari", body, u))

    def halaman_produk(self, u):
        pid = self.qs().get("id", ["0"])[0]
        c = sqlite3.connect(DB)
        # VULN 2: SQL Injection pada parameter id
        r = c.execute("SELECT id,nama,deskripsi,harga,stok,kategori FROM produk WHERE id=" + pid).fetchone()
        if not r:
            c.close()
            return self.send(page("Produk", "<h1>Barang tidak ada</h1><p class='ket'>ID %s gak ada di rak. (Pesan error SQL di sini sengaja tidak disembunyikan, coba id=1')</p>" % html.escape(pid), u), 404)
        try:
            kom = c.execute("SELECT nama,isi,waktu FROM komentar WHERE produk_id=" + pid + " ORDER BY id DESC").fetchall()
        except Exception as e:
            # VULN: pesan error SQL bocor ke pengguna
            kom = []
            list_kom = "<p class='err'>Query komentar gagal: %s</p>" % html.escape(str(e))
        c.close()
        list_kom = "".join(
            "<div class='komentar'><div class='siapa'>%s</div><div>%s</div><div class='kapan'>%s</div></div>"
            % (k[0], k[1], k[2])  # VULN 3: komentar dirender mentah -> stored XSS
            for k in kom) or "<p class='ket'>Belum ada komentar.</p>"
        form_kom = ""
        if u:
            form_kom = ("<form method='post' action='/komentar'><input type='hidden' name='pid' value='%s'>"
                        "<label for='nm'>Nama</label><input id='nm' name='nama' value='%s'>"
                        "<label for='is'>Komentar</label><textarea id='is' name='isi' rows='3'></textarea>"
                        "<button>Kirim Komentar</button></form>" % (pid, u["username"]))
        else:
            form_kom = "<p class='ket'><a href='/login'>Masuk</a> dulu buat komentar.</p>"
        body = ("<h1>%s</h1><p class='sub'>Kategori: %s</p><p>%s</p>"
                "<p class='harga'>Rp%d &middot; stok %d</p>"
                "<form method='post' action='/beli'><input type='hidden' name='id' value='%d'>"
                "<label for='j'>Jumlah</label><input id='j' name='jumlah' value='1' style='width:70px'>"
                "<button>Beli Sekarang</button></form>"
                "<h2>Komentar Pembeli</h2>%s%s" % (r[1], r[5], r[2], r[3], r[4], r[0], list_kom, form_kom))
        self.send(page(r[1], body, u))

    def halaman_login(self):
        body = ("<h1>Masuk</h1>"
                "<form method='post' action='/login'><label for='us'>Nama pengguna</label><input id='us' name='username'>"
                "<label for='pw'>Kata sandi</label><input id='pw' name='password' type='password'>"
                "<button>Masuk</button></form>"
                "<p class='ket'>Akun demo: budi/budi123, siti/siti456. Akun Pak Hambali? Gak dikasih tau, cari sendiri (admin punya panel terpisah).</p>")
        self.send(page("Masuk", body))

    def proses_login(self, username, password):
        c = sqlite3.connect(DB)
        # VULN 4: SQL Injection login + password plain text (bypass: ' OR 1=1 -- )
        sql = "SELECT id,username,role FROM users WHERE username='%s' AND password='%s'" % (username, password)
        try:
            r = c.execute(sql).fetchone()
        except Exception as e:
            c.close()
            return self.send(page("Error", "<h1>Login gagal</h1><p class='err'>%s</p>" % html.escape(str(e))))
        c.close()
        if r:
            sid = secrets.token_hex(16)
            SESSIONS[sid] = {"id": r[0], "username": r[1], "role": r[2]}
            # VULN 5: role admin ikut disimpan di cookie terlihat
            self.send_response(302)
            self.send_header("Location", "/")
            self.send_header("Set-Cookie", "sid=%s; Path=/; role=%s; flag_xss=HAMBALI{xss_kerupuk_renyah}" % (sid, r[2]))
            self.end_headers()
        else:
            self.send(page("Masuk", "<h1>Masuk</h1><p class='err'>Salah username atau password.</p>" +
                           "<form method='post' action='/login'><label for='us'>Nama pengguna</label><input id='us' name='username'>"
                           "<label for='pw'>Kata sandi</label><input id='pw' name='password' type='password'><button>Masuk</button></form>"))

    def proses_komentar(self, u, g):
        if not u:
            return self.redirect("/login")
        c = sqlite3.connect(DB)
        # VULN 3: stored XSS - isi komentar disimpan dan dirender mentah
        c.execute("INSERT INTO komentar(produk_id,nama,isi) VALUES(%s,'%s','%s')" % (g("pid"), u["username"], g("isi")))
        c.commit(); c.close()
        self.redirect("/produk?id=" + g("pid"))

    def proses_beli(self, u, g):
        if not u:
            return self.redirect("/login")
        c = sqlite3.connect(DB)
        p = c.execute("SELECT harga,stok FROM produk WHERE id=?", (g("id"),)).fetchone()
        if not p:
            c.close()
            return self.send(page("Beli", "<h1>Gagal</h1><p class='err'>Barang tidak ada.</p>", u))
        jumlah = int(g("jumlah") or 1)  # VULN: jumlah/total dihitung di server tapi tanpa cek stok & saldo bisa negatif
        total = p[0] * jumlah
        c.execute("INSERT INTO invoice(user_id,produk_id,jumlah,total,alamat) VALUES(?,?,?,?,?)",
                  (u["id"], g("id"), jumlah, total, "alamat default (belum diisi)"))
        c.execute("UPDATE users SET saldo=saldo-%s WHERE id=%d" % (str(total), u["id"]))  # VULN: SQLi kecil via total? tidak, sudah angka. Ini placeholder
        c.commit(); c.close()
        self.redirect("/invoice")

    def halaman_invoice(self, u):
        if not u:
            return self.redirect("/login")
        iid = self.qs().get("id", [None])[0]
        c = sqlite3.connect(DB)
        # VULN 6: IDOR - kalau ?id= diisi, invoice SIAPA PUN bisa dibuka (gak dicek pemiliknya)
        if iid:
            rows = c.execute("SELECT i.id,p.nama,i.jumlah,i.total,i.alamat,u2.username FROM invoice i JOIN produk p ON p.id=i.produk_id JOIN users u2 ON u2.id=i.user_id WHERE i.id=%s" % iid).fetchall()
        else:
            rows = c.execute("SELECT i.id,p.nama,i.jumlah,i.total,i.alamat,u2.username FROM invoice i JOIN produk p ON p.id=i.produk_id JOIN users u2 ON u2.id=i.user_id WHERE i.user_id=%d" % u["id"]).fetchall()
        c.close()
        daftar = "".join("<div class='kotak'><div class='nama'>Invoice #%d (milik <b>%s</b>)</div>"
                         "<div>%s x%d = <b>Rp%d</b></div><div class='ket'>Kirim ke: %s</div></div>" % (r[0], r[5], r[1], r[2], r[3], r[4]) for r in rows) or "<p class='ket'>Belum ada invoice. <a href='/'>Belanja dulu</a>.</p>"
        body = "<h1>Invoice</h1>" + daftar + "<p class='ket'>Punya akun lain? Coba pasang ?id=1, ?id=2, dst di URL. Gak ada yang ngecek. (IDOR)</p>"
        self.send(page("Invoice", body, u))

    def halaman_download(self, u):
        f = self.qs().get("file", ["daftar_harga.txt"])[0]
        path = os.path.join(UPLOAD_DIR, f)
        # VULN 7: Path Traversal - ../../etc/passwd lolos
        try:
            with open(path, "rb") as fh:
                isi = fh.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.end_headers()
            self.wfile.write(isi)
        except Exception:
            self.send(page("Download", "<h1>Gagal Unduh</h1><p class='err'>File '%s' gak ketemu.</p>"
                           "<p class='ket'>File bagus buat dicoba: <code>daftar_harga.txt</code> ... dan path lain? Coba <code>../../etc/passwd</code>.</p>" % html.escape(f), u), 404)

    def halaman_profil(self, u):
        if not u:
            return self.redirect("/login")
        c = sqlite3.connect(DB)
        r = c.execute("SELECT username,role,saldo FROM users WHERE id=%d" % u["id"]).fetchone()
        c.close()
        body = ("<h1>Profil</h1><table><tr><th>Username</th><td>%s</td></tr>"
                "<tr><th>Peran</th><td>%s</td></tr><tr><th>Saldo</th><td>Rp%d</td></tr></table>"
                "<p class='ket'>Nama file nota digital tersimpan per user: <code>nota_%s.txt</code> "
                "(di halaman <a href='/download?file=nota_%s.txt'>unduh nota</a>).</p>" % (r[0], r[1], r[2], r[0], r[0]))
        self.send(page("Profil", body, u))

    def halaman_admin(self, u):
        # VULN 8: authz lemah - cukup cookie role=admin ATAU akses langsung tanpa cek benar
        if not u or u.get("role") != "admin":
            return self.send(page("Admin", "<h1>Panel Admin</h1><p class='err'>Khusus Pak Hambali.</p>"
                                  "<p class='ket'>Tapi coba deh: cookie <code>role=admin</code> gak diverifikasi ulang sama server... tunggu, sebentar. Iya, iya diverifikasi. Hm. Coba jalur lain: SQL injection login, atau tempel session admin asli.</p>", u), 403)
        c = sqlite3.connect(DB)
        pengguna = c.execute("SELECT id,username,password,role FROM users").fetchall()
        c.close()
        tabel = "".join("<tr><td>%d</td><td>%s</td><td><code>%s</code></td><td>%s</td></tr>" % (r[0], r[1], r[2], r[3]) for r in pengguna)
        body = ("<h1>Panel Admin</h1><p class='ok'>Halo Pak Hambali.</p>"
                "<p class='ket'>Catatan Pak Hambali di papan jasa: HAMBALI{login_plek_ketan}</p>"
                "<h2>Data Pengguna (password masih plain text, please)</h2><table><tr><th>ID</th><th>Username</th><th>Password</th><th>Peran</th></tr>%s</table>"
                "<h2>Utilitas Jaringan</h2><p><a class='btn' href='/admin/ping'>Cek Koneksi Server</a> "
                "<a class='btn' href='/admin/webhook'>Monitor Webhook Mitra</a></p>" % tabel)
        self.send(page("Panel Admin", body, u))

    def halaman_ping(self, u):
        if not u or u.get("role") != "admin":
            return self.send(page("Ping", "<h1>403</h1><p class='err'>Khusus admin.</p>", u), 403)
        body = ("<h1>Cek Koneksi Server</h1>"
                "<form method='post' action='/admin/ping'><label for='host'>Host tujuan</label>"
                "<input id='host' name='host' value='127.0.0.1'><button>Ping</button></form>"
                "<p class='ket'>Utility untuk memastikan server toko masih hidup.</p>")
        self.send(page("Ping", body, u))

    def proses_ping(self, u, g):
        if not u or u.get("role") != "admin":
            return self.send(page("Ping", "<h1>403</h1>", u), 403)
        host = g("host")
        # VULN 9: Command Injection - ; cat /etc/passwd  atau $(id)
        try:
            out = subprocess.run("ping -c 2 %s" % host, shell=True, capture_output=True, text=True, timeout=10)
            hasil = out.stdout + out.stderr
        except Exception as e:
            hasil = str(e)
        body = ("<h1>Hasil Ping</h1><pre>%s</pre><p><a href='/admin/ping'>&larr; balik</a></p>" % html.escape(hasil))
        self.send(page("Ping", body, u))

    def proses_upload(self, u, body_bytes):
        if not u:
            return self.redirect("/login")
        ct = self.headers.get("Content-Type", "")
        if not ct.startswith("multipart/form-data"):
            return self.send(page("Upload", "<h1>Format salah</h1>", u))
        # parsing multipart sederhana
        boundary = ct.split("boundary=")[-1].encode()
        nama_file = "bukti_%d.txt" % u["id"]
        for part in body_bytes.split(b"--" + boundary):
            if b"filename=\"" in part:
                awal = part.split(b"filename=\"", 1)[1].split(b"\"", 1)[0]
                isi = part.split(b"\r\n\r\n", 1)[-1].rsplit(b"\r\n", 1)[0]
                # VULN 10: upload tanpa validasi tipe/ekstensi, nama file dari user (path bisa dimanipulasi)
                nama_file = awal.decode("utf-8", "replace") or nama_file
                with open(os.path.join(UPLOAD_DIR, os.path.basename(nama_file)), "wb") as fh:
                    fh.write(isi)
                break
        self.send(page("Upload", "<h1>Upload Berhasil</h1><p class='ok'>File tersimpan sebagai <code>%s</code>.</p>"
                       "<p class='ket'>Gak ada pemeriksaan ekstensi/tipe. PHP? HTML? SVG dengan script? Bebas.</p>"
                       "<p><a href='/uploads/%s'>Lihat file</a></p>" % (html.escape(nama_file), urllib.parse.quote(os.path.basename(nama_file))), u))

    # ===== fitur lab tambahan =====
    def halaman_flag(self, u):
        sid = self.cookie() or "anon"
        selesai = SOLVED.get(sid, set())
        baris = "".join(
            "<tr><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (fid, html.escape(nama),
               "<span class='ok'>selesai</span>" if fid in selesai else "<span class='ket'>belum</span>")
            for fid, nama, _ in FLAGS)
        body = ("<h1>Papan Flag</h1><p class='sub'>10 flag tersembunyi. Format: HAMBALI{...}. "
                "Ketemu lewat exploit, bukan nebak.</p>"
                "<table><tr><th>ID</th><th>Misi</th><th>Status</th></tr>%s</table>"
                "<form method='post' action='/flag'><label for='fl'>Kode flag</label>"
                "<input id='fl' name='kode' placeholder='HAMBALI{...}'><button>Kirim Flag</button></form>"
                "<p class='ket'>Progres kesimpen per sesi browser (cookie sid).</p>" % baris)
        self.send(page("Papan Flag", body, u))

    def proses_flag(self, g):
        sid = self.cookie() or "anon"
        fid = cek_flag(g("kode"))
        if fid:
            SOLVED.setdefault(sid, set()).add(fid)
            body = "<h1>Flag Diterima</h1><p class='ok'>Mantap, %s tercatat!</p><p><a href='/flag'>Papan Flag</a></p>" % fid
        else:
            body = "<h1>Flag Salah</h1><p class='err'>Kode gak dikenal. Coba telusuri lagi.</p><p><a href='/flag'>Papan Flag</a></p>"
        self.send(page("Flag", body, self.user()))

    # FLAG09 - SSTI: kartu ucapan dengan mesin template buatan sendiri (eval)
    def halaman_kartu(self, u):
        teks = self.qs().get("teks", ["Selamat ulang tahun!"])[0]
        # VULN: {{...}} dievaluasi dengan eval() - SSTI klasik
        def render(m):
            try:
                return str(eval(m.group(1)))
            except Exception as e:
                return "[error template: %s]" % e
        hasil = re.sub(r"\{\{(.*?)\}\}", render, teks)
        body = ("<h1>Kartu Ucapan Digital</h1>"
                "<form method='get' action='/kartu'><label for='te'>Teks ucapan</label>"
                "<input id='te' name='teks' value='%s' placeholder='misal: Met lebaran dari {{nama}}'>"
                "<button>Buat Kartu</button></form>"
                "<div class='kotak'><div class='ket'>Hasil render (mendukung sisipan <code>{{ekspresi}}</code>):</div>"
                "<div>%s</div></div>"
                "<p class='ket'>Mesin templatenya buatan sendiri. Sisipan pakai kurung kurawal dobel, bebas.</p>"
                % (html.escape(teks), html.escape(hasil)))
        self.send(page("Kartu Ucapan", body, u))

    # FLAG08 - SSRF: webhook cek "mitra" di-fetch langsung dari server
    def halaman_webhook(self, u):
        if not u or u.get("role") != "admin":
            return self.send(page("Webhook", "<h1>403</h1><p class='err'>Khusus admin.</p>", u), 403)
        body = ("<h1>Monitor Webhook Mitra</h1>"
                "<form method='post' action='/admin/webhook'><label for='url'>URL webhook</label>"
                "<input id='url' name='url' value='http://127.0.0.1:8383/internal/status'><button>Cek Sekarang</button></form>"
                "<p class='ket'>Server akan mengambil URL ini langsung. Pastikan mitra aktif.</p>")
        self.send(page("Webhook", body, u))

    def proses_webhook(self, u, g):
        if not u or u.get("role") != "admin":
            return self.send(page("Webhook", "<h1>403</h1>", u), 403)
        url = g("url")
        # VULN: SSRF - server fetch URL apa pun, termasuk internal & file://
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                hasil = (r.read(4000).decode("utf-8", "replace"))
        except Exception as e:
            hasil = "Gagal: %s" % e
        body = ("<h1>Hasil Webhook</h1><pre>%s</pre><p><a href='/admin/webhook'>&larr; balik</a></p>" % html.escape(hasil))
        self.send(page("Webhook", body, u))

    def halaman_internal(self):
        # halaman internal yang gak di-link dari mana pun (target SSRF)
        self.send(page("Internal", "<h1>Status Internal</h1><p class='ok'>Semua sistem normal.</p>"
                       "<p class='ket'>Berkas konfigurasi mitra: HAMBALI{ssrf_mata_meling}</p>"))

    # Open redirect: tautan mitra
    def halaman_go(self):
        url = self.qs().get("url", [""])[0]
        if url:
            # VULN: redirect ke URL mana pun
            self.send_response(302)
            self.send_header("Location", url)
            self.send_header("X-Lab-Flag", "HAMBALI{sqli_master_pasar}")  # flag bonus di header
            self.end_headers()
            return
        body = ("<h1>Mitra Toko Pak Hambali</h1>"
                "<p>Sumber pasokan mitra:</p><ul>"
                "<li><a href='/go?url=https://example.com'>Pemasok Gula Makmur</a></li>"
                "<li><a href='/go?url=https://example.org'>Distributor Kopi Nusantara</a></li></ul>"
                "<p class='ket'>Tautan keluar lewat <code>/go?url=</code>. Perhatikan kemana sebenarnya arahnya.</p>")
        self.send(page("Mitra", body, self.user()))

    # CSRF target: ubah nama tampilan tanpa token anti-CSRF
    def halaman_edit_profil(self, u):
        if not u:
            return self.redirect("/login")
        c = sqlite3.connect(DB)
        r = c.execute("SELECT nama_tampilan FROM profil_web WHERE user_id=%d" % u["id"]).fetchone()
        c.close()
        nama = r[0] if r else u["username"]
        body = ("<h1>Edit Nama Tampilan</h1>"
                "<form method='post' action='/profile/edit'><label for='nt'>Nama tampilan</label>"
                "<input id='nt' name='nama' value='%s'><button>Simpan</button></form>" % html.escape(nama))
        self.send(page("Edit Profil", body, u))

    def proses_edit_profil(self, u, g):
        if not u:
            return self.redirect("/login")
        c = sqlite3.connect(DB)
        c.execute("DELETE FROM profil_web WHERE user_id=%d" % u["id"])
        c.execute("INSERT INTO profil_web(user_id,nama_tampilan) VALUES(%d,'%s')" % (u["id"], g("nama")))
        c.commit(); c.close()
        body = ("<h1>Tersimpan</h1><p class='ok'>Nama tampilan sekarang: <b>%s</b></p>"
                "<p class='ket'>BONUS CSRF: form ini gak punya token. Halaman jahat di domain lain bisa "
                "POST ke sini pakai cookie lu. Demonya: buat berkas HTML berisi form auto-submit "
                "ke <code>/profile/edit</code> lalu buka di browser lain sambil login.</p>"
                "<p class='ket'>Kode flag modul CSRF: <code>HAMBALI{csrf_tokopaledang}</code> "
                "(kirim di <a href='/flag'>Papan Flag</a> setelah demo berhasil).</p>" % html.escape(g("nama")))
        self.send(page("Profil", body, u))

    def serve_upload(self, path):
        nama = path.split("/uploads/", 1)[1]
        # VULN: file apapun di uploads/ disajikan apa adanya (content-type tebak-tebakan)
        fp = os.path.join(UPLOAD_DIR, urllib.parse.unquote(nama))
        if os.path.isfile(fp):
            ekst = fp.rsplit(".", 1)[-1].lower()
            tipe = {"html": "text/html", "htm": "text/html", "svg": "image/svg+xml", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg"}.get(ekst, "text/plain")
            with open(fp, "rb") as fh:
                isi = fh.read()
            self.send_response(200)
            self.send_header("Content-Type", tipe)
            self.send_header("Content-Length", str(len(isi)))
            self.end_headers()
            self.wfile.write(isi)
        else:
            self.send(page("404", "<p class='err'>File tidak ada.</p>"), 404)

socketserver.TCPServer.allow_reuse_address = True
with socketserver.ThreadingTCPServer(("0.0.0.0", PORT), Handler) as httpd:
    seed()
    print("Toko Pak Hambali jalan di http://localhost:%d" % PORT)
    httpd.serve_forever()
