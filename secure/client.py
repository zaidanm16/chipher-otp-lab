"""Client OTP dummy untuk lab pribadi."""
import argparse
import json
import socket
import time
import os
from pathlib import Path
import sqlite3
from contextlib import closing
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PRIVATE = Path(__file__).resolve().parent / "private"
KEY = PRIVATE / "lab.key"
AAD = b"CipherOTP/v1"


def init():
    """Buat kunci dan penghitung sekali saja, pada client."""
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    with os.fdopen(os.open(KEY, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        f.write(AESGCM.generate_key(bit_length=128))
    with closing(sqlite3.connect(PRIVATE / "sender.db")) as db:
        db.execute("CREATE TABLE counter (seq INTEGER NOT NULL)")
        db.execute("INSERT INTO counter VALUES (0)")
        db.commit()


def load_key():
    key = KEY.read_bytes()
    if len(key) != 16:
        raise ValueError("Kunci lab harus 16 byte.")
    return key


def next_sequence():
    # Simpan sebelum enkripsi. Jika client mati, nomor boleh terlewat.
    path = (PRIVATE / "sender.db").as_uri() + "?mode=rw"
    with closing(sqlite3.connect(path, uri=True)) as db, db:
        return db.execute("UPDATE counter SET seq=seq+1 RETURNING seq").fetchone()[0]


def make_frame(otp="123456", age=0):
    msg = {"otp": otp, "timestamp": int(time.time()) - age}
    msg["seq"] = next_sequence()
    nonce = msg["seq"].to_bytes(12, "big")
    body = json.dumps(msg).encode()
    sealed = AESGCM(load_key()).encrypt(nonce, body, AAD)
    # cryptography menambahkan tag 16 byte di ujung ciphertext.
    wire = {"nonce": nonce.hex(), "sealed": sealed.hex()}
    return json.dumps(wire).encode() + b"\n"


def send(address, frame):
    with socket.create_connection(address, timeout=5) as conn:
        conn.sendall(frame)
        with conn.makefile("rb") as reply:
            return reply.readline(64).decode().strip()


def modified(frame):
    # Ubah satu byte data uji lokal, tanpa membuat tag baru.
    wire = json.loads(frame)
    data = bytearray.fromhex(wire["sealed"])
    data[0] ^= 1
    wire["sealed"] = data.hex()
    return json.dumps(wire).encode() + b"\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1", help="IP server lab")
    parser.add_argument("case", nargs="?", default="normal",
                        choices=["init", "normal", "replay", "tamper", "expired"])
    args = parser.parse_args()
    if args.case == "init":
        init()
        print("Kunci dibuat di private/lab.key. Jaga sender.db tetap di client.")
        return
    frame = make_frame(age=120 if args.case == "expired" else 0)
    if args.case == "tamper":
        frame = modified(frame)
    # Replay mengirim baris yang sama persis melalui dua koneksi.
    for attempt in range(2 if args.case == "replay" else 1):
        status = send((args.host, 5001), frame)
        print(f"Kirim {attempt + 1} | {status}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise SystemExit(f"Gagal menjalankan client. {exc}")
