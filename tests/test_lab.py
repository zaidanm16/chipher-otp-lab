"""Uji dua pasangan lewat TCP loopback. Seluruh data lab bersifat sementara."""
from contextlib import contextmanager
from pathlib import Path
import json
import socketserver
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

from plain import client as pc, server as ps
from secure import client as sc, server as ss


@contextmanager
def serve(handler):
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as app:
        if handler is ss.Handler:
            app.key = ss.load_key()
        worker = Thread(target=app.serve_forever, args=(0.03,), daemon=True)
        worker.start()
        try:
            yield app.server_address
        finally:
            app.shutdown()
            worker.join()


class Lab(TestCase):
    def setUp(self):
        for module in (sc, ss):
            folder = Path(self.enterContext(TemporaryDirectory()))
            self.enterContext(patch.object(module, "PRIVATE", folder))
            self.enterContext(patch.object(module, "KEY", folder / "lab.key"))
        sc.init()
        ss.KEY.write_bytes(sc.KEY.read_bytes())
        self.addr = self.enterContext(serve(ss.Handler))

    def test_plain_replay(self):
        data = pc.make_frame()
        self.assertIn(b"123456", data)
        with serve(ps.Handler) as addr:
            self.assertEqual([pc.send(addr, data) for _ in range(2)], ["ACCEPTED"] * 2)

    def test_restart(self):
        data = sc.make_frame()
        self.assertEqual(sc.send(self.addr, data), "ACCEPTED")
        with serve(ss.Handler) as new:
            self.assertEqual(sc.send(new, data), "REPLAY")

    def test_modified_does_not_consume_seq(self):
        data = sc.make_frame()
        self.assertEqual(sc.send(self.addr, sc.modified(data)), "INVALID_TAG")
        self.assertEqual(sc.send(self.addr, data), "ACCEPTED")

    def test_expired(self):
        self.assertEqual(sc.send(self.addr, sc.make_frame(age=120)), "EXPIRED")

    def test_future(self):
        self.assertEqual(sc.send(self.addr, sc.make_frame(age=-120)), "FUTURE")

    def test_wrong_key(self):
        sc.KEY.write_bytes(sc.AESGCM.generate_key(bit_length=128))
        self.assertEqual(sc.send(self.addr, sc.make_frame()), "INVALID_TAG")

    def test_bad_frame(self):
        for data in [b"{}\n", b"???\n", b"x" * 4096 + b"\n"]:
            self.assertEqual(sc.send(self.addr, data), "INVALID_FORMAT")

    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError):
            sc.init()

    def test_no_counter_reset(self):
        (sc.PRIVATE / "sender.db").unlink()
        with self.assertRaises(sc.sqlite3.OperationalError):
            sc.make_frame()

    def test_distinct_nonce(self):
        values = {json.loads(sc.make_frame())["nonce"] for _ in range(100)}
        self.assertEqual(len(values), 100)
