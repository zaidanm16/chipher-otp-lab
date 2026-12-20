"""Client OTP dummy untuk lab pribadi."""
import argparse
import json

import socket
import time

def make_frame():
    message = {"otp": "123456", "timestamp": int(time.time())}
    return json.dumps(message).encode() + b"\n"


def send(address, frame):
    with socket.create_connection(address, timeout=5) as conn:
        conn.sendall(frame)
        with conn.makefile("rb") as reply:
            return reply.readline(64).decode().strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1", help="IP server lab")
    parser.add_argument("case", nargs="?", default="normal", choices=["normal", "replay"])
    args = parser.parse_args()
    frame = make_frame()
    print("Kirim", frame.decode().strip())
    # Replay mengirim baris yang sama persis melalui dua koneksi.
    for attempt in range(2 if args.case == "replay" else 1):
        status = send((args.host, 5000), frame)
        print(f"Kirim {attempt + 1} | {status}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Gagal menjalankan client. {exc}")
