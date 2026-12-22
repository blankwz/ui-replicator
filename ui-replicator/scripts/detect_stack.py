#!/usr/bin/env python3
"""Detect every UI technology stack inside a source tree.

Usage: detect_stack.py <src-root> [--max-files 60000]
Prints JSON to stdout: {"root":..., "stacks":[{stack, tier, platform, roots, file_count, evidence, entry_hints}], ...}
Standard library only.
"""
import json
import os
import re
import sys
from collections import defaultdict

SKIP_DIRS = {
    ".git", "node_modules", "bower_components", "dist", "build", "out", "target", ".next", ".nuxt",
    ".svelte-kit", "Pods", "DerivedData", ".gradle", ".idea", ".vscode", "vendor", "third_party",
    "thirdparty", "3rdparty", "external", "deps", ".venv", "venv", "__pycache__", ".dart_tool",
    "bin", "obj", "coverage", ".cache", "site-packages", "Carthage",
}
TEXT_EXT = {
    ".swift", ".m", ".mm", ".h", ".kt", ".kts", ".java", ".xml", ".xaml", ".axaml", ".cs", ".cpp", ".cc",
    ".cxx", ".c", ".hpp", ".rs", ".go", ".py", ".dart", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte",
    ".html", ".htm", ".qml", ".ui", ".rc", ".glade", ".blp", ".slint", ".json", ".toml", ".yaml", ".yml",
    ".gradle", ".csproj", ".storyboard", ".xib", ".astro",
}
MAX_READ = 256 * 1024

# stack id -> (tier, platform, description)
STACKS = {
    "web-react": ("A", "web", "React web front end"),
    "web-vue": ("A", "web", "Vue web front end"),
    "web-svelte": ("A", "web", "Svelte web front end"),
    "web-angular": ("A", "web", "Angular web front end"),
    "web-solid": ("A", "web", "SolidJS web front end"),
    "web-preact": ("A", "web", "Preact web front end"),
    "web-lit": ("A", "web", "Lit / web components"),
    "web-static": ("A", "web", "Plain HTML/CSS/JS"),
    "electron": ("A", "desktop", "Electron shell (front end is web)"),
    "tauri": ("A", "desktop", "Tauri shell (front end is web)"),
    "wails": ("A", "desktop", "Wails shell (front end is web)"),
    "capacitor": ("A", "mobile", "Capacitor/Ionic (front end is web)"),
    "react-native": ("B", "mobile", "React Native / Expo"),
    "flutter": ("B", "mobile+desktop", "Flutter"),
    "compose-multiplatform": ("B", "mobile+desktop", "Compose Multiplatform"),
    "swiftui": ("C", "apple", "SwiftUI"),
    "uikit": ("C", "ios", "UIKit (iOS)"),
    "appkit": ("C", "macos", "AppKit / Cocoa (macOS)"),
    "android-compose": ("C", "android", "Jetpack Compose"),
    "android-xml": ("C", "android", "Android XML layouts / Views"),
    "wpf-winui-xaml": ("C", "windows", "WPF / WinUI / UWP / MAUI XAML"),
    "avalonia": ("C", "desktop", "Avalonia XAML"),
    "winforms": ("C", "windows", "WinForms"),
    "win32": ("C", "windows", "Win32 / MFC / .rc dialogs"),
    "qt-widgets": ("C", "desktop", "Qt Widgets (.ui / QWidget)"),
    "qt-qml": ("C", "desktop", "Qt Quick / QML"),
    "gtk": ("C", "linux", "GTK (C/Python/Rust/Vala)"),
    "wxwidgets": ("C", "desktop", "wxWidgets"),
    "egui": ("C", "desktop", "egui / eframe (Rust)"),
    "iced": ("C", "desktop", "iced (Rust)"),
    "slint": ("C", "desktop", "Slint"),
    "imgui": ("C", "desktop", "Dear ImGui"),
    "tkinter": ("C", "desktop", "Tkinter"),
    "pyqt": ("C", "desktop", "PyQt / PySide"),
    "fyne": ("C", "desktop", "Fyne (Go)"),
    "macos-menubar": ("C", "macos", "macOS menu bar / status item"),
    "tray": ("C", "desktop", "System tray UI"),
    "custom-drawn": ("C", "desktop", "Custom-drawn UI (Cairo/Direct2D/GDI/Wayland layer-shell/Skia/NanoVG): read the draw + layout code for exact geometry"),
}

CONTENT_RULES = [
    # (stack, extension set, regex)
    ("swiftui", {".swift"}, re.compile(r"^\s*import\s+SwiftUI\b", re.M)),
    ("uikit", {".swift", ".m", ".mm", ".h"}, re.compile(r"import\s+UIKit\b|#import\s+<UIKit/")),
    ("appkit", {".swift", ".m", ".mm", ".h"}, re.compile(r"import\s+(AppKit|Cocoa)\b|#import\s+<(AppKit|Cocoa)/")),
    ("macos-menubar", {".swift", ".m", ".mm"}, re.compile(r"NSStatusItem|NSStatusBar|MenuBarExtra")),
    ("android-compose", {".kt"}, re.compile(r"@Composable")),
    ("android-xml", {".kt", ".java"}, re.compile(r"setContentView\(|extends\s+(AppCompat)?Activity|:\s*(AppCompat)?Activity\(\)|Fragment\(\)")),
    ("winforms", {".cs"}, re.compile(r"System\.Windows\.Forms|:\s*Form\b")),
    ("win32", {".c", ".cpp", ".cc", ".cxx", ".h", ".hpp"}, re.compile(r"CreateWindowEx[AW]?\s*\(|DialogBox(Param)?[AW]?\s*\(|RegisterClassEx[AW]?\s*\(|Shell_NotifyIcon|CDialogEx?\b")),
    ("tray", {".c", ".cpp", ".cc", ".h", ".rs", ".go", ".py", ".cs", ".swift", ".js", ".ts"}, re.compile(r"Shell_NotifyIcon|NOTIFYICONDATA|SystemTray|TrayIcon|systray|QSystemTrayIcon|NSStatusItem|new Tray\(|StatusNotifierItem|AppIndicator")),
    ("qt-widgets", {".cpp", ".cc", ".h", ".hpp", ".py"}, re.compile(r"\bQ(Main)?Window\b|\bQWidget\b|\bQDialog\b|QApplication")),
    ("pyqt", {".py"}, re.compile(r"from\s+(PyQt[56]|PySide[26])\b|import\s+(PyQt[56]|PySide[26])")),
    ("gtk", {".c", ".h", ".py", ".rs", ".vala", ".cpp"}, re.compile(r"gtk_window_new|gtk_application_new|Gtk\.(Application)?Window|gi\.require_version\(['\"]Gtk|use\s+gtk4?::|adw::|libadwaita")),
    ("wxwidgets", {".cpp", ".h", ".py"}, re.compile(r"#include\s+<wx/|wxFrame\b|import\s+wx\b")),
    ("egui", {".rs"}, re.compile(r"\begui::|\beframe::")),
    ("iced", {".rs"}, re.compile(r"\biced::")),
    ("imgui", {".cpp", ".cc", ".h", ".rs", ".py"}, re.compile(r"ImGui::Begin|imgui::|import\s+imgui")),
    ("tkinter", {".py"}, re.compile(r"import\s+tkinter|from\s+tkinter|import\s+customtkinter")),
    ("fyne", {".go"}, re.compile(r"fyne\.io/fyne")),
    ("custom-drawn", {".c", ".cpp", ".cc", ".h", ".rs", ".zig"}, re.compile(r"\bcairo_\w+\(|ID2D1\w+|Direct2D|Gdiplus::|BeginPaint\s*\(|wl_surface_\w+\(|zwlr_layer_shell|SkCanvas|nanovg|nvg\w+\(|sk_canvas|SDL_RenderFill|glfwCreateWindow")),
    ("electron", {".js", ".ts", ".mjs", ".cjs"}, re.compile(r"require\(['\"]electron['\"]\)|from\s+['\"]electron['\"]")),
    ("compose-multiplatform", {".kts", ".gradle"}, re.compile(r"org\.jetbrains\.compose|compose\.desktop|wasmJs\(")),
]

EXT_RULES = {
    ".storyboard": "uikit", ".xib": "appkit-or-uikit", ".xaml": "wpf-winui-xaml", ".axaml": "avalonia",
    ".rc": "win32", ".ui": "qt-widgets", ".qml": "qt-qml", ".glade": "gtk", ".blp": "gtk", ".slint": "slint",
    ".vue": "web-vue", ".svelte": "web-svelte", ".dart": "flutter",
}

PKG_DEPS = [
    ("electron", ["electron"]),
    ("tauri", ["@tauri-apps/api", "@tauri-apps/cli"]),
    ("capacitor", ["@capacitor/core", "@ionic/react", "@ionic/vue", "@ionic/angular"]),
    ("react-native", ["react-native", "expo"]),
    ("web-react", ["react", "react-dom", "next"]),
    ("web-vue", ["vue", "nuxt"]),
    ("web-svelte", ["svelte", "@sveltejs/kit"]),
    ("web-angular", ["@angular/core"]),
    ("web-solid", ["solid-js"]),
    ("web-preact", ["preact"]),
    ("web-lit", ["lit", "lit-element"]),
]


def rel(root, p):
    r = os.path.relpath(p, root)
    return "." if r == "." else r


def top_root(relpath, depth=2):
    parts = relpath.split(os.sep)[:-1]
    return os.sep.join(parts[:depth]) if parts else "."


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    root = os.path.abspath(args[0])
    max_files = 60000
    if "--max-files" in args:
        max_files = int(args[args.index("--max-files") + 1])

    hits = defaultdict(lambda: {"files": set(), "evidence": [], "roots": defaultdict(int)})
    ext_count = defaultdict(int)
    html_files = []
    pkg_jsons = []
    scanned = 0

    def add(stack, relpath, why):
        h = hits[stack]
        h["files"].add(relpath)
        h["roots"][top_root(relpath)] += 1
        if len(h["evidence"]) < 8:
            h["evidence"].append(f"{relpath}: {why}")

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_DIRS and not d.startswith(".")
                       and not d.lower().endswith(("tests", "test", "uitests", "testing", "examples", "benchmarks"))
                       and not d.endswith((".xcassets", ".imageset", ".lproj"))]
        for fn in filenames:
            scanned += 1
            if scanned > max_files:
                break
            p = os.path.join(dirpath, fn)
            rp = rel(root, p)
            ext = os.path.splitext(fn)[1].lower()
            ext_count[ext] += 1
            if fn == "package.json":
                pkg_jsons.append(p)
            elif fn == "pubspec.yaml":
                try:
                    if "flutter" in open(p, encoding="utf-8", errors="ignore").read():
                        add("flutter", rp, "pubspec.yaml depends on flutter")
                except OSError:
                    pass
            elif fn in ("tauri.conf.json", "Tauri.toml") or (fn == "Cargo.toml" and "src-tauri" in rp):
                add("tauri", rp, fn)
            elif fn == "wails.json":
                add("wails", rp, "wails.json")
            elif fn in ("capacitor.config.json", "capacitor.config.ts"):
                add("capacitor", rp, fn)
            elif fn == "AndroidManifest.xml":
                add("android-xml", rp, "AndroidManifest.xml")
            if ext in (".html", ".htm") and "test" not in rp.lower():
                html_files.append(rp)
            if ext == ".xml" and (os.sep + "res" + os.sep + "layout") in (os.sep + rp):
                add("android-xml", rp, "res/layout xml")
            if ext in EXT_RULES:
                st = EXT_RULES[ext]
                if st == "appkit-or-uikit":
                    st = "appkit" if "mac" in rp.lower() else "uikit"
                if ext == ".ui":
                    try:
                        head = open(p, encoding="utf-8", errors="ignore").read(400)
                    except OSError:
                        head = ""
                    if "<interface" in head:
                        st = "gtk"
                    elif "<ui version" not in head:
                        continue
                if ext == ".xaml" and "Avalonia" in rp:
                    st = "avalonia"
                add(st, rp, f"*{ext} file")
            if ext in TEXT_EXT:
                try:
                    if os.path.getsize(p) > MAX_READ * 4:
                        continue
                    with open(p, encoding="utf-8", errors="ignore") as f:
                        txt = f.read(MAX_READ)
                except OSError:
                    continue
                for stack, exts, rx in CONTENT_RULES:
                    if ext in exts:
                        m = rx.search(txt)
                        if m:
                            add(stack, rp, m.group(0).strip()[:60])
                if ext in (".js", ".ts") and "wailsjs" in rp:
                    add("wails", rp, "wailsjs bindings")

    # package.json dependencies
    web_roots = []
    for pj in pkg_jsons:
        rp = rel(root, pj)
        try:
            data = json.load(open(pj, encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        deps = {}
        for k in ("dependencies", "devDependencies", "peerDependencies"):
            deps.update(data.get(k) or {})
        found = False
        for stack, names in PKG_DEPS:
            for n in names:
                if n in deps:
                    add(stack, rp, f"package.json dep {n}@{deps[n]}")
                    found = True
                    break
        scripts = data.get("scripts") or {}
        web_roots.append({
            "dir": os.path.dirname(rp) or ".",
            "name": data.get("name"),
            "scripts": {k: v for k, v in scripts.items() if k in ("dev", "build", "start", "preview", "serve")},
            "has_framework": found,
            "bundler": next((b for b in ("vite", "webpack", "next", "@angular/cli", "parcel", "rollup", "esbuild", "react-scripts") if b in deps), None),
        })

    # static html (no framework) -> web-static
    framework_web = any(s.startswith("web-") and s != "web-static" for s in hits)
    if html_files and not framework_web:
        for h in html_files[:50]:
            add("web-static", h, "html file")

    stacks = []
    for sid, h in hits.items():
        tier, platform, desc = STACKS.get(sid, ("C", "unknown", sid))
        roots = sorted(h["roots"].items(), key=lambda kv: -kv[1])[:6]
        entry = []
        files = sorted(h["files"])
        for f in files:
            b = os.path.basename(f)
            if re.search(r"(App|Main|main|index|MainWindow|ContentView|AppDelegate|MainActivity|Program|app)\.\w+$", b):
                entry.append(f)
        stacks.append({
            "stack": sid,
            "description": desc,
            "tier": tier,
            "platform": platform,
            "file_count": len(files),
            "roots": [r for r, _ in roots],
            "entry_hints": entry[:10],
            "evidence": h["evidence"],
        })
    # drop weak noise: qt-widgets via mere word matches when tiny; tray only as info
    stacks.sort(key=lambda s: ({"A": 0, "B": 1, "C": 2}[s["tier"]], -s["file_count"]))

    out = {
        "root": root,
        "scanned_files": scanned,
        "top_extensions": dict(sorted(ext_count.items(), key=lambda kv: -kv[1])[:20]),
        "web_packages": web_roots,
        "stacks": stacks,
        "notes": [
            "Shell stacks (electron/tauri/wails/capacitor) mean the real UI is the web front end listed in web_packages.",
            "'tray' and 'macos-menubar' are auxiliary surfaces: replicate them as small popover variants (platform=tray).",
            "Low file_count with only word-match evidence may be false positives; confirm by opening evidence files.",
        ],
    }
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
