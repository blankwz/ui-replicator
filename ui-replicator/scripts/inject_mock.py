#!/usr/bin/env python3
"""Inject the mock bridge into a built/static web front end so it runs without any backend.

Usage:
  inject_mock.py <path/to/index.html> [--platform web|tauri|electron|wails|webview] [--relativize] [--all-html]

Effects (idempotent):
  1. copies mock-bridge.js next to the html file
  2. creates mock-data.js stub (if missing) for you to fill from ui_manifest.json bridge_calls
  3. inserts, as the FIRST scripts in <head>:
       <script src="mock-bridge.js" data-platform="..."></script>
       <script src="mock-data.js"></script>
       <script>window.__UI_MOCK_INSTALL_PRELOADS__&&__UI_MOCK_INSTALL_PRELOADS__()</script>
  4. root-absolute asset URLs are relativized automatically (--keep-absolute to disable); --relativize forces it. It rewrites absolute asset URLs (src="/assets/..", href="/..") to relative, needed
     when the build used base "/" but is served from a sub folder of the preview shell.
  5. --all-html applies the same to every *.html in that folder (multi-page apps).
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BRIDGE = os.path.join(HERE, "mock_bridge", "mock-bridge.js")
MARK = "<!-- ui-replicator:mock -->"
KEEP_ABS = False

STUB = """/* Fill with fake data so every screen reaches a realistic state.
 * Keys come from analysis/ui_manifest.json -> bridge_calls. See references/mock-bridge.md.
 * Switch scenarios with ?scenario=empty|loading|error|connected
 */
window.__UI_MOCKS__ = {
  scenario: "default",
  latency: 120,
  invoke: {
    // "get_peers": [{ id: "1", name: "studio-mac", os: "macOS", online: true }],
  },
  ipc: {},
  fetch: {
    // "GET /api/status": { online: true, version: "1.0.0" },
    // "/api/items": { __scenarios: { default: [{ id: 1, title: "Item" }], empty: [] } },
  },
  ws: {
    // "*": { onOpen: [{ type: "hello" }], reply: (msg) => ({ type: "ack" }) },
  },
  events: [
    // { name: "status-changed", payload: { state: "connected" }, delay: 1200 },
  ],
  preload: {},
  screen: { label: "Mock remote screen", width: 1920, height: 1080 },
};
"""


def inject(html_path, platform, relativize, depth_prefix=""):
    d = os.path.dirname(os.path.abspath(html_path))
    shutil.copyfile(BRIDGE, os.path.join(d, "mock-bridge.js"))
    data_js = os.path.join(d, "mock-data.js")
    if not os.path.exists(data_js):
        open(data_js, "w", encoding="utf-8").write(STUB)
    src = open(html_path, encoding="utf-8", errors="ignore").read()
    src = re.sub(re.escape(MARK) + r".*?" + re.escape(MARK) + r"\s*", "", src, flags=re.S)
    tags = (f'{MARK}\n<script src="{depth_prefix}mock-bridge.js" data-platform="{platform}"></script>\n'
            f'<script src="{depth_prefix}mock-data.js"></script>\n'
            f'<script>window.__UI_MOCK_INSTALL_PRELOADS__&&__UI_MOCK_INSTALL_PRELOADS__()</script>\n{MARK}\n')
    m = re.search(r"<head[^>]*>", src, flags=re.I)
    if m:
        src = src[: m.end()] + "\n" + tags + src[m.end():]
    else:
        m = re.search(r"<html[^>]*>", src, flags=re.I)
        pos = m.end() if m else 0
        src = src[:pos] + "\n<head>\n" + tags + "</head>\n" + src[pos:]
    absolute = re.findall(r'\s(?:src|href)=["\']/(?!/)[^"\']*', src)
    if absolute and not relativize and not KEEP_ABS:
        print(f"[warn] {len(absolute)} root-absolute asset URLs (e.g.{absolute[0]}) -> relativizing automatically; pass --keep-absolute to skip")
        relativize = True
    if relativize:
        src = re.sub(r'(\s(?:src|href)=["\'])/(?!/)', r"\1./", src)
    # strip CSP meta that would block the inline helper script
    src = re.sub(r'<meta[^>]+http-equiv=["\']Content-Security-Policy["\'][^>]*>', "<!-- CSP removed by ui-replicator -->", src, flags=re.I)
    open(html_path, "w", encoding="utf-8").write(src)
    print(f"[ok] injected mock bridge ({platform}) into {html_path}")


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        print(__doc__)
        sys.exit(2)
    html = a[0]
    platform = a[a.index("--platform") + 1] if "--platform" in a else "web"
    rel = "--relativize" in a
    if "--keep-absolute" in a:
        global KEEP_ABS
        KEEP_ABS = True
    if "--all-html" in a:
        root = os.path.dirname(os.path.abspath(html))
        for dp, _, fns in os.walk(root):
            for fn in fns:
                if fn.endswith(".html"):
                    p = os.path.join(dp, fn)
                    depth = os.path.relpath(root, dp)
                    prefix = "" if depth == "." else depth.replace(os.sep, "/") + "/"
                    if prefix:
                        # sub pages reuse the root copies
                        s = open(p, encoding="utf-8", errors="ignore").read()
                        s = re.sub(re.escape(MARK) + r".*?" + re.escape(MARK) + r"\s*", "", s, flags=re.S)
                        open(p, "w", encoding="utf-8").write(s)
                        inject_sub(p, platform, rel, prefix)
                    else:
                        inject(p, platform, rel)
    else:
        inject(html, platform, rel)


def inject_sub(p, platform, rel, prefix):
    src = open(p, encoding="utf-8", errors="ignore").read()
    tags = (f'{MARK}\n<script src="{prefix}mock-bridge.js" data-platform="{platform}"></script>\n'
            f'<script src="{prefix}mock-data.js"></script>\n'
            f'<script>window.__UI_MOCK_INSTALL_PRELOADS__&&__UI_MOCK_INSTALL_PRELOADS__()</script>\n{MARK}\n')
    m = re.search(r"<head[^>]*>", src, flags=re.I)
    pos = m.end() if m else 0
    src = src[:pos] + "\n" + tags + src[pos:]
    if rel:
        src = re.sub(r'(\s(?:src|href)=["\'])/(?!/)', r"\1" + prefix, src)
    open(p, "w", encoding="utf-8").write(src)
    print(f"[ok] injected mock bridge ({platform}) into {p}")


if __name__ == "__main__":
    main()
