#!/usr/bin/env python3
"""Screenshot every preview variant (plus optional scenarios and scripted hover/click states).

Usage:
  capture.py <base-url-of-preview> <out-dir> [--actions actions.json] [--no-shell] [--settle 1200]

  base-url: where preview/ is served, e.g. http://localhost:8765 (variants.json must be at <base>/variants.json)
            OR simply the local preview/ directory path: a temporary server is started automatically.
  actions.json (optional): [{"variant":"web","name":"hover-sidebar","steps":[{"hover":".sidebar li:nth-child(2)"},{"wait":300}]}]
  variants.json entries may contain "scenarios": ["empty","error"] to also capture ?scenario=... states.

Writes <out-dir>/<id>.png, <id>--<scenario>.png, <id>--<action>.png, shell--<id>.png, console.json.
Uses Playwright from <skill>/.runtime (installed on first run with npm; uses cached or system Chrome).
Fallback without Playwright: headless Google Chrome CLI screenshots (no console capture).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
RUNTIME = os.path.join(SKILL, ".runtime")
CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chromium-browser") or "",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]


def ensure_playwright():
    if os.path.isdir(os.path.join(RUNTIME, "node_modules", "playwright")):
        return True
    if not shutil.which("npm"):
        return False
    os.makedirs(RUNTIME, exist_ok=True)
    if not os.path.exists(os.path.join(RUNTIME, "package.json")):
        open(os.path.join(RUNTIME, "package.json"), "w").write('{"name":"ui-replicator-runtime","private":true,"type":"module"}\n')
    print("[info] installing playwright into", RUNTIME, file=sys.stderr)
    r = subprocess.run(["npm", "install", "--silent", "--no-audit", "--no-fund", "playwright"], cwd=RUNTIME)
    if r.returncode != 0:
        return False
    # browsers: reuse cache if present, else download chromium (falls back to system Chrome via channel)
    subprocess.run(["npx", "playwright", "install", "chromium"], cwd=RUNTIME)
    return True


def serve_dir(path):
    import functools
    import http.server
    import threading
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args, **kw):
            pass
    handler = functools.partial(Quiet, directory=os.path.abspath(path))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_address[1]}"


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__)
        sys.exit(2)
    base, out = a[0].rstrip("/"), os.path.abspath(a[1])
    if os.path.isdir(base):   # a local preview/ folder: serve it ourselves on a free port
        base = serve_dir(base)
        print("[info] serving preview at", base, file=sys.stderr)
    actions = json.load(open(a[a.index("--actions") + 1])) if "--actions" in a else []
    settle = int(a[a.index("--settle") + 1]) if "--settle" in a else 1200
    with urllib.request.urlopen(base + "/variants.json", timeout=10) as r:
        variants = json.loads(r.read().decode("utf-8"))
    os.makedirs(out, exist_ok=True)

    if ensure_playwright():
        cfg = {"base": base, "outDir": out, "variants": variants, "actions": actions, "shell": "--no-shell" not in a,
               "settleMs": settle, "runtimeDir": RUNTIME}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(cfg, f)
        r = subprocess.run(["node", os.path.join(HERE, "capture.mjs"), f.name])
        if r.returncode == 0:
            return
        print("[warn] playwright capture failed, falling back to Chrome CLI", file=sys.stderr)

    chrome = next((c for c in CHROME_CANDIDATES if c and os.path.exists(c)), None)
    if not chrome:
        print("[error] no Playwright and no Chrome found. Report this in REPORT.md and validate with `node --check`.", file=sys.stderr)
        sys.exit(1)
    for v in variants:
        w, h = (390, 844) if v.get("platform") == "ios" else (412, 915) if v.get("platform") == "android" else (v.get("width", 1280), v.get("height", 800))
        url = base + "/" + v["src"].lstrip("./")
        png = os.path.join(out, f"{v['id']}.png")
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={w},{h}",
                        f"--screenshot={png}", "--virtual-time-budget=3000", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("[ok]", png)
    json.dump({"note": "captured with Chrome CLI fallback; console errors not collected"}, open(os.path.join(out, "console.json"), "w"))


if __name__ == "__main__":
    main()
