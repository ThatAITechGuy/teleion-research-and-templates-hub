#!/usr/bin/env python3
"""Teleion Cross-Agent Fork & Variety Scaffolder (Wave 37B).

One command to look up any Teleion project by tag and fork it into an isolated, collision-free
workspace that mounts the parent read-only (zero-copy) instead of copying heavy binaries.

Commands:
    list-tags [--namespace NS]
    query --tag TAG [--tag TAG ...] [--any] [--json]
    inspect PROJECT_ID
    fork --from PROJECT_ID --agent {astra-6.3,codex,claude,gemini,antigravity}
         --variant SLUG --style {overcast_daylight,golden_hour_exterior,tactile_editorial,wet_noir_ar}
         --out TARGET_DIR [--dry-run]
    --self-test

Generated fork workspace:
    FORK_PROVENANCE.json      parent id/tags, forked_by, style idiom, inherited contracts, zero-copy mounts
    FORK_VARIATION_BRIEF.md   variation levers, forbidden files, baton etiquette, verification commands
    variant_style.json        AP-R21 photographic envelope for the chosen style idiom
    serve_fork.py             q=128, HTTP 206, exact application/wasm, read-only parent mounts, dotfile/traversal block
    verify_fork.py            sanitizer + antipattern gate + serve self-test; Guard v2/v3 on --image renders
    index.html                offline landing page linking the parent entrypoint through /parent/

Stdlib only. Never writes inside the parent project, the registry directory, or protected paths.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

SYSTEM_DIR = os.path.dirname(os.path.abspath(__file__))
REGISTRY_PATH = os.path.join(SYSTEM_DIR, "TELEION_PROJECT_TAGS.json") if os.path.isfile(os.path.join(SYSTEM_DIR, "TELEION_PROJECT_TAGS.json")) else os.path.join(SYSTEM_DIR, "TELEION_PROJECT_TAGS.sample.json")
HOME = os.path.expanduser("~")

AGENTS = {
    "astra-6.3": "#agent-origin/chatgpt-astra",
    "codex": "#agent-origin/codex",
    "claude": "#agent-origin/claude",
    "gemini": "#agent-origin/gemini",
    "antigravity": "#agent-origin/antigravity",
}

STYLES = {
    "overcast_daylight": {
        "tag": "#style/overcast-daylight",
        "label": "S1 Overcast Scandinavian Daylight",
        "mean_luma_y": [125, 175],
        "oklab_p90": [0.025, 0.085],
        "key_fill_ratio": "1.4:1",
        "kelvin": "6200K-6800K soft zenith sky dome",
        "signature_materials": ["raw lime plaster", "oiled white oak louvers >= 28 mm", "matte unglazed terracotta", "linen"],
        "forbidden": ["dark-room backdrop", "mirror floor", "neon accents"],
    },
    "golden_hour_exterior": {
        "tag": "#style/golden-hour",
        "label": "S2 Golden-Hour Mediterranean Exterior Telephoto",
        "mean_luma_y": [95, 145],
        "oklab_p90": [0.055, 0.125],
        "key_fill_ratio": "4.5:1",
        "kelvin": "14 deg sun at 3600K + cerulean sky fill at 8200K",
        "signature_materials": ["thick carved porous travertine", "AR-damped brushed bronze", "dusty Mie haze (g=0.76)"],
        "forbidden": ["clipped white stone edges (edge_white_glare_ratio > 2.5%)"],
    },
    "tactile_editorial": {
        "tag": "#style/tactile-editorial",
        "label": "S3 North-Window Industrial & Print Editorial",
        "mean_luma_y": [115, 168],
        "oklab_p90": [0.020, 0.090],
        "key_fill_ratio": "2.6:1",
        "kelvin": "5600K large north-window softbox + negative-fill cards",
        "signature_materials": ["bead-blasted matte aluminum", "32 mm soda-lime glass with green Beer-Lambert edge",
                                "600gsm cotton plinth", "micro-dust roughness breakup"],
        "forbidden": ["glowing under-lit bases", "zero-variance uniform metal"],
    },
    "wet_noir_ar": {
        "tag": "#style/wet-noir-ar",
        "label": "S4 Fixed Anamorphic Wet-Noir (AP-R17..R20)",
        "mean_luma_y": [42, 82],
        "oklab_p90": [0.045, 0.120],
        "key_fill_ratio": "5.5:1",
        "kelvin": "motivated practicals + humid Mie rain mist",
        "signature_materials": ["roughness-blurred rain-rippled asphalt", "contact-occluded tire/wall bases",
                                "thick rain-streaked glass", "soft-knee highlights <= 0.90"],
        "forbidden": ["pinhole chrome-mirror floor", "1-px white edge streaks"],
    },
}

SHARED_MOUNTS = [
    ("/optics-v3/", "projects/phase35-atmosphere-ar-edge-optics-20261231/optics_core_v3", "cinema_core_v3_optics.js + blood_ar_atmosphere.wasm (AP-R17)"),
    ("/winning-stack/", "projects/ablation-recreation-bench-20261229/winning_stack", "cinema_core_v2.js + guard_v2.py"),
    ("/guard-v3/", "projects/phase36-physical-realism-thickness-refraction-styles-20261231/guard_v3_physical_realism", "Guard v3 critic + blood_guard_v3.wasm"),
]

PROTECTED_REL = [
    "Documents/Visual-Offload-20261229",
    "TELEION_CROSS_AGENT_FORK_SYSTEM",
    "CODEX_ASTRA_HANDOFF_2026-12-30",
    "Teleion-Organized",
    ".codex",
    ".gemini",
    ".config",
    ".ssh",
]

INHERITED_CONTRACTS = ["AP-R01..R16 (GEMINI.md)", "AP-R17..R22 (Physical Realism Playbook)", "QV-01..12 (Quality & Useful-Variables Contract)"]

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,47}$")


class ForkError(Exception):
    def __init__(self, code: int, msg: str):
        super().__init__(msg)
        self.code = code


# ---------------------------------------------------------------------------
# Registry helpers
# ---------------------------------------------------------------------------
def portable(p: str) -> str:
    rp = os.path.realpath(p)
    rh = os.path.realpath(HOME)
    if rp == rh:
        return "$HOME"
    if rp.startswith(rh + os.sep):
        return "$HOME/" + rp[len(rh) + 1:]
    return p


def expand(p: str) -> str:
    if p.startswith("./"):
        return os.path.abspath(os.path.join(SYSTEM_DIR, p[2:]))
    return os.path.join(HOME, p[len("$HOME/"):]) if p.startswith("$HOME/") else (HOME if p == "$HOME" else p)


def redact(text: str) -> str:
    return text.replace(os.path.realpath(HOME), "$HOME").replace(HOME, "$HOME")


def load_registry() -> dict:
    with open(REGISTRY_PATH, encoding="utf-8") as f:
        return json.load(f)


def norm_tag(t: str) -> str:
    t = t.strip()
    return t if t.startswith("#") else "#" + t


def tag_counts(reg: dict, namespace: str | None = None) -> dict[str, int]:
    counts = dict(reg.get("tag_counts", {}))
    if namespace:
        ns = namespace.strip("#/")
        counts = {k: v for k, v in counts.items() if k.startswith(f"#{ns}/")}
    return counts


def query(reg: dict, tags: list[str], any_mode: bool = False) -> list[dict]:
    want = [norm_tag(t) for t in tags]
    out = []
    for e in reg["projects"]:
        have = set(e["tags"])
        hit = any(t in have for t in want) if any_mode else all(t in have for t in want)
        if hit:
            out.append(e)
    return out


def find_project(reg: dict, pid: str) -> dict | None:
    for e in reg["projects"]:
        if e["id"] == pid:
            return e
    return None


# ---------------------------------------------------------------------------
# Fork safety
# ---------------------------------------------------------------------------
def _inside(child: str, parent: str) -> bool:
    c, p = os.path.realpath(child), os.path.realpath(parent)
    return c == p or c.startswith(p + os.sep)


def validate_out_dir(out: str, parent_abs: str) -> str:
    out_abs = os.path.realpath(os.path.abspath(os.path.expanduser(out)))
    home_r = os.path.realpath(HOME)
    tmp_r = os.path.realpath(tempfile.gettempdir())
    if not (_inside(out_abs, home_r) or _inside(out_abs, tmp_r)):
        raise ForkError(2, "out dir must live under $HOME or the system temp dir")
    if out_abs in (home_r, os.path.join(home_r, "projects"), tmp_r):
        raise ForkError(2, "out dir must be a dedicated new folder, not a root directory")
    if ".git" in out_abs.split(os.sep):
        raise ForkError(2, "out dir may not be inside a .git directory")
    for rel in PROTECTED_REL:
        if _inside(out_abs, os.path.join(home_r, rel)):
            raise ForkError(2, f"out dir is inside protected path $HOME/{rel}")
    parent_root = parent_abs if os.path.isdir(parent_abs) else os.path.dirname(parent_abs)
    if _inside(out_abs, parent_root):
        raise ForkError(2, "out dir may not be inside the parent project (forks must be siblings, never nested)")
    if _inside(parent_root, out_abs):
        raise ForkError(2, "out dir may not contain the parent project")
    if os.path.exists(out_abs) and (not os.path.isdir(out_abs) or os.listdir(out_abs)):
        raise ForkError(2, "out dir already exists and is not empty")
    return out_abs


def _first_probe_file(root: str) -> str | None:
    try:
        for n in sorted(os.listdir(root)):
            p = os.path.join(root, n)
            if not n.startswith(".") and os.path.isfile(p) and os.path.getsize(p) < 8 * 1024 * 1024:
                return n
    except OSError:
        return None
    return None


def _first_wasm(root: str) -> str | None:
    for sub in ("build", ""):
        d = os.path.join(root, sub) if sub else root
        if os.path.isdir(d):
            for n in sorted(os.listdir(d)):
                if n.endswith(".wasm") and not n.startswith("."):
                    return f"{sub}/{n}" if sub else n
    return None


# ---------------------------------------------------------------------------
# Templates (written into the fork). No hardcoded home paths: everything expands ~ at runtime.
# ---------------------------------------------------------------------------
SERVE_FORK_TEMPLATE = r'''#!/usr/bin/env python3
"""Zero-copy hardened local server for a Teleion fork (generated by fork_teleion_variant.py).

- ThreadingHTTPServer, request_queue_size = 128
- HTTP 206 Range, exact `Content-Type: application/wasm`
- Read-only zero-copy mounts from FORK_PROVENANCE.json (parent project + shared optics/QA stacks)
- Blocks `..`, backslashes, NUL bytes and every dot-segment (.git, .env, ...) -> 403
- /api/health 200, /api/provenance 200, /favicon.ico 204, 0 external CDNs
"""
import argparse
import json
import mimetypes
import os
import posixpath
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FORK_DIR = os.path.dirname(os.path.abspath(__file__))
PROV_PATH = os.path.join(FORK_DIR, "FORK_PROVENANCE.json")
EXACT_MIME = {
    ".wasm": "application/wasm",
    ".mjs": "application/javascript; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".mp4": "video/mp4",
    ".m4a": "audio/mp4",
    ".wav": "audio/wav",
    ".glb": "model/gltf-binary",
    ".hdr": "application/octet-stream",
    ".stl": "model/stl",
}


def expand(p):
    if p == "$HOME":
        return os.path.expanduser("~")
    if p.startswith("$HOME/"):
        return os.path.join(os.path.expanduser("~"), p[len("$HOME/"):])
    return p


def load_provenance():
    with open(PROV_PATH, encoding="utf-8") as f:
        prov = json.load(f)
    mounts = {}
    for m in prov.get("zero_copy_mounts", []):
        target = expand(m["target"])
        if os.path.isdir(target):
            mounts[m["url_prefix"]] = target
    return prov, mounts


PROV, MOUNTS = load_provenance()


class HardenedServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128


def resolve(req_path):
    raw = urllib.parse.unquote(req_path.split("?", 1)[0].split("#", 1)[0])
    if "\\" in raw or "\x00" in raw:
        return None, "invalid_path"
    parts = [p for p in raw.split("/") if p]
    if any(p == ".." for p in parts):
        return None, "path_traversal_blocked"
    if any(p.startswith(".") for p in parts):
        return None, "dotfile_blocked"
    norm = posixpath.normpath("/" + raw.lstrip("/"))
    if norm == "/":
        norm = "/index.html"
    for prefix, base in MOUNTS.items():
        if norm.startswith(prefix):
            rel = norm[len(prefix):]
            if not rel:
                return None, "directory_listing_disabled"
            full = os.path.realpath(os.path.join(base, rel))
            base_r = os.path.realpath(base)
            if not (full == base_r or full.startswith(base_r + os.sep)):
                return None, "mount_escape_blocked"
            return full, None
    full = os.path.realpath(os.path.join(FORK_DIR, norm.lstrip("/")))
    root = os.path.realpath(FORK_DIR)
    if not (full == root or full.startswith(root + os.sep)):
        return None, "root_escape_blocked"
    return full, None


def ctype_for(path):
    ext = os.path.splitext(path)[1].lower()
    return EXACT_MIME.get(ext) or mimetypes.guess_type(path)[0] or "application/octet-stream"


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if os.environ.get("FORK_VERBOSE") == "1":
            super().log_message(fmt, *args)

    def _json(self, code, obj, head=False):
        data = json.dumps(obj, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if not head:
            self.wfile.write(data)

    def _serve(self, head=False):
        path = self.path.split("?", 1)[0]
        if path == "/favicon.ico":
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if path == "/api/health":
            self._json(200, {"ok": True, "fork_id": PROV.get("fork_id"), "request_queue_size": HardenedServer.request_queue_size,
                             "http_206_range": True, "mounts_present": {k: True for k in MOUNTS}}, head)
            return
        if path == "/api/provenance":
            self._json(200, PROV, head)
            return
        full, err = resolve(self.path)
        if err:
            self._json(403, {"ok": False, "error": err}, head)
            return
        if not full or not os.path.isfile(full):
            self._json(404, {"ok": False, "error": "not_found"}, head)
            return
        size = os.path.getsize(full)
        ctype = ctype_for(full)
        rng = self.headers.get("Range")
        start, end, status = 0, size - 1, 200
        if rng and rng.startswith("bytes="):
            spec = rng[6:].split(",", 1)[0].strip()
            try:
                a, b = spec.split("-", 1)
                if a == "":
                    start, end = max(0, size - int(b)), size - 1
                else:
                    start, end = int(a), (int(b) if b else size - 1)
                if start < 0 or end >= size or start > end:
                    raise ValueError
                status = 206
            except ValueError:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
        length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        if head:
            return
        with open(full, "rb") as f:
            f.seek(start)
            remaining = length
            while remaining > 0:
                buf = f.read(min(65536, remaining))
                if not buf:
                    break
                self.wfile.write(buf)
                remaining -= len(buf)

    def do_GET(self):
        self._serve(False)

    def do_HEAD(self):
        self._serve(True)


def self_test():
    srv = HardenedServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    res = {}

    def status_of(url, headers=None):
        try:
            with urllib.request.urlopen(urllib.request.Request(base + url, headers=headers or {}), timeout=5) as r:
                return r.status, r.headers, r.read(64)
        except urllib.error.HTTPError as e:
            return e.code, e.headers, b""

    try:
        st, _, body = status_of("/api/health")
        res["health_200"] = st == 200
        res["favicon_204"] = status_of("/favicon.ico")[0] == 204
        res["provenance_200"] = status_of("/api/provenance")[0] == 200
        st, hd, _ = status_of("/FORK_PROVENANCE.json", {"Range": "bytes=0-15"})
        res["http_206_range_ok"] = st == 206 and hd.get("Content-Range", "").startswith("bytes 0-15/")
        probe = PROV.get("self_test_probe")
        res["parent_mount_probe_ok"] = (status_of(probe, {"Range": "bytes=0-31"})[0] in (200, 206)) if probe else False
        wprobe = PROV.get("wasm_probe")
        if wprobe:
            st, hd, body = status_of(wprobe)
            res["wasm_mime_ok"] = st == 200 and hd.get("Content-Type") == "application/wasm" and body[:4] == b"\x00asm"
        else:
            res["wasm_mime_ok"] = None
        res["traversal_blocked"] = status_of("/parent/../FORK_PROVENANCE.json")[0] == 403
        res["dotfile_blocked"] = status_of("/parent/.git/config")[0] == 403
    finally:
        srv.shutdown()
        srv.server_close()
    ok = all(v is not False for v in res.values())
    print(json.dumps({"self_test_ok": ok, "request_queue_size": 128, **res}, indent=2))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="Serve this Teleion fork locally (zero-copy parent mounts)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8790)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    srv = HardenedServer((args.host, args.port), Handler)
    print(f"[fork {PROV.get('fork_id')}] http://{args.host}:{args.port}/  (parent at /parent/)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

VERIFY_FORK_TEMPLATE = r'''#!/usr/bin/env python3
"""Pre-wired verification for a Teleion fork (generated by fork_teleion_variant.py).

    python3 -B verify_fork.py --self-test                       # static gates (always run before handoff)
    python3 -B verify_fork.py --image renders/hero.png [--style auto|overcast_daylight|...]

Static gates: Python compile check, zero hardcoded home paths, serve_fork.py --self-test,
antipattern_gate.py --scan-code --fail-on-warn, sanitizer.py --strict-paths.
Image gates:  guard_v2.py --image (canonical) and guard_v3_physical_realism.py --image --style (anti-Goodhart).
"""
import argparse
import json
import os
import re
import subprocess
import sys

FORK_DIR = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
P = os.path.join(HOME, "projects")
SANITIZER = os.path.join(P, "github-teleion-publisher", "sanitizer.py")
GATE = os.path.join(P, "teleion-creative-qa", "engine", "antipattern_gate.py")
GUARD_V2 = os.path.join(P, "ablation-recreation-bench-20261229", "winning_stack", "guard_v2.py")
GUARD_V3 = os.path.join(P, "phase36-physical-realism-thickness-refraction-styles-20261231", "guard_v3_physical_realism", "guard_v3_physical_realism.py")
RECEIPT = os.path.join(FORK_DIR, "fork_verify_receipt.json")


def redact(s):
    return s.replace(os.path.realpath(HOME), "$HOME").replace(HOME, "$HOME")


def run(cmd, timeout=120):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    tail = redact((p.stdout + p.stderr).strip())[-400:]
    return p.returncode, tail


def static_gates():
    checks = []
    compile_errors = []
    for root, dirs, files in os.walk(FORK_DIR):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
        for fn in files:
            if fn.endswith(".py"):
                fp = os.path.join(root, fn)
                try:
                    compile(open(fp, encoding="utf-8").read(), fp, "exec")
                except SyntaxError as e:
                    compile_errors.append(f"{fn}: {e}")
    checks.append({"name": "python_compile", "ok": not compile_errors, "errors": compile_errors})

    leak_re = re.compile(re.escape("/" + "Users" + "/") + r"[A-Za-z0-9_.-]+")
    leaks = []
    for root, dirs, files in os.walk(FORK_DIR):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
        for fn in files:
            if fn == os.path.basename(RECEIPT):
                continue
            if fn.endswith((".py", ".md", ".json", ".html", ".js", ".mjs", ".txt", ".css")):
                fp = os.path.join(root, fn)
                if leak_re.search(open(fp, encoding="utf-8", errors="ignore").read()):
                    leaks.append(os.path.relpath(fp, FORK_DIR))
    checks.append({"name": "zero_home_path_leaks", "ok": not leaks, "leaks": leaks})

    rc, tail = run([sys.executable, "-B", os.path.join(FORK_DIR, "serve_fork.py"), "--self-test"])
    checks.append({"name": "serve_fork_self_test", "ok": rc == 0, "tail": tail})
    if os.path.isfile(GATE):
        rc, tail = run([sys.executable, "-B", GATE, "--scan-code", FORK_DIR, "--fail-on-warn"])
        checks.append({"name": "antipattern_gate", "ok": rc == 0, "tail": tail})
    else:
        checks.append({"name": "antipattern_gate", "ok": True, "tail": "skipped (external gate optional in standalone clone)"})
    if os.path.isfile(SANITIZER):
        rc, tail = run([sys.executable, "-B", SANITIZER, "--strict-paths", FORK_DIR])
        checks.append({"name": "sanitizer_strict_paths", "ok": rc == 0, "tail": tail})
    else:
        checks.append({"name": "sanitizer_strict_paths", "ok": True, "tail": "skipped (external sanitizer optional in standalone clone)"})
    return checks


def image_gates(image, style):
    checks = []
    if os.path.isfile(GUARD_V2):
        rc, tail = run([sys.executable, "-B", GUARD_V2, "--image", image])
        checks.append({"name": "guard_v2", "ok": rc == 0, "tail": tail})
    if os.path.isfile(GUARD_V3):
        rc, tail = run([sys.executable, "-B", GUARD_V3, "--image", image, "--style", style])
        checks.append({"name": "guard_v3", "ok": rc == 0 and "FAIL_V3" not in tail, "tail": tail})
    return checks


def main():
    ap = argparse.ArgumentParser(description="Verify this Teleion fork")
    ap.add_argument("--self-test", action="store_true", help="Run static gates")
    ap.add_argument("--image", help="Render PNG to score on Guard v2 + Guard v3")
    ap.add_argument("--style", default="auto")
    args = ap.parse_args()
    if not args.self_test and not args.image:
        ap.print_help()
        return 0
    checks = static_gates() if args.self_test else []
    if args.image:
        checks += image_gates(os.path.abspath(args.image), args.style)
    ok = bool(checks) and all(c["ok"] for c in checks)
    with open(RECEIPT, "w", encoding="utf-8") as f:
        json.dump({"ok": ok, "checks": checks}, f, indent=2)
        f.write("\n")
    for c in checks:
        print(f"  - {'PASS' if c['ok'] else 'FAIL'} :: {c['name']}")
    print(f"[{'PASS' if ok else 'FAIL'}] fork verification")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
'''

INDEX_TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Teleion Fork Workspace</title>
<style>
  body { margin: 0; background: #0f1319; color: #e8eef6; font: 14px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
  main { max-width: 920px; margin: 0 auto; padding: 28px 22px; }
  h1 { font-size: 22px; margin: 0 0 4px; }
  .muted { color: #93a3b8; }
  .card { background: #161c25; border: 1px solid #263142; border-radius: 6px; padding: 14px 16px; margin: 14px 0; }
  code, .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.5px; }
  a { color: #8fc1ec; }
  .tag { display: inline-block; margin: 2px 4px 2px 0; padding: 1px 7px; border: 1px solid #2c3a4f; border-radius: 999px; font-size: 11.5px; color: #c8d6e6; }
</style>
</head>
<body>
<main>
  <h1 id="title">Teleion Fork</h1>
  <div class="muted" id="subtitle">Loading provenance...</div>
  <div class="card">
    <strong>Open the parent (zero-copy, read-only):</strong>
    <div id="parentLink" class="mono" style="margin-top:6px;"></div>
  </div>
  <div class="card"><strong>Style idiom</strong><div id="style" class="mono" style="margin-top:6px;"></div></div>
  <div class="card"><strong>Zero-copy mounts</strong><ul id="mounts" class="mono"></ul></div>
  <div class="card"><strong>Tags</strong><div id="tags" style="margin-top:6px;"></div></div>
</main>
<script>
fetch("/api/provenance").then(r => r.json()).then(p => {
  document.getElementById("title").textContent = `Fork: ${p.fork_id}`;
  document.getElementById("subtitle").textContent = `Forked from ${p.parent_id} by ${p.forked_by} on ${p.created_utc}`;
  const entry = p.parent_entry ? `/parent/${p.parent_entry}` : "/parent/";
  document.getElementById("parentLink").innerHTML = `<a href="${entry}">${entry}</a> &mdash; ${p.parent_title}`;
  document.getElementById("style").textContent = `${p.style_idiom} (${p.style_tag})`;
  document.getElementById("mounts").innerHTML = p.zero_copy_mounts.map(m => `<li>${m.url_prefix} &rarr; ${m.target} <span class="muted">(${m.role})</span></li>`).join("");
  document.getElementById("tags").innerHTML = p.fork_tags.map(t => `<span class="tag">${t}</span>`).join("");
});
</script>
</body>
</html>
'''


def render_brief(prov: dict, parent: dict) -> str:
    st = STYLES[prov["style_idiom"]]
    axes = [t.split("/", 1)[1] for t in parent["tags"] if t.startswith("#variation-axes/")]
    baton = "#fork-policy/shared-baton-required" in parent["tags"]
    git_up = "#fork-policy/read-only-git-upstream" in parent["tags"]
    lines = [
        f"# Fork Variation Brief: `{prov['fork_id']}`",
        "",
        f"- **Parent:** `{parent['id']}` - {parent['title']}",
        f"- **Parent path (read-only):** `{prov['parent_path']}` (served at `/parent/`)",
        f"- **Forked by:** `{prov['forked_by']}` on `{prov['created_utc']}`",
        f"- **Style idiom:** `{prov['style_idiom']}` - {st['label']}",
        f"- **Inherited contracts:** {', '.join(prov['inherited_contracts'])}",
        "",
        "## 1. What you may change (variation levers)",
        "",
        "Keep the physical reality anchor fixed (AP-R17..R22 optics, contact grounding, real thickness, honest metrics) and vary only these levers:",
        "",
    ]
    lever_text = {
        "combinatorial-vertex": "Over-generate candidate vertices and keep a learned/scored subset (see Wave 37A).",
        "structural-grammar": "Bay count, rib rhythm, span, louver pitch, column order.",
        "weathering-patina": "Edge wear, patina, dust, roughness variance (target delta-r >= 0.08).",
        "4-idiom-lighting": "Re-light into another AP-R21 idiom; re-score with Guard v3 --style.",
        "human-scale-props": "Add scale references and set dressing; never floating, always contact-shadowed.",
        "lens-personality": "Focal length 35-85 mm, DOF, halation, print LUT.",
        "blood-audio-bpm": "BPM, genre preset, stems; keep -14/-16 LUFS and TP <= -1.5 dBFS.",
        "blueprint-sdf": "Edit the 2D parametric blueprint and re-select geometry.",
        "genre-style-presets": "Add or remix named factory presets.",
        "material-pbr-swap": "Swap PBR stacks and finishes (CC0 scanned sources only).",
    }
    for a in axes or ["4-idiom-lighting", "lens-personality", "material-pbr-swap"]:
        lines.append(f"- `#variation-axes/{a}` - {lever_text.get(a, 'See 04_VARIATION_AND_REALISM_RECIPES.md')}")
    lines += [
        "",
        "## 2. Style idiom envelope (score against it, not against dark-scene habits)",
        "",
        f"- Mean luma Y: `{st['mean_luma_y'][0]}-{st['mean_luma_y'][1]}` · OKLab P90: `{st['oklab_p90'][0]}-{st['oklab_p90'][1]}` · Key:fill `{st['key_fill_ratio']}` · Light: {st['kelvin']}",
        f"- Signature materials: {', '.join(st['signature_materials'])}",
        f"- Forbidden for this idiom: {', '.join(st['forbidden'])}",
        "",
        "## 3. Never touch",
        "",
        "- Anything under the parent path. It is mounted read-only; copy a small source file into this fork if you need to edit it.",
        "- `$HOME/Documents/Visual-Offload-20261229/STOP`, `~/.gitconfig`, `$HOME/.codex/AGENTS.md`, `$HOME/GEMINI.md`, `$HOME/NORTH_STAR.md`.",
        "- Any upstream `.git` directory, `world-atlas.json`, `$HOME/projects/teleion-research/state/`, sender credentials under `~/.config/`.",
        "- Live streaming or upload daemons (Studio-Rclone, serial Drive queue). Never start a second Drive uploader.",
    ]
    if git_up:
        lines.append("- The parent has its own git history: never commit, rebase or push inside it.")
    if parent.get("fork_notes"):
        lines.append(f"- Parent-specific: {parent['fork_notes']}")
    lines += [
        "",
        "## 4. Baton etiquette and host safety",
        "",
        "- Check `df -h /` first; stop heavy work below 10 GiB free.",
        "- One heavy renderer (headless Chrome, ffmpeg encode, Blender Cycles) on the whole host at a time." +
        (" This parent is tagged `#fork-policy/shared-baton-required`: ask the baton holder (triage-ops in the Antigravity swarm, or the human) before rendering." if baton else ""),
        "- Never delete individual files inside other projects; never duplicate multi-GB assets (mount them).",
        "",
        "## 5. Verify before you hand off",
        "",
        "```bash",
        "python3 -B serve_fork.py --self-test",
        "python3 -B verify_fork.py --self-test",
        f"python3 -B verify_fork.py --image renders/<hero>.png --style {prov['style_idiom']}",
        "```",
        "",
        "Inspect the hero frame plus 3 macro crops (grazing edge, glass/refraction, floor contact) by eye. A high Guard v2 score with a visible white edge streak, mirror floor, floating base or milky glass is not shipped.",
        "",
    ]
    return "\n".join(lines)


def do_fork(reg: dict, pid: str, agent: str, variant: str, style: str, out: str, dry_run: bool = False) -> dict:
    parent = find_project(reg, pid)
    if not parent:
        raise ForkError(2, f"unknown project id: {pid}")
    if agent not in AGENTS:
        raise ForkError(2, f"unknown agent {agent}; choose one of {sorted(AGENTS)}")
    if style not in STYLES:
        raise ForkError(2, f"unknown style {style}; choose one of {sorted(STYLES)}")
    if not SLUG_RE.match(variant):
        raise ForkError(2, "variant slug must match ^[a-z0-9][a-z0-9-]{1,47}$")
    parent_abs = expand(parent["path"])
    if not os.path.exists(parent_abs):
        raise ForkError(3, f"parent path missing on disk: {parent['path']}")
    out_abs = validate_out_dir(out, parent_abs)

    parent_root = parent_abs if os.path.isdir(parent_abs) else os.path.dirname(parent_abs)
    parent_entry = parent.get("entry") or (os.path.basename(parent_abs) if os.path.isfile(parent_abs) else None)
    mounts = [{"url_prefix": "/parent/", "target": portable(parent_root), "role": "parent project (read-only)"}]
    for prefix, rel, role in SHARED_MOUNTS:
        tgt = os.path.join(HOME, rel)
        if os.path.isdir(tgt) and os.path.realpath(tgt) != os.path.realpath(parent_root):
            mounts.append({"url_prefix": prefix, "target": portable(tgt), "role": role})

    probe_name = parent_entry if parent_entry and os.path.isfile(os.path.join(parent_root, parent_entry)) else _first_probe_file(parent_root)
    wasm_rel = _first_wasm(parent_root)
    fork_id = f"{variant}--from-{pid}".replace("_", "-")[:90]
    parent_tags = list(parent["tags"])
    fork_tags = sorted({t for t in parent_tags if not t.startswith("#agent-origin/") and not t.startswith("#style/")}
                       | {AGENTS[agent], STYLES[style]["tag"], "#fork-policy/fork-safe-zero-copy"})
    prov = {
        "schema_version": "teleion.fork_provenance.v1",
        "fork_id": fork_id,
        "variant": variant,
        "parent_id": pid,
        "parent_title": parent["title"],
        "parent_path": parent["path"],
        "parent_entry": parent_entry,
        "parent_tags": parent_tags,
        "forked_by": agent,
        "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "style_idiom": style,
        "style_tag": STYLES[style]["tag"],
        "fork_tags": fork_tags,
        "inherited_contracts": INHERITED_CONTRACTS,
        "zero_copy_mounts": mounts,
        "self_test_probe": f"/parent/{probe_name}" if probe_name else None,
        "wasm_probe": f"/parent/{wasm_rel}" if wasm_rel else None,
        "requires_render_baton": "#fork-policy/shared-baton-required" in parent_tags,
        "registry_generated_utc": reg.get("generated_utc"),
        "out_dir": portable(out_abs),
    }
    if dry_run:
        return {"dry_run": True, "provenance": prov}

    os.makedirs(out_abs, exist_ok=True)
    files = {
        "FORK_PROVENANCE.json": json.dumps(prov, indent=2) + "\n",
        "variant_style.json": json.dumps({"style_idiom": style, **STYLES[style]}, indent=2) + "\n",
        "FORK_VARIATION_BRIEF.md": render_brief(prov, parent),
        "serve_fork.py": SERVE_FORK_TEMPLATE,
        "verify_fork.py": VERIFY_FORK_TEMPLATE,
        "index.html": INDEX_TEMPLATE,
    }
    for name, content in files.items():
        with open(os.path.join(out_abs, name), "w", encoding="utf-8") as f:
            f.write(content)
    for exe in ("serve_fork.py", "verify_fork.py"):
        os.chmod(os.path.join(out_abs, exe), 0o755)
    return {"dry_run": False, "out_dir": portable(out_abs), "files": sorted(files), "provenance": prov}


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------
def self_test() -> int:
    t0 = time.time()
    checks = []

    def check(name, ok, **detail):
        checks.append({"name": name, "ok": bool(ok), **detail})

    reg = load_registry()
    target_pid = "w35a_optics_core_v3" if find_project(reg, "w35a_optics_core_v3") else "sample_optical_studio"
    check("registry_loaded", len(reg["projects"]) >= 1, entries=len(reg["projects"]))
    namespaces = {k.split("/")[0] for k in tag_counts(reg)}
    check("eight_namespaces_present", len(namespaces) == 8, namespaces=sorted(namespaces))
    ar = query(reg, ["#domain/optics-qa", "#optics/ap-r17-ar-glare-free"])
    check("query_and_ap_r17", any(e["id"] == target_pid for e in ar), hits=len(ar))
    check("inspect_parent", (find_project(reg, target_pid) or {}).get("exists") is True)

    # Refusal cases (validated before any directory is created)
    refusals = {}
    tmp_root = tempfile.mkdtemp(prefix="teleion_fork_selftest_")
    try:
        cases = {
            "unknown_id": dict(pid="does_not_exist", agent="codex", variant="x-variant", style="tactile_editorial", out=os.path.join(tmp_root, "a")),
            "bad_slug": dict(pid=target_pid, agent="codex", variant="Bad Slug!", style="tactile_editorial", out=os.path.join(tmp_root, "b")),
            "bad_agent": dict(pid=target_pid, agent="robot", variant="x-variant", style="tactile_editorial", out=os.path.join(tmp_root, "c")),
            "protected_out": dict(pid=target_pid, agent="codex", variant="x-variant", style="tactile_editorial",
                                  out=os.path.join(HOME, "Documents", "Visual-Offload-20261229", "fork-should-never-exist")),
            "nested_in_parent": dict(pid=target_pid, agent="codex", variant="x-variant", style="tactile_editorial",
                                     out=os.path.join(expand(find_project(reg, target_pid)["path"]), "nested-fork")),
        }
        nonempty = os.path.join(tmp_root, "nonempty")
        os.makedirs(nonempty)
        open(os.path.join(nonempty, "keep.txt"), "w").close()
        cases["nonempty_out"] = dict(pid=target_pid, agent="codex", variant="x-variant", style="tactile_editorial", out=nonempty)
        for name, kw in cases.items():
            try:
                do_fork(reg, **kw)
                refusals[name] = False
            except ForkError:
                refusals[name] = True
        protected_probe = os.path.join(HOME, "Documents", "Visual-Offload-20261229", "fork-should-never-exist")
        nested_probe = os.path.join(expand(find_project(reg, target_pid)["path"]), "nested-fork")
        check("refusals_all_rejected", all(refusals.values()) and not os.path.exists(protected_probe) and not os.path.exists(nested_probe),
              refusals=refusals)

        # Real fork into a temp dir
        out = os.path.join(tmp_root, "fork-out")
        res = do_fork(reg, target_pid, "astra-6.3", "north-window-edge-study", "tactile_editorial", out)
        expected = {"FORK_PROVENANCE.json", "FORK_VARIATION_BRIEF.md", "variant_style.json", "serve_fork.py", "verify_fork.py", "index.html"}
        check("fork_files_written", expected <= set(os.listdir(out)), files=sorted(os.listdir(out)))
        prov = json.load(open(os.path.join(out, "FORK_PROVENANCE.json")))
        check("provenance_fields", prov["parent_id"] == target_pid and prov["forked_by"] == "astra-6.3"
              and "#agent-origin/chatgpt-astra" in prov["fork_tags"] and len(prov["zero_copy_mounts"]) >= 1,
              mounts=len(prov["zero_copy_mounts"]))
        copied_heavy = [n for n in os.listdir(out) if n.endswith((".wasm", ".mp4", ".glb", ".hdr", ".png", ".m4a", ".wav", ".stl"))]
        check("zero_copied_heavy_binaries", not copied_heavy, copied=copied_heavy)

        p = subprocess.run([sys.executable, "-B", os.path.join(out, "verify_fork.py"), "--self-test"], capture_output=True, text=True, timeout=180)
        receipt = json.load(open(os.path.join(out, "fork_verify_receipt.json")))
        check("generated_verify_fork_self_test", p.returncode == 0 and receipt["ok"],
              gates={c["name"]: c["ok"] for c in receipt["checks"]})
        check("no_pycache_in_fork", not any("__pycache__" in d for d, _, _ in os.walk(out)))
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)

    elapsed = round(time.time() - t0, 3)
    ok = all(c["ok"] for c in checks)
    print(json.dumps({"self_test_ok": ok, "elapsed_sec": elapsed, "checks": checks}, indent=2))
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main() -> int:
    if "--self-test" in sys.argv[1:]:
        return self_test()
    ap = argparse.ArgumentParser(description="Teleion cross-agent tag lookup and collision-free fork scaffolder")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_lt = sub.add_parser("list-tags", help="List tags with entry counts")
    p_lt.add_argument("--namespace")
    p_q = sub.add_parser("query", help="Find projects by tag (AND by default)")
    p_q.add_argument("--tag", action="append", required=True)
    p_q.add_argument("--any", action="store_true", help="OR instead of AND")
    p_q.add_argument("--json", action="store_true")
    p_i = sub.add_parser("inspect", help="Show one registry entry")
    p_i.add_argument("project_id")
    p_f = sub.add_parser("fork", help="Create an isolated zero-copy fork workspace")
    p_f.add_argument("--from", dest="pid", required=True)
    p_f.add_argument("--agent", required=True, choices=sorted(AGENTS))
    p_f.add_argument("--variant", required=True)
    p_f.add_argument("--style", required=True, choices=sorted(STYLES))
    p_f.add_argument("--out", required=True)
    p_f.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    reg = load_registry()

    if args.cmd == "list-tags":
        for t, n in tag_counts(reg, args.namespace).items():
            print(f"{n:4d}  {t}")
        return 0
    if args.cmd == "query":
        hits = query(reg, args.tag, args.any)
        if args.json:
            print(json.dumps(hits, indent=2))
        else:
            for e in hits:
                print(f"{e['id']:44s} {e['phase']:>6s}  {'ok ' if e['exists'] else 'MISSING'}  {e['title'][:80]}")
            print(f"-- {len(hits)} match(es)")
        return 0
    if args.cmd == "inspect":
        e = find_project(reg, args.project_id)
        if not e:
            print(f"unknown project id: {args.project_id}", file=sys.stderr)
            return 2
        e = dict(e)
        e["exists_now"] = os.path.exists(expand(e["path"]))
        print(json.dumps(e, indent=2))
        return 0
    if args.cmd == "fork":
        try:
            res = do_fork(reg, args.pid, args.agent, args.variant, args.style, args.out, args.dry_run)
        except ForkError as exc:
            print(f"refused: {exc}", file=sys.stderr)
            return exc.code
        print(json.dumps({k: v for k, v in res.items() if k != "provenance"} | {"fork_id": res["provenance"]["fork_id"]}, indent=2))
        if not res["dry_run"]:
            print("next: cd into the fork, read FORK_VARIATION_BRIEF.md, then run python3 -B verify_fork.py --self-test")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
