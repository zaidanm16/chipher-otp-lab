"""Server TCP. Satu baris JSON per koneksi."""
import argparse
from datetime import datetime, timezone
import logging
import socketserver
import json


def verify(frame):
    msg = json.loads(frame)
    otp = msg["otp"]
    if not (isinstance(otp, str) and len(otp) == 6 and otp.isascii() and otp.isdigit()):
        raise ValueError
    if type(msg["timestamp"]) is not int:
        raise ValueError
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
            status, msg = verify(frame)
        except (ValueError, KeyError, TypeError, RecursionError):
            status = "INVALID_FORMAT"
        except OSError:
            status = "IO_ERROR"

        logging.info("%s %s:%s %s", "plain", ip, port, status)
        if msg is not None:
            print(f"  Diterima {received} | OTP dummy {msg['otp']} | "
                  f"dikirim {msg['timestamp']}", flush=True)
        try:
            self.wfile.write((status + "\n").encode())
        except OSError:
            pass


def setup_log():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler("plain-server.log")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    setup_log()
    try:
        with socketserver.TCPServer((args.host, 5000), Handler) as server:
            print("Server", "plain", server.server_address, "| Ctrl+C untuk berhenti")
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Periksa IP dan port. {exc}")
