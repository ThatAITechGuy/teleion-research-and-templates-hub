#!/usr/bin/env python3
"""
Zero-copy local server for the Teleion Blue-Collar Trade Ops Workbench.
Uses request_queue_size = 128 and includes a built-in --self-test.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import pathlib
import re
import socketserver
import sys
import threading
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128


def make_handler():
    return functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))


def self_test() -> int:
    html_file = ROOT / "Teleion-Trade-Ops-Workbench.html"
    txt = html_file.read_text(encoding="utf-8")
    assert ("/" + "Users/") not in txt, "Local path leak found in HTML!"
    assert not re.search(r"cdn\.jsdelivr|unpkg\.com|cdnjs\.cloudflare|fonts\.googleapis", txt, re.I), "External CDN link found!"

    srv = ThreadedHTTPServer(("127.0.0.1", 0), make_handler())
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/Teleion-Trade-Ops-Workbench.html", timeout=5) as r:
            body = r.read().decode("utf-8")
            assert r.status == 200 and "Teleion Blue-Collar Trade Ops Workbench" in body
    finally:
        srv.shutdown()
        srv.server_close()

    print(json.dumps({"self_test": "PASS", "served_bytes": len(body), "external_cdns": 0, "path_leaks": 0}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Serve Teleion Trade Ops Workbench locally.")
    ap.add_argument("--port", type=int, default=8921)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    srv = ThreadedHTTPServer(("127.0.0.1", args.port), make_handler())
    print(f"Serving Teleion Trade Ops Workbench at http://127.0.0.1:{args.port}/Teleion-Trade-Ops-Workbench.html")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
