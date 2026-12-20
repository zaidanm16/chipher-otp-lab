# CipherOTP • Panduan uv

Buka [panduan PDF](Panduan-CipherOTP-uv.pdf) atau [penjelasan kode](PENJELASAN.md). Diagram dapat diedit di Excalidraw.

![Topologi](Topologi.png)

## Mulai dengan uv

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


## Wireshark   /   Bukti pengujian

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


## Catatan

- Jangan kirim .venv atau secure/private kepada anggota lain. Jika counter hilang atau kembali ke snapshot lama, gunakan lab bersih dengan kunci baru. Pakai satu pengirim per kunci.
- Saat offline setelah uv sync berhasil, contoh perintah yang menghindari sinkronisasi ulang adalah `uv run --no-sync secure/server.py --host 192.168.56.10`. Gunakan hanya jika dependency sudah lengkap.
- Jika hanya ingin mencoba plain, jalankan `uv run --no-project plain/server.py` dan `uv run --no-project plain/client.py replay` dengan Python yang tersedia.
- Uji lokal memakai Python 3.12.16 dan cryptography 50.0.0 yang tersedia. Target 51.0.1 belum diuji karena PyPI tidak terjangkau saat penyusunan. ZIP tidak menyertakan uv.lock.
- [Instalasi uv](https://docs.astral.sh/uv/getting-started/installation/) dan [sinkronisasi proyek](https://docs.astral.sh/uv/concepts/projects/sync/).
