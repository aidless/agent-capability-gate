#!/usr/bin/env python3
"""Offline-read drill for a local Markdown mirror.

The process blocks outbound socket calls, then reads a local mirror and
answers representative questions. Exit 0 proves the mirror answered under
the block. Exit 1 reports a missing or incomplete mirror answer.

Usage:
  python3 scripts/capability_offline_probe.py
  python3 scripts/capability_offline_probe.py --mirror path/to/mirror
  python3 scripts/capability_offline_probe.py --selftest
"""
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import socket
import sys
import threading
import urllib.request

MIRROR = Path("examples/mirror")
MANIFEST = MIRROR / "_manifest.json"


class NetworkBlocked(RuntimeError):
    pass


def blocked(*args, **kwargs):
    raise NetworkBlocked("outbound socket blocked by offline drill")


def with_network_block(fn):
    originals = (
        socket.socket.connect,
        socket.socket.connect_ex,
        socket.create_connection,
        urllib.request.urlopen,
    )
    socket.socket.connect = blocked
    socket.socket.connect_ex = blocked
    socket.create_connection = blocked
    urllib.request.urlopen = blocked
    try:
        return fn()
    finally:
        (
            socket.socket.connect,
            socket.socket.connect_ex,
            socket.create_connection,
            urllib.request.urlopen,
        ) = originals


def read_mirror():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    ok = [name for name, status in manifest.items() if status == "OK"]
    missing = [name for name in ok if not (MIRROR / name).is_file()]
    actual = {str(p.relative_to(MIRROR)) for p in MIRROR.rglob("*.md")}
    constitution = (MIRROR / "core/constitution.md").read_text(encoding="utf-8")
    capability = (MIRROR / "core/capability.md").read_text(encoding="utf-8")
    entry = (MIRROR / "system/entry.md").read_text(encoding="utf-8")
    return {
        "manifest_ok": len(ok),
        "actual_md": len(actual),
        "missing_files": missing,
        "has_higher_layer_claim": "高一层的结构" in constitution,
        "has_capability_states": all(
            token in capability for token in ["设计", "候选", "已测试实现", "已验证能力", "可复用能力"]
        ),
        "has_entry_eight_questions": "最值得做的事" in entry and "怎样继续" in entry,
    }


def verify(result):
    problems = []
    if result["manifest_ok"] <= 0:
        problems.append("manifest has no OK entries")
    if result["manifest_ok"] != result["actual_md"]:
        problems.append(f"manifest OK={result['manifest_ok']} != actual md={result['actual_md']}")
    if result["missing_files"]:
        problems.append(f"missing files: {result['missing_files'][:5]}")
    for key in ("has_higher_layer_claim", "has_capability_states", "has_entry_eight_questions"):
        if not result[key]:
            problems.append(f"negative answer: {key}")
    return problems


def selftest():
    baseline = with_network_block(read_mirror)
    if verify(baseline):
        print("SELFTEST FAIL: baseline mirror drill has problems")
        return 1

    original = MANIFEST.read_text(encoding="utf-8")
    try:
        altered = json.loads(original)
        first = next(iter(altered))
        altered[first] = "ERR"
        MANIFEST.write_text(json.dumps(altered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        mutated = with_network_block(read_mirror)
        if not any("manifest OK=" in p for p in verify(mutated)):
            print("SELFTEST FAIL: manifest mutation was not caught")
            return 1
    finally:
        MANIFEST.write_text(original, encoding="utf-8")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"network-reachable")

        def log_message(self, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/probe"
    try:
        try:
            with_network_block(lambda: urllib.request.urlopen(url, timeout=1).read())
            print("SELFTEST FAIL: outbound socket was not blocked")
            return 1
        except NetworkBlocked:
            pass
        reachable = urllib.request.urlopen(url, timeout=1).read().decode()
        if reachable != "network-reachable":
            print("SELFTEST FAIL: local counter-fixture not reachable without block")
            return 1
    finally:
        server.shutdown()
        server.server_close()
    print("SELFTEST PASS: baseline green; manifest mutation red; network block directional")
    return 0


def main(argv):
    global MIRROR, MANIFEST
    args = list(argv[1:])
    if "--mirror" in args:
        i = args.index("--mirror")
        if i + 1 >= len(args):
            print("ERROR: --mirror needs a path")
            return 2
        MIRROR = Path(args[i + 1])
        MANIFEST = MIRROR / "_manifest.json"
        del args[i : i + 2]
    if "--selftest" in args:
        return selftest()
    result = with_network_block(read_mirror)
    problems = verify(result)
    payload = {"date": date.today().isoformat(), "offline_drill": True, "result": result, "problems": problems}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
