# Topologi dan posisi Wireshark

Jalankan Wireshark di dalam VM client. Pilih kartu jaringan yang memiliki IP 192.168.56.20. Di titik ini kamu bisa melihat permintaan yang keluar dan balasan yang masuk.

![Topologi](Topologi.png)

## Kenapa cukup satu laptop?

Satu anggota menjalankan kedua VM pada jaringan host-only yang sama, lalu berbagi layar saat meeting. Dua anggota lain bisa mengikuti demo dari lokasi berbeda. Meeting berjalan di host, sedangkan trafik OTP tetap di jaringan virtual.

## Temukan adapter yang benar

Di Linux, jalankan ip route get 192.168.56.10. Cari nama setelah dev dan IP setelah src. Jika muncul dev enp0s8 src 192.168.56.20, pilih enp0s8. Di Windows, jalankan ipconfig dan cocokkan alamat IPv4 dengan adapter di Wireshark. Nama adapter bisa berbeda.

## Kalau hanya latihan di satu sistem operasi

Tanpa --host, program memakai 127.0.0.1. Pilih lo di Linux atau adapter loopback Npcap di Windows. Untuk dua VM gunakan --host seperti halaman 3. Wi-Fi fisik laptop tidak membawa trafik host-only ini.

# Mulai dengan uv

Ekstrak CipherOTP-uv.zip. Masuk ke folder CipherOTP-uv yang berisi pyproject.toml. Semua perintah dijalankan dari folder ini. Untuk lab dua VM, lakukan langkah 1 dan 2 pada kedua VM saat koneksi internet masih tersedia.

## 01   Pasang uv sesuai sistem operasi

Arch Linux atau Arch di WSL

```
sudo pacman -S uv
```

Windows PowerShell

```
winget install --id astral-sh.uv -e
```

Linux lain dengan curl

```
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Buka ulang terminal setelah instalasi, masuk lagi ke folder proyek dan cek dengan uv --version. Jika uv sudah tersedia, langsung ke langkah berikutnya.

## 02   Siapkan Python dan library proyek

```
uv sync
```

uv membaca pyproject.toml, memilih Python 3.12 atau lebih baru, membuat .venv dan memasang cryptography. Sinkronisasi pertama menghasilkan uv.lock. Simpan file itu bersama proyek. Perintah uv run otomatis memakai environment proyek. Kamu tidak perlu mengaktifkan .venv secara manual.

```
uv run python -m unittest discover -s tests -v
```

Targetnya 10 tes dan status OK. Tes memakai data sementara. Untuk dua VM, lanjut ke halaman 3. Untuk latihan mandiri, gunakan langkah 3 di bawah.

## 03   Latihan lokal dengan dua terminal

Terminal 1 menjalankan server. Di terminal 2 kirim pesan. Jalankan satu pasangan per sesi. Untuk secure, jalankan init sekali sebelum membuka server. Lewati init bila kunci dan database client sudah tersedia.

```
uv run plain/server.py
```

```
uv run plain/client.py replay
```

Hentikan server plain dengan Ctrl+C. Untuk secure, urutannya init, server, lalu client.

```
uv run secure/client.py init
```

```
uv run secure/server.py
```

```
uv run secure/client.py replay
```

# Menyiapkan lab dua VM

Contoh IP menggunakan subnet /24. Sesuaikan jika berbeda. Buka terminal dari folder proyek dan gunakan Python 3.12 atau lebih baru. Semua perintah memakai OTP dummy.

## 01   Hubungkan kedua VM

Di VirtualBox, pilih Host-only Adapter dengan nama jaringan yang sama pada kedua VM. Pastikan IP server 192.168.56.10 dan IP client 192.168.56.20. Sinkronkan jam. Jika firewall aktif, izinkan TCP 5000 dan 5001 dari IP client saja di adapter lab.

## 02   Siapkan versi secure sebelum merekam

Pastikan uv sync dan tes di halaman 2 sudah berhasil pada kedua VM. Jika sudah beralih ke host-only, jalankan dari folder yang sama. Gunakan kunci baru khusus lab dua VM.

Hanya di client, jalankan perintah ini satu kali.

```
uv run secure/client.py init
```

Salin hanya secure/private/lab.key ke jalur yang sama di VM server lewat media privat. Buat folder private di server jika perlu. Batasi izin file, hapus salinan perantara dan jangan tampilkan isinya. sender.db tetap di client. Jangan menjalankan init lagi di server.

## 03   Jalankan server di dua terminal VM server

```
uv run plain/server.py --host 192.168.56.10
```

```
uv run secure/server.py --host 192.168.56.10
```

Di sisi server, --host menentukan alamat lokal tempat program menerima koneksi. Di sisi client, --host adalah tujuan. Keduanya memakai IP server. Hentikan layanan dengan Ctrl+C setelah capture selesai.

## 04   Mulai capture dari VM client

Buka Wireshark sebelum mengirim pesan. Pilih adapter pada halaman 1. Mulai sesi plain dahulu, lalu sesi secure. Halaman 8 berisi perintah client, filter dan daftar bukti.

# Plain   /   client.py

Soal 2    •    Pengirim pesan tanpa enkripsi    •    TCP 5000

## 01–06   Library bawaan

argparse membaca pilihan yang diketik saat program dijalankan. json mengubah data Python menjadi teks. socket membuka koneksi jaringan. time menyediakan waktu kirim.

## 08–10   make_frame() menyusun satu pesan

```
message = {"otp": "123456", "timestamp": int(time.time())}
return json.dumps(message).encode() + b"\n"
```

OTP disimpan sebagai string agar angka nol di depan tetap utuh. int(time.time()) menghasilkan detik Unix. json.dumps membuat teks JSON, lalu encode mengubahnya menjadi byte UTF-8. Tambahan baris baru menandai akhir pesan.

TCP mengalirkan byte. Satu operasi kirim bisa tiba dalam beberapa segmen. Batas pesan di aplikasi ini ditentukan oleh karakter baris baru, bukan jumlah paket di Wireshark.

## 13–17   send() mengirim dan menunggu jawaban

```
with socket.create_connection(address, timeout=5) as conn:
    conn.sendall(frame)
    with conn.makefile("rb") as reply:
        return reply.readline(64).decode().strip()
```

address berisi IP dan port server. Batas waktu operasi socket lima detik. sendall mencoba mengirim seluruh byte. makefile dalam mode rb menyediakan pembaca biner. readline membaca balasan hingga baris baru atau 64 byte, decode mengubahnya menjadi teks, strip membuang spasi tepi. Blok with menutup sumber daya saat selesai.

## 20–30   main() memilih normal atau replay

```
for attempt in range(2 if args.case == "replay" else 1):
    status = send((args.host, 5000), frame)
    print(f"Kirim {attempt + 1} | {status}")
```

Baris 25 membuat frame satu kali sebelum perulangan. Normal memanggil send sekali. Replay memanggilnya dua kali dengan byte identik. Setiap panggilan membuat koneksi TCP sendiri. IP tujuan berasal dari --host dan port 5000 ditetapkan di kode.

## 33–37   Titik masuk program

Pemeriksaan __name__ mencegah main berjalan saat file diimpor oleh tes. Jika koneksi gagal, SystemExit menampilkan alasan singkat. Dua ACCEPTED saat replay menunjukkan bahwa server plain menerima salinan pesan.

# Plain   /   server.py

Soal 2    •    Penerima pesan dan pencatatan koneksi    •    TCP 5000

## 01–06 dan 50–62   Membuka port server

argparse membaca IP lokal. socketserver.TCPServer menghubungkan alamat dan port 5000 dengan Handler. serve_forever menunggu koneksi satu per satu. Setiap koneksi memicu handle(). Ctrl+C menghentikan server. Blok with menutup socket.

```
with socketserver.TCPServer((args.host, 5000), Handler) as server:
    print("Server", "plain", server.server_address, "| Ctrl+C untuk berhenti")
    server.serve_forever()
```

## 19–29   Membaca satu permintaan

```
frame = self.rfile.readline(4096 + 1)
received = datetime.now(timezone.utc).isoformat(timespec="seconds")
if len(frame) > 4096 or not frame.endswith(b"\n"):
    raise ValueError
status, msg = verify(frame)
```

client_address memberi IP dan port sumber client. Port sumber biasanya berubah ketika client membuka koneksi baru. Waktu terima dicatat dalam UTC setelah pembacaan. Server membaca hingga 4097 byte supaya pesan yang melampaui batas 4096 byte dapat ditolak. Baris tanpa penutup juga ditolak.

## 09–16   verify() memeriksa format

```
msg = json.loads(frame)
otp = msg["otp"]
if not (isinstance(otp, str) and len(otp) == 6 and otp.isascii() and otp.isdigit()):
    raise ValueError
if type(msg["timestamp"]) is not int:
    raise ValueError
```

json.loads menguraikan JSON. Kode OTP harus berupa enam digit ASCII. Timestamp harus bilangan bulat. Di sini server belum memeriksa umur pesan, asal pesan atau apakah OTP sudah pernah diterima. Pesan lama yang formatnya benar tetap diterima.

## 30–47   Menampilkan hasil dan membalas client

Kesalahan format menghasilkan INVALID_FORMAT. Kesalahan baca menghasilkan IO_ERROR. setup_log mengirim waktu log, IP, port dan status ke terminal serta plain-server.log. Baris 36–38 mencetak OTP dummy dan waktu hanya ketika msg berisi pesan yang lolos.

Balasan berisi status dan baris baru. Jika client sudah menutup koneksi, kegagalan menulis balasan diabaikan. Karena permintaan masih berupa teks biasa, penerima capture bisa membaca OTP dari Follow TCP Stream.

# Secure   /   client.py

Soal 4    •    Membuat kunci, menyimpan nomor urut dan mengenkripsi    •    TCP 5001

## 01–32   init() dan load_key()

Path menghitung lokasi private relatif terhadap file program. AESGCM.generate_key membuat kunci 128 bit atau 16 byte. O_EXCL mencegah penimpaan file lama. Pada POSIX, 0700 membatasi folder dan 0600 membatasi file untuk pemilik. load_key memeriksa panjang kunci. AAD berisi label protokol tetap yang ikut diverifikasi oleh kedua pihak.

## 35–39   next_sequence() mencadangkan nomor

```
path = (PRIVATE / "sender.db").as_uri() + "?mode=rw"
with closing(sqlite3.connect(path, uri=True)) as db, db:
    return db.execute("UPDATE counter SET seq=seq+1 RETURNING seq").fetchone()[0]
```

init membuat counter bernilai 0 di sender.db. UPDATE menaikkan angka dan RETURNING mengambil hasil pada operasi yang sama. Transaksi disimpan sebelum enkripsi. mode=rw mengharuskan database sudah ada. Nomor boleh terlewat saat proses berhenti, tetapi tidak boleh dipakai ulang untuk enkripsi dengan kunci yang sama.

## 42–50   make_frame() melindungi isi pesan

```
msg = {"otp": otp, "timestamp": int(time.time()) - age}
msg["seq"] = next_sequence()
nonce = msg["seq"].to_bytes(12, "big")
body = json.dumps(msg).encode()
sealed = AESGCM(load_key()).encrypt(nonce, body, AAD)
# cryptography menambahkan tag 16 byte di ujung ciphertext.
wire = {"nonce": nonce.hex(), "sealed": sealed.hex()}
return json.dumps(wire).encode() + b"\n"
```

body adalah plaintext yang berisi OTP, waktu, dan seq. Nonce dibuat dari seq dalam 12 byte, urutan byte terbesar lebih dulu. AES-GCM menghasilkan ciphertext dan tag autentikasi 16 byte dalam sealed. hex hanya menyajikan byte sebagai teks JSON. Nonce terlihat, sehingga nomor urut juga bisa diketahui. Kunci tidak dikirim.

## 53–66   send() dan modified()

send memakai alur TCP yang sama dengan plain. Untuk tes tamper, modified mengubah satu bit byte pertama data uji lokal. Tag lama tidak lagi cocok, sehingga server menolak pesan. Ini simulasi pada data dummy milik kelompok.

## 69–92   Menjalankan skenario

init berhenti setelah persiapan. expired memundurkan timestamp 120 detik. replay mengirim frame yang sama dua kali tanpa mengenkripsi ulang. main melaporkan kesalahan koneksi, kunci atau SQLite. Gunakan satu client pengirim per kunci. Jika counter hilang atau VM kembali ke snapshot lama, buat lab baru dengan kunci baru.

# Secure   /   server.py

Soal 4    •    Memeriksa keaslian, umur dan pengulangan pesan    •    TCP 5001

## 01–23 dan 92–105   Memulai layanan

Server membuka port 5001 lalu memuat kunci 16 byte dari lab.key ke server.key. Kunci dibaca sekali saat program dijalankan. Kedua pihak harus memiliki kunci dan label AAD yang sama. Server memakai Handler untuk setiap koneksi.

## 33–48   verify() memeriksa tag sebelum membaca OTP

```
sealed = bytes.fromhex(wire["sealed"])
body = AESGCM(key).decrypt(nonce, sealed, AAD)
msg = json.loads(body)
```

Server mengubah heksadesimal menjadi byte. Panjang nonce harus 12 byte. decrypt hanya mengembalikan plaintext jika autentikasi berhasil. Kesalahan kunci, tag, ciphertext atau AAD bisa menyebabkan InvalidTag. Setelah itu server memeriksa format OTP, tipe timestamp, rentang seq dan kecocokan seq dengan nonce.

## 49–56   Menghitung umur pesan

```
if age > 60:
    return "EXPIRED", None
if age < -5:
    return "FUTURE", None
if not remember(seq):
    return "REPLAY", None
```

Jika umur lebih dari 60 detik, hasilnya EXPIRED. Waktu kirim lebih dari lima detik di masa depan menghasilkan FUTURE. Pesan yang lolos baru diperiksa terhadap riwayat. Salinan yang sudah kedaluwarsa akan memperoleh EXPIRED lebih dulu.

## 26–30   remember() mendeteksi replay

```
db.execute("CREATE TABLE IF NOT EXISTS received (seq INTEGER PRIMARY KEY)")
result = db.execute("INSERT OR IGNORE INTO received VALUES (?)", (seq,))
return result.rowcount == 1
```

seq adalah primary key di receiver.db. Penyisipan pertama menambah satu baris. Duplikat diabaikan dan menghasilkan rowcount nol. Server mengembalikan REPLAY walaupun tag valid. Database tetap ada setelah restart. Nomor yang belum pernah diterima boleh datang tidak berurutan selama waktunya valid.

## 59–89   Mencatat keputusan dan mengirim status

Handler membatasi panjang dan waktu baca seperti server plain. Kegagalan verifikasi dicatat sebagai INVALID_TAG, kesalahan format sebagai INVALID_FORMAT dan gangguan baca atau SQLite sebagai IO_ERROR. secure-server.log menyimpan status. Hanya pesan yang diterima menampilkan OTP di terminal.

# Wireshark   /   Bukti pengujian

Ambil dua capture terpisah di VM client. Gunakan perintah berikut pada terminal client. Filter capture dimasukkan sebelum merekam. Filter tampilan digunakan setelah paket masuk.

## 01   Plain • Simpan sebagai plaintext.pcapng

Capture filter  →  tcp port 5000

```
uv run plain/client.py --host 192.168.56.10
```

```
uv run plain/client.py replay --host 192.168.56.10
```

Display filter untuk melihat data menuju server

```
tcp.dstport == 5000 && tcp.len > 0
```

Klik kanan paket data, lalu Follow → TCP Stream. Cari field otp dan timestamp. Ambil minimal tiga gambar relevan, yaitu handshake SYN, SYN-ACK dan ACK dalam satu tampilan, paket data dengan IP serta port, dan isi stream. Hapus filter tampilan untuk melihat handshake.

## 02   Secure • Simpan sebagai encrypted.pcapng

Capture filter  →  tcp port 5001

```
uv run secure/client.py --host 192.168.56.10
```

```
uv run secure/client.py replay --host 192.168.56.10
```

```
uv run secure/client.py tamper --host 192.168.56.10
```

```
uv run secure/client.py expired --host 192.168.56.10
```

Display filter untuk melihat data menuju server

```
tcp.dstport == 5001 && tcp.len > 0
```

Cari nonce dan sealed. Isi OTP tidak muncul sebagai field teks. Untuk melihat balasan, gunakan tcp.port == 5001 && tcp.len > 0. Ambil gambar status di terminal dan stream. Jangan menampilkan file kunci.

## 03   Buktikan replay dengan dua stream

Bandingkan dua koneksi yang dibuat oleh satu perintah replay. Pilih masing-masing lewat Follow → TCP Stream. Catat indeks tcp.stream, port sumber, nomor frame dan jawaban. Kedua permintaan harus memuat nonce dan sealed yang sama. Harapkan ACCEPTED lalu REPLAY. Retransmisi TCP biasa terjadi dalam koneksi yang sama.

# Catatan untuk presentasi

Gunakan halaman ini untuk mencocokkan bukti lab dan menjelaskan alasan di balik hasilnya.

## Kenapa hasil plain dan secure berbeda?

Di plain, server hanya memeriksa bentuk data. Di secure, server memeriksa integritas isi pesan, kemudian waktu kirim dan riwayat nomor pesan. Enkripsi menjaga isi OTP tetap rahasia. Pemeriksaan tag mendeteksi perubahan. Database membantu menolak salinan asli yang tag-nya masih valid.

## Apa yang perlu dicatat saat demo?

Plain normal dan replay  /  Catat field OTP, waktu kirim, IP, port dan kedua balasan ACCEPTED. Bandingkan dua stream replay dengan stream normal secara terpisah.

Secure normal  /  Tunjukkan nonce dan sealed di Wireshark serta OTP dummy yang muncul di terminal server. Status yang diharapkan adalah ACCEPTED.

Secure replay  /  Tunjukkan dua permintaan identik dan keputusan yang berbeda. Cocokkan port sumber dengan log server.

Secure tamper  /  Tunjukkan INVALID_TAG di terminal dan log. Secure expired  /  Tunjukkan EXPIRED meskipun pesan dibuat dengan kunci yang benar.

## Apa yang belum dilindungi?

IP, port, ukuran data dan balasan status masih terlihat. Balasan tidak diautentikasi. Aplikasi ini menyimulasikan pengiriman OTP, bukan login. Angka 123456 yang dikirim lagi sebagai pesan baru dengan seq berbeda dapat diterima. Kunci bersama tidak membuktikan siapa pengguna di depan perangkat.

## Jika layar Wireshark kosong

Cek apakah --host benar-benar menunjuk IP server lab. Pastikan adapter yang dipilih memiliki IP client. Hapus filter tampilan yang tertinggal dari Follow TCP Stream. Mulai ulang capture sebelum mengulang perintah. Jika koneksi gagal, periksa IP, firewall, dan apakah server berjalan.

## Rujukan dan ruang lingkup

Nomor baris merujuk ke empat file Python di ZIP ini. Alamat IP adalah contoh lab. Semua hasil di panduan merupakan target demonstrasi, bukan rekaman VM kelompok.

```
wireshark.org/docs/wsug_html_chunked/ChAdvFollowStreamSection.html
```

```
cryptography.io/en/latest/hazmat/primitives/aead/
```

## Narasi demo sekitar lima menit termasuk praktik

**Menit 0–2 • Buka client.py dan server.py**

“Saya Zaidan, bagian saya membuat aplikasi pengirim dan penerima OTP. Di layar kiri ada server dan di kanan ada client. Di versi awal, client mengirim angka 123456 dan waktu kirim. Setelah saya jalankan, server menampilkan alamat pengirim, port, dan waktu terima. Sekarang saya kirim pesan yang sama dua kali. Dua-duanya diterima. Dari sini kita bisa lihat kenapa perlu ada pemeriksaan tambahan.”

Jalankan uv run plain/client.py lalu uv run plain/client.py replay. Beri waktu anggota 2 menunjukkan isi paket.

**Menit 2–3 • Buka make_frame di secure/client.py dan verify di secure/server.py**

“Di versi kedua, saya memakai AES-GCM. Data yang dienkripsi mencakup OTP, waktu kirim, dan nomor urut. Setiap pesan baru mendapat nomor baru. Nomor ini juga saya pakai untuk membuat nonce. Kunci dibuat terpisah dan tidak ditulis di program. Server baru menampilkan OTP setelah semua pemeriksaan berhasil.”

**Menit 3–5 • Tunjukkan empat perintah secure**

“Pesan pertama diterima. Sekarang saya ulangi pengiriman dengan isi yang persis sama. Tag-nya masih valid, tapi server mengenali nomor yang sudah tercatat. Itu sebabnya muncul REPLAY. Berikutnya saya ubah satu byte. Kali ini muncul INVALID_TAG karena isi pesan sudah berubah. Terakhir, saya kirim pesan dengan waktu dua menit lalu. Batas kita satu menit, jadi hasilnya EXPIRED.”

### Catatan penggunaan AI

Sesuaikan dengan pekerjaan nyata kelompok. Contoh pernyataan awal berikut dapat dilengkapi setelah pengujian.

“ChatGPT membantu menyusun rancangan, kode awal Python, skenario uji, pengujian lokal otomatis, dan draf penjelasan Soal 2 serta 4. Kelompok melakukan pemeriksaan berikut …”

### Rujukan teknis

- Python Software Foundation, [socketserver](https://docs.python.org/3/library/socketserver.html) dan [sqlite3](https://docs.python.org/3/library/sqlite3.html).
- Python Cryptographic Authority, [AESGCM](https://cryptography.io/en/latest/hazmat/primitives/aead/#cryptography.hazmat.primitives.ciphers.aead.AESGCM).
- [Rilis Python](https://www.python.org/downloads/) dan [cryptography di PyPI](https://pypi.org/project/cryptography/51.0.1/).

Rujukan teknis ini terpisah dari kajian literatur Soal 5.
