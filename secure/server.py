"""Server TCP. Satu baris JSON per koneksi."""
import argparse
from datetime import datetime, timezone
import logging
import socketserver
import json
import time
import sqlite3
from contextlib import closing
from pathlib import Path
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PRIVATE = Path(__file__).resolve().parent / "private"
KEY = PRIVATE / "lab.key"
AAD = b"CipherOTP/v1"


def load_key():
    key = KEY.read_bytes()
    if len(key) != 16:
        raise ValueError("Kunci lab harus 16 byte.")
    return key


def remember(seq):
    with closing(sqlite3.connect(PRIVATE / "receiver.db")) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS received (seq INTEGER PRIMARY KEY)")
        result = db.execute("INSERT OR IGNORE INTO received VALUES (?)", (seq,))
        return result.rowcount == 1


def verify(frame, key):
    wire = json.loads(frame)
    nonce = bytes.fromhex(wire["nonce"])
    if len(nonce) != 12:
        raise ValueError
    sealed = bytes.fromhex(wire["sealed"])
    body = AESGCM(key).decrypt(nonce, sealed, AAD)
    msg = json.loads(body)
    otp = msg["otp"]
    if not (isinstance(otp, str) and len(otp) == 6 and otp.isascii() and otp.isdigit()):
        raise ValueError
    if type(msg["timestamp"]) is not int:
        raise ValueError
    seq = msg["seq"]
    if type(seq) is not int or not 1 <= seq < 2**63 or seq != int.from_bytes(nonce, "big"):
        raise ValueError
    age = int(time.time()) - msg["timestamp"]
    if age > 60:
        return "EXPIRED", None
    if age < -5:
        return "FUTURE", None
    if not remember(seq):
        return "REPLAY", None
    return "ACCEPTED", msg


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(5)
        ip, port = self.client_address
        msg = None
        try:
            frame = self.rfile.readline(4096 + 1)
            received = datetime.now(timezone.utc).isoformat(timespec="seconds")
            if len(frame) > 4096 or not frame.endswith(b"\n"):
                raise ValueError
            status, msg = verify(frame, self.server.key)
        except InvalidTag:
            status = "INVALID_TAG"
        except (ValueError, KeyError, TypeError, RecursionError):
            status = "INVALID_FORMAT"
        except (sqlite3.Error, OSError):
            status = "IO_ERROR"

        logging.info("%s %s:%s %s", "secure", ip, port, status)
        if msg is not None:
            print(f"  Diterima {received} | OTP dummy {msg['otp']} | "
                  f"dikirim {msg['timestamp']} | seq {msg.get('seq', '-')}", flush=True)
        try:
            self.wfile.write((status + "\n").encode())
        except OSError:
            pass


def setup_log():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler("secure-server.log")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    setup_log()
    try:
        with socketserver.TCPServer((args.host, 5001), Handler) as server:
            server.key = load_key()
            print("Server", "secure", server.server_address, "| Ctrl+C untuk berhenti")
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Periksa IP, port dan private/lab.key. {exc}")
