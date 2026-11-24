"""Contract tests for the HTTP wrapper. Uses an ephemeral port, no fixed 8080."""

from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from fmilab.api import Handler

FMU_DIR = Path(__file__).resolve().parent.parent / "fmus" / "2.0"
BALL = FMU_DIR / "BouncingBall.fmu"


@unittest.skipUnless(BALL.exists(), "missing FMUs; run: python3 tools/fetch_fmus.py")
class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def call(self, path: str, payload: dict | None = None) -> tuple[int, dict]:
        data = None if payload is None else json.dumps(payload).encode()
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            headers={"Content-Type": "application/json"} if data else {},
            method="POST" if data else "GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read())

    def test_health(self) -> None:
        code, body = self.call("/health")
        self.assertEqual(code, 200)
        self.assertIn("BouncingBall", body["models"])

    def test_simulate_returns_series(self) -> None:
        code, body = self.call("/simulate", {"model": "BouncingBall", "stop": 1.0, "step": 0.25, "params": {"e": 0.6}})
        self.assertEqual(code, 200)
        self.assertEqual(body["outputs"], ["h", "v"])
        self.assertEqual(body["steps"], 5)
        self.assertEqual(len(body["time"]), len(body["values"]))
        self.assertEqual(body["params"], {"e": 0.6})

    def test_unknown_model_is_400(self) -> None:
        code, body = self.call("/simulate", {"model": "Nope"})
        self.assertEqual(code, 400)
        self.assertIn("unknown model", body["error"])

    def test_too_many_steps_is_400(self) -> None:
        code, body = self.call("/simulate", {"model": "BouncingBall", "stop": 1000.0, "step": 0.001})
        self.assertEqual(code, 400)
        self.assertIn("invalid stop/step", body["error"])

    def test_model_rejects_out_of_range_input(self) -> None:
        code, body = self.call("/simulate", {"model": "BouncingBall", "params": {"e": 0.1}})
        self.assertEqual(code, 400)
        self.assertIn("rejected input", body["error"])


if __name__ == "__main__":
    unittest.main()
