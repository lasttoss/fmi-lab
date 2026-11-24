"""Minimal HTTP wrapper: POST /simulate -> JSON time series.

Stdlib only, so the Docker image stays small and there is no framework to upgrade.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .runner import run

FMU_DIR = Path(__file__).resolve().parent.parent / "fmus" / "2.0"
ALLOWED = {"BouncingBall": FMU_DIR / "BouncingBall.fmu", "Dahlquist": FMU_DIR / "Dahlquist.fmu"}
MAX_STEPS = 10_000


class Handler(BaseHTTPRequestHandler):
    server_version = "fmi-lab/0.1"

    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send(200, {"status": "ok", "models": sorted(ALLOWED)})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path != "/simulate":
            self._send(404, {"error": "not found"})
            return
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            name = req.get("model", "")
            if name not in ALLOWED:
                raise ValueError(f"unknown model {name!r}; allowed={sorted(ALLOWED)}")
            stop = float(req.get("stop", 3.0))
            step = float(req.get("step", 0.1))
            if step <= 0 or stop <= 0 or stop / step > MAX_STEPS:
                raise ValueError(f"invalid stop/step (max {MAX_STEPS} steps)")
            params = {k: float(v) for k, v in (req.get("params") or {}).items()}
            s = run(ALLOWED[name], stop=stop, step=step, params=params)
        except (ValueError, TypeError) as exc:
            self._send(400, {"error": str(exc)})
            return
        self._send(200, {
            **s.summary(),
            "time": [round(float(t), 6) for t in s.time],
            "values": [[round(float(v), 6) for v in row] for row in s.values],
        })


def main(argv: list[str] | None = None) -> None:
    import argparse

    ap = argparse.ArgumentParser(prog="fmilab.api")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    args = ap.parse_args(argv)
    print(f"listening on http://{args.host}:{args.port}  models={sorted(ALLOWED)}", flush=True)
    HTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
