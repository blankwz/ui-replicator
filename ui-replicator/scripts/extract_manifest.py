#!/usr/bin/env python3
"""Extract a structured UI manifest (screens, tokens, strings, interactions, assets, bridge calls).

Usage:
  extract_manifest.py <src-root> [--stack-json stack.json] [--out ui_manifest.json] [--md ui_manifest.md]
                      [--only-dirs dirA,dirB] [--limit 80]

Regex based and stack aware. Output is a set of LEADS with file:line, not a final answer:
open the referenced files and read them before implementing. Standard library only.
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

SKIP_DIRS = {
    ".git", "node_modules", "bower_components", "dist", "build", "out", "target", ".next", ".nuxt",
    ".svelte-kit", "Pods", "DerivedData", ".gradle", ".idea", ".vscode", "vendor", "third_party",
    "thirdparty", "3rdparty", "external", "deps", ".venv", "venv", "__pycache__", ".dart_tool",
    "bin", "obj", "coverage", ".cache", "site-packages", "Carthage", "test", "tests", "__tests__",
    "spec", "e2e", "fixtures", "benchmarks", "examples", "docs",
}
CODE_EXT = {
    ".swift", ".m", ".mm", ".h", ".kt", ".java", ".xml", ".xaml", ".axaml", ".cs", ".cpp", ".cc", ".cxx",
    ".c", ".hpp", ".rs", ".go", ".py", ".dart", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".vue", ".svelte",
    ".html", ".htm", ".qml", ".ui", ".rc", ".glade", ".blp", ".slint", ".css", ".scss", ".sass", ".less",
    ".strings", ".xcstrings", ".storyboard", ".xib", ".astro", ".json",
}
ASSET_EXT = {".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".icns", ".ttf", ".otf", ".woff", ".woff2", ".pdf", ".lottie"}
MAX_READ = 512 * 1024

def R(p, flags=0):
    return re.compile(p, flags)

# ---------------------------------------------------------------- screens
SCREEN_RULES = [
    ({".swift"}, R(r"\bstruct\s+(\w+)\s*:\s*(?:some\s+)?(?:\w+\s*,\s*)*View\b"), "SwiftUI View"),
    ({".swift"}, R(r"\bstruct\s+(\w+)\s*:\s*(?:\w+\s*,\s*)*App\b"), "SwiftUI App (root)"),
    ({".swift"}, R(r"\b(WindowGroup|Settings|MenuBarExtra|Window|DocumentGroup)\s*[\(\{]"), "SwiftUI Scene"),
    ({".swift", ".m", ".mm", ".h"}, R(r"\b(?:class|@interface)\s+(\w+)\s*:\s*(NS|UI)(ViewController|WindowController|Window|Panel|View|TableViewController|CollectionViewController|NavigationController|TabBarController)\b"), "AppKit/UIKit class"),
    ({".kt"}, R(r"@Composable\s*(?:\n\s*)?(?:(?:private|internal|public)\s+)?fun\s+(\w+(?:Screen|Page|Dialog|Sheet|Route|Pane|Panel|Window|App|Content|Drawer|Bar|Card|Item|View))\s*\("), "Compose screen/component"),
    ({".kt", ".java"}, R(r"\bclass\s+(\w+)\s*(?::|extends)\s*\w*(Activity|Fragment|DialogFragment|BottomSheetDialogFragment)\b"), "Android Activity/Fragment"),
    ({".kt"}, R(r"\bcomposable\s*\(\s*(?:route\s*=\s*)?\"([^\"]+)\""), "Compose nav route"),
    ({".xaml", ".axaml"}, R(r"<(Window|Page|UserControl|ContentPage|ContentDialog|Flyout)\b[^>]*x:Class=\"([^\"]+)\""), "XAML root"),
    ({".cs"}, R(r"\bclass\s+(\w+)\s*:\s*(Form|Window|Page|UserControl)\b"), ".NET window/page"),
    ({".rc"}, R(r"^\s*(\w+)\s+DIALOG(?:EX)?\b", re.M), "Win32 dialog resource"),
    ({".rc"}, R(r"^\s*(\w+)\s+MENU(?:EX)?\b", re.M), "Win32 menu resource"),
    ({".c", ".cpp", ".cc", ".h"}, R(r"CreateWindowEx[AW]?\s*\([^,]*,\s*(?:L)?\"?(\w+)"), "Win32 window class"),
    ({".ui"}, R(r"<class>(\w+)</class>"), "Qt .ui form"),
    ({".cpp", ".h", ".py"}, R(r"\bclass\s+(\w+)\s*(?::\s*public\s*|\()\s*(?:QtWidgets\.)?(QMainWindow|QDialog|QWidget)\b"), "Qt widget class"),
    ({".qml"}, R(r"^\s*(ApplicationWindow|Window|Page|Dialog|Popup|Drawer)\s*\{", re.M), "QML root"),
    ({".dart"}, R(r"\bclass\s+(\w+)\s+extends\s+(StatelessWidget|StatefulWidget|ConsumerWidget|HookWidget)\b"), "Flutter widget"),
    ({".rs"}, R(r"impl\s+(?:eframe::)?App\s+for\s+(\w+)"), "egui App"),
    ({".rs"}, R(r"fn\s+(\w*(?:window|panel|screen|page|dialog|view|ui)\w*)\s*\(\s*&?(?:mut\s+)?self\s*,\s*ui\s*:"), "egui panel fn"),
    ({".slint"}, R(r"export\s+component\s+(\w+)"), "Slint component"),
    ({".js", ".jsx", ".ts", ".tsx"}, R(r"<Route\b[^>]*\bpath=[\"'{]+([^\"'}]+)"), "Web route"),
    ({".js", ".jsx", ".ts", ".tsx", ".vue"}, R(r"\bpath\s*:\s*['\"](/[^'\"]*)['\"]"), "Web route"),
    ({".jsx", ".tsx"}, R(r"export\s+(?:default\s+)?function\s+([A-Z]\w*)\s*\("), "React component"),
    ({".jsx", ".tsx", ".js", ".ts"}, R(r"export\s+(?:default\s+)?const\s+([A-Z]\w*)\s*[:=]\s*(?:\([^)]*\)|\w+)\s*=>"), "React component"),
]
CUSTOM_SURFACE_FILE = R(r"(panel|window|dialog|popup|menu|tray|overlay|hud|toolbar|sidebar|osd|launcher|widget)[^/\\]*_?(draw|render|paint|layout)?", re.I)
CUSTOM_DRAW = R(r"\bcairo_\w+\(|ID2D1\w+|Gdiplus::|BeginPaint\s*\(|FillRect\s*\(|DrawText[WA]?\s*\(|SkCanvas|nvg\w+\(|wl_surface_\w+\(")
SCREEN_FILE_HINT = R(r"(pages?|views?|screens?|routes?|windows?|dialogs?)[/\\]", re.I)

# ---------------------------------------------------------------- tokens
HEX = R(r"(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
TOKEN_RULES = {
    "color": [
        R(r"rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}(?:\s*,\s*[\d.]+)?\s*\)"),
        R(r"hsla?\([^)]{5,40}\)"),
        R(r"Color\(\s*(?:\.sRGB\s*,\s*)?red:\s*[\d./]+\s*,\s*green:\s*[\d./]+\s*,\s*blue:\s*[\d./]+(?:\s*,\s*opacity:\s*[\d.]+)?\s*\)"),
        R(r"NSColor\(\s*(?:calibrated|srgb)?[Rr]ed:\s*[\d./]+[^)]*\)"),
        R(r"UIColor\(\s*red:\s*[\d./]+[^)]*\)"),
        R(r"Color\(\s*0x[0-9A-Fa-f]{6,8}\s*\)"),
        R(r"\bRGB\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*\)"),
        R(r"Color(?:32)?::from_rgba?\w*\([^)]{3,40}\)"),
        R(r"\b(?:Color|NSColor|UIColor)\.(?!clear\b|init\b)\w+\b"),
        R(r"MaterialTheme\.colorScheme\.\w+"),
    ],
    "font": [
        R(r"font-family\s*:\s*[^;}{]+"), R(r"font-size\s*:\s*[^;}{]+"), R(r"font-weight\s*:\s*[^;}{]+"),
        R(r"\.font\(\s*\.(?:system\([^)]*\)|\w+)(?:\.\w+\(\))*\s*\)"), R(r"\.fontWeight\(\.\w+\)"),
        R(r"fontSize\s*=\s*[\d.]+\.sp"), R(r"MaterialTheme\.typography\.\w+"),
        R(r"Font(?:Size|Family|Weight)=\"[^\"]+\""), R(r"NSFont\.\w+\([^)]*\)"), R(r"UIFont\.\w+\([^)]*\)"),
        R(r"FontId::\w+\([^)]*\)"), R(r"text-(?:xs|sm|base|lg|xl|[2-9]xl)\b"),
    ],
    "radius": [
        R(r"border-radius\s*:\s*[^;}{]+"), R(r"cornerRadius[:(]\s*[\d.]+"), R(r"RoundedRectangle\(cornerRadius:\s*[\d.]+"),
        R(r"RoundedCornerShape\([^)]*\)"), R(r"CornerRadius=\"[^\"]+\""), R(r"rounded(?:-\w+)?\b"), R(r"Rounding::\w+\([^)]*\)"),
    ],
    "spacing": [
        R(r"\.padding\([^)]{0,30}\)"), R(r"(?:padding|margin|gap)\s*:\s*[^;}{]+"), R(r"spacing:\s*[\d.]+"),
        R(r"\.padding\(\s*[\d.]+\.dp\s*\)"), R(r"(?:Padding|Margin)=\"[^\"]+\""),
    ],
    "shadow_blur": [
        R(r"box-shadow\s*:\s*[^;}{]+"), R(r"\.shadow\([^)]*\)"), R(r"backdrop-filter\s*:\s*[^;}{]+"),
        R(r"\.(?:ultraThin|thin|regular|thick|ultraThick)Material\b"), R(r"NSVisualEffectView|\.background\(\.\w+Material\)|Mica|Acrylic"),
        R(r"elevation\s*=\s*[\d.]+\.dp"),
    ],
    "window_size": [
        R(r"\.frame\((?:min|ideal|max)?[Ww]idth:\s*[\d.]+[^)]*\)"), R(r"\.defaultSize\([^)]*\)"),
        R(r"\"(?:width|height|minWidth|minHeight)\"\s*:\s*\d+"), R(r"BrowserWindow\(\s*\{[^}]{0,200}"),
        R(r"<Window\b[^>]*\b(?:Width|Height)=\"\d+\"[^>]*"), R(r"DIALOG(?:EX)?\s+\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+"),
        R(r"with_inner_size\([^)]*\)|inner_size\([^)]*\)"), R(r"resize\(\s*\d+\s*,\s*\d+\s*\)"),
    ],
}
CSS_VAR = R(r"(--[\w-]+)\s*:\s*([^;}{]+);")

# ---------------------------------------------------------------- strings
STRING_RULES = [
    ({".swift"}, R(r"\b(?:Text|Button|Label|Toggle|Section|Menu|TextField|SecureField|Picker|Link|NavigationLink|Tab)\(\s*\"([^\"\\]{1,90})\"")),
    ({".swift"}, R(r"\.(?:navigationTitle|help|alert|confirmationDialog|accessibilityLabel)\(\s*\"([^\"\\]{1,90})\"")),
    ({".swift", ".m", ".mm"}, R(r"(?:NSLocalizedString|String\(localized:)\s*\(?\s*@?\"([^\"\\]{1,90})\"")),
    ({".swift", ".m", ".mm"}, R(r"\b(?:title|stringValue|placeholderString|toolTip|message|informativeText|messageText)\s*=\s*@?\"([^\"\\]{1,90})\"")),
    ({".kt"}, R(r"\bText\(\s*(?:text\s*=\s*)?\"([^\"\\$]{1,90})\"")),
    ({".kt", ".java"}, R(r"(?:label|title|placeholder|contentDescription|text)\s*=\s*\{?\s*(?:Text\()?\"([^\"\\$]{1,90})\"")),
    ({".xml"}, R(r"<string\s+name=\"[^\"]+\"[^>]*>([^<]{1,120})</string>")),
    ({".xml"}, R(r"android:(?:text|hint|title|contentDescription)=\"([^\"@?][^\"]{0,90})\"")),
    ({".xaml", ".axaml"}, R(r"\b(?:Content|Text|Header|Title|ToolTip(?:Service\.ToolTip)?|PlaceholderText|Watermark|Description)=\"([^\"{][^\"]{0,90})\"")),
    ({".rc"}, R(r"\b(?:CAPTION|PUSHBUTTON|DEFPUSHBUTTON|LTEXT|RTEXT|CTEXT|GROUPBOX|CHECKBOX|AUTOCHECKBOX|AUTORADIOBUTTON|MENUITEM|POPUP|CONTROL)\s+\"([^\"]{1,90})\"")),
    ({".rc"}, R(r"^\s*IDS_\w+\s+\"([^\"]{1,120})\"", re.M)),
    ({".ui", ".glade"}, R(r"<(?:string|property name=\"(?:label|title|tooltip-text|placeholder-text)\"[^>]*)>([^<]{1,90})</")),
    ({".qml"}, R(r"\b(?:text|title|placeholderText)\s*:\s*(?:qsTr\()?\"([^\"]{1,90})\"")),
    ({".dart"}, R(r"\bText\(\s*['\"]([^'\"$\\]{1,90})['\"]")),
    ({".rs"}, R(r"\.(?:label|button|heading|checkbox|selectable_label|on_hover_text|menu_button|small|strong|text_edit_singleline)\(\s*(?:[\w&.]+\s*,\s*)?\"([^\"\\{]{1,90})\"")),
    ({".jsx", ".tsx", ".vue", ".svelte", ".html", ".htm", ".astro"}, R(r">\s*([A-Za-z\u4e00-\u9fff][^<>{}\n]{1,70}?)\s*<")),
    ({".jsx", ".tsx", ".vue", ".svelte", ".html", ".htm", ".js", ".ts"}, R(r"\b(?:placeholder|title|aria-label|alt|label)=\s*\"([^\"{}]{1,90})\"")),
    ({".strings"}, R(r"^\s*\"[^\"]+\"\s*=\s*\"([^\"]{1,120})\"\s*;", re.M)),
]

# ---------------------------------------------------------------- interactions
INTERACTION_RULES = {
    "hover": R(r"\.onHover\b|\.onContinuousHover|:hover\b|onMouseEnter|onMouseOver|onMouseLeave|mouseenter|mouseleave|PointerEntered|PointerExited|IsMouseOver|MouseEnter|MouseLeave|WM_MOUSEHOVER|WM_MOUSELEAVE|TrackMouseEvent|hoverable\(|collectIsHoveredAsState|\.hovered\(\)|enterEvent|leaveEvent|NSTrackingArea|mouseEntered|mouseExited|\bhover:"),
    "tooltip": R(r"\.help\(|[Tt]ool[Tt]ip|\btitle=\"|data-tip|setToolTip|TOOLTIPS_CLASS|TooltipBox|PlainTooltip|on_hover_text|on_hover_ui|\btoolTip\s*="),
    "context_menu": R(r"\.contextMenu\b|contextmenu|onContextMenu|ContextMenu|ContextFlyout|TrackPopupMenu|CreatePopupMenu|\bNSMenu\b|DropdownMenu|customContextMenuRequested|PopupMenu|context_menu\("),
    "menu_bar": R(r"CommandMenu|CommandGroup|\.commands\s*\{|NSMenuItem|MenuBarExtra|Menu\.buildFromTemplate|setApplicationMenu|<MenuBar|menu_bar\(|MENUITEM|QMenuBar|TopAppBar|Toolbar\(|\.toolbar\s*\{|ToolbarItem"),
    "shortcut": R(r"keyboardShortcut|accelerator|KeyboardAccelerator|InputGesture|KeyBinding|QKeySequence|QShortcut|\bACCELERATORS\b|onKeyDown|onKeyPress|keydown|keyup|hotkey|CommandOrControl|onPreviewKeyEvent|onKeyEvent|key_pressed|consume_key|WM_KEYDOWN|RegisterHotKey|performKeyEquivalent|keyDown\(with"),
    "gesture": R(r"onTapGesture|onLongPressGesture|DragGesture|MagnificationGesture|MagnifyGesture|RotationGesture|\.gesture\(|pointerInput|detectTapGestures|detectDragGestures|detectTransformGestures|combinedClickable|swipeable|SwipeToDismiss|anchoredDraggable|GestureDetector|Dismissible|UI\w+GestureRecognizer|NS\w+GestureRecognizer|ManipulationDelta|touchstart|touchmove|pointerdown|pointermove|onWheel|\bwheel\b|scrollWheel|magnify\(with|pinch|swipe"),
    "animation": R(r"withAnimation|\.animation\(|\.transition\(|matchedGeometryEffect|animate\w*AsState|AnimatedVisibility|AnimatedContent|Crossfade|updateTransition|\btransition\s*:|@keyframes|\banimation\s*:|<Storyboard|DoubleAnimation|QPropertyAnimation|NSAnimationContext|UIView\.animate|framer-motion|<motion\.|AnimationController|animate_bool|\.spring\(|easeInOut|ease-in-out|cubic-bezier|duration\s*:"),
    "focus": R(r"@FocusState|\.focused\(|:focus\b|focus-visible|focus-within|onFocus|onBlur|FocusRequester|onFocusChanged|GotFocus|LostFocus|setFocus|SetFocus|tabindex|tabIndex|autoFocus|autofocus|request_focus"),
    "disabled_state": R(r"\.disabled\(|\bdisabled\b|enabled\s*=\s*(?:false|!)|IsEnabled|EnableWindow|setEnabled|isEnabled\s*=|add_enabled"),
    "selection_state": R(r"isSelected|\bselected\b|aria-selected|aria-current|\.tag\(|selection:|SelectedItem|IsChecked|isOn:|checked\b|setChecked|\.active\b|activeClass"),
    "drag_drop": R(r"onDrop\b|\.onDrag\b|\.draggable\(|draggable=|dragstart|dragover|\bdrop\b\s*[=(]|DropTarget|AllowDrop|DragDrop|NSDraggingDestination|registerForDraggedTypes|dragAndDropSource|dropTarget|DragAcceptFiles|WM_DROPFILES"),
    "modal_popover": R(r"\.sheet\(|\.alert\(|\.popover\(|\.confirmationDialog|\.fullScreenCover|\.inspector\(|AlertDialog|ModalBottomSheet|BottomSheet|\bDialog\(|showModal|<dialog\b|MessageBox|NSAlert|NSPopover|QMessageBox|ContentDialog|showDialog|showModalBottomSheet|\bModal\b|Popover|Window::new\("),
    "toast_notification": R(r"\bToast\b|toast\(|Snackbar|UNUserNotification|NSUserNotification|new Notification\(|Notification\.requestPermission|ShowBalloonTip|NIF_INFO|sendNotification"),
    "loading_empty_error": R(r"ProgressView|ProgressBar|CircularProgressIndicator|LinearProgressIndicator|ActivityIndicator|NSProgressIndicator|spinner|Spinner|skeleton|Skeleton|isLoading|loading\b|ContentUnavailableView|EmptyState|emptyState|errorMessage|\.redacted\("),
    "cursor": R(r"\bcursor\s*:|NSCursor|\.pointerStyle|\.onHover.*cursor|SetCursor|Cursor=\"|CursorIcon::|setCursor|pointerHoverIcon"),
    "theme_dark_mode": R(r"prefers-color-scheme|colorScheme|isSystemInDarkTheme|darkColorScheme|RequestedTheme|ThemeVariant|\bdark:|data-theme|NSAppearance|effectiveAppearance|UIUserInterfaceStyle|Visuals::dark|setColorScheme"),
    "navigation": R(r"NavigationStack|NavigationSplitView|NavigationView|NavigationLink|TabView|\.tabItem|NavHost|navController\.navigate|BottomNavigation|NavigationBar\(|NavigationRail|NavigationDrawer|useNavigate|router\.push|<Link\b|<RouterLink|Frame\.Navigate|NavigationView\b|QStackedWidget|StackView|Navigator\.push|PageView|selectedTab|activeTab|currentPage"),
    "window_chrome": R(r"\.windowStyle|titlebarAppearsTransparent|hiddenTitleBar|fullSizeContentView|frame:\s*false|titleBarStyle|transparent:\s*true|decorations|ExtendsContentIntoTitleBar|SetTitleBar|WS_POPUP|WS_EX_LAYERED|DwmExtendFrame|isMovableByWindowBackground|-webkit-app-region|data-tauri-drag-region|alwaysOnTop|\.windowLevel|floating"),
}
BRIDGE_RULES = [
    ("tauri_invoke", R(r"\binvoke\s*(?:<[^>]*>)?\(\s*['\"`]([\w:./-]+)['\"`]")),
    ("tauri_event", R(r"\b(?:listen|emit|once)\s*(?:<[^>]*>)?\(\s*['\"`]([\w:./-]+)['\"`]")),
    ("electron_ipc", R(r"ipcRenderer\.(?:invoke|send|sendSync|on|once)\(\s*['\"`]([^'\"`]+)['\"`]")),
    ("electron_preload", R(r"contextBridge\.exposeInMainWorld\(\s*['\"`](\w+)['\"`]")),
    ("wails", R(r"window\.go\.(\w+\.\w+\.\w+)|from\s+['\"][^'\"]*wailsjs/go/([^'\"]+)['\"]")),
    ("fetch", R(r"\bfetch\(\s*[`'\"]([^`'\"]{1,120})")),
    ("axios", R(r"\baxios(?:\.\w+)?\(\s*[`'\"]([^`'\"]{1,120})|\baxios\.(?:get|post|put|patch|delete)\(\s*[`'\"]([^`'\"]{1,120})")),
    ("websocket", R(r"new\s+WebSocket\(\s*([^)]{1,120})\)")),
    ("eventsource", R(r"new\s+EventSource\(\s*([^)]{1,120})\)")),
    ("webrtc", R(r"(new\s+RTCPeerConnection|getDisplayMedia|getUserMedia|createDataChannel)")),
    ("webkit_bridge", R(r"window\.webkit\.messageHandlers\.(\w+)|window\.chrome\.webview\.postMessage|window\.external\.\w+")),
]

WIN32_STD_CLASSES = {
    "STATIC", "BUTTON", "EDIT", "LISTBOX", "COMBOBOX", "SCROLLBAR", "MDICLIENT", "TOOLTIPS_CLASS",
    "TOOLTIPS_CLASSW", "TOOLTIPS_CLASSA", "WC_BUTTON", "WC_STATIC", "WC_EDIT", "WC_LISTVIEW", "WC_TREEVIEW",
    "WC_COMBOBOX", "WC_TABCONTROL", "PROGRESS_CLASS", "TRACKBAR_CLASS", "UPDOWN_CLASS", "STATUSCLASSNAME",
    "TOOLBARCLASSNAME", "REBARCLASSNAME", "WC_LINK", "NULL", "0",
}


def rel(root, p):
    return os.path.relpath(p, root)

def lineno(txt, idx):
    return txt.count("\n", 0, idx) + 1

def snippet(txt, idx, width=140):
    s = txt.rfind("\n", 0, idx) + 1
    e = txt.find("\n", idx)
    e = len(txt) if e == -1 else e
    return txt[s:e].strip()[:width]

def norm_color(s):
    s = s.strip()
    if s.startswith("#") and len(s) == 4:
        s = "#" + "".join(c * 2 for c in s[1:])
    return s.lower() if s.startswith("#") else s

def parse_colorset(path):
    try:
        data = json.load(open(path, encoding="utf-8"))
    except Exception:
        return None
    out = {}
    for c in data.get("colors", []):
        comps = (c.get("color") or {}).get("components") or {}
        appearance = "any"
        for a in c.get("appearances", []) or []:
            if a.get("value") in ("dark", "light"):
                appearance = a["value"]
        if comps:
            def cv(v):
                v = str(v)
                if v.startswith("0x"):
                    return int(v, 16)
                f = float(v)
                return int(round(f * 255)) if f <= 1.0 and "." in v else int(f)
            try:
                r, g, b = cv(comps.get("red", 0)), cv(comps.get("green", 0)), cv(comps.get("blue", 0))
                a = float(comps.get("alpha", 1))
                out[appearance] = f"#{r:02x}{g:02x}{b:02x}" + ("" if a >= 1 else f" a={a:.2f}")
            except Exception:
                pass
    return out or None

def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    root = os.path.abspath(a[0])
    def opt(name, default=None):
        return a[a.index(name) + 1] if name in a else default
    out_path = opt("--out")
    md_path = opt("--md")
    limit = int(opt("--limit", "80"))
    only_dirs = [d.strip() for d in (opt("--only-dirs", "") or "").split(",") if d.strip()]
    stack_info = None
    if opt("--stack-json"):
        try:
            stack_info = json.load(open(opt("--stack-json"), encoding="utf-8"))
        except Exception as e:
            print(f"[warn] cannot read stack json: {e}", file=sys.stderr)

    screens = []
    seen_screen = set()
    tokens = {k: Counter() for k in TOKEN_RULES}
    hex_colors = Counter()
    css_vars = {}
    named_colors = {}
    strings = Counter()
    string_src = {}
    interactions = defaultdict(list)
    inter_files = defaultdict(Counter)
    bridge = defaultdict(Counter)
    bridge_src = {}
    assets = defaultdict(list)
    file_score = Counter()
    i18n_files = []
    files_scanned = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_DIRS and not d.startswith(".")
                       and not d.lower().endswith(("tests", "test", "uitests", "testing"))]
        rdir = rel(root, dirpath)
        if only_dirs and rdir != "." and not any(rdir == d or rdir.startswith(d.rstrip("/") + os.sep) or d.startswith(rdir + os.sep) for d in only_dirs):
            continue
        # xcassets colorsets
        if dirpath.endswith(".colorset") and "Contents.json" in filenames:
            c = parse_colorset(os.path.join(dirpath, "Contents.json"))
            if c:
                named_colors[os.path.basename(dirpath)[:-9]] = c
            continue
        for fn in filenames:
            p = os.path.join(dirpath, fn)
            rp = rel(root, p)
            ext = os.path.splitext(fn)[1].lower()
            if ext in ASSET_EXT:
                kind = "font" if ext in (".ttf", ".otf", ".woff", ".woff2") else ("icon" if (ext in (".svg", ".ico", ".icns") or "icon" in rp.lower()) else "image")
                if len(assets[kind]) < 400:
                    assets[kind].append(rp)
                continue
            if ext not in CODE_EXT:
                continue
            if only_dirs and not any(rp.startswith(d.rstrip("/") + os.sep) for d in only_dirs):
                continue
            if ext == ".json":
                low = rp.lower()
                if re.search(r"(locales?|i18n|lang|translations?|messages)[/\\]", low) or re.search(r"(^|[/\\])(en|en-us|en_us|zh|zh-cn)\.json$", low):
                    i18n_files.append(rp)
                    try:
                        data = json.load(open(p, encoding="utf-8"))
                        def walk(o):
                            if isinstance(o, dict):
                                for v in o.values():
                                    walk(v)
                            elif isinstance(o, str) and 0 < len(o) <= 120:
                                strings[o] += 1
                                string_src.setdefault(o, rp)
                        walk(data)
                    except Exception:
                        pass
                continue
            try:
                if os.path.getsize(p) > MAX_READ * 3:
                    continue
                txt = open(p, encoding="utf-8", errors="ignore").read(MAX_READ)
            except OSError:
                continue
            files_scanned += 1
            if ext in (".xcstrings",):
                i18n_files.append(rp)
                continue
            if ext == ".strings":
                i18n_files.append(rp)
            # screens
            for exts, rx, kind in SCREEN_RULES:
                if ext in exts:
                    if kind == "SwiftUI Scene" and not re.search(r":\s*App\b|some\s+Scene", txt):
                        continue
                    for m in rx.finditer(txt):
                        name = (m.group(1) or m.group(0)) if m.groups() else m.group(0)
                        if kind == "XAML root":
                            name = m.group(2).split(".")[-1]
                        if kind == "Win32 window class" and (name.upper() in WIN32_STD_CLASSES or name.lower().startswith(("msctls", "sys", "tooltips", "rich"))):
                            continue
                        key = (kind, name, rp)
                        if key in seen_screen:
                            continue
                        seen_screen.add(key)
                        screens.append({"name": name, "kind": kind, "file": rp, "line": lineno(txt, m.start())})
            if ext in (".vue", ".svelte", ".astro") and SCREEN_FILE_HINT.search(rp):
                screens.append({"name": os.path.splitext(fn)[0], "kind": "Web page file", "file": rp, "line": 1})
            if ext == ".xml" and (os.sep + "res" + os.sep + "layout") in (os.sep + rp):
                screens.append({"name": os.path.splitext(fn)[0], "kind": "Android layout", "file": rp, "line": 1})
            if ext in (".html", ".htm"):
                screens.append({"name": fn, "kind": "HTML page", "file": rp, "line": 1})
            if ext in (".c", ".cc", ".cpp", ".rs", ".zig", ".m", ".mm") and CUSTOM_SURFACE_FILE.search(fn) and CUSTOM_DRAW.search(txt):
                screens.append({"name": os.path.splitext(fn)[0], "kind": "Custom-drawn surface (read layout+draw+events files together)", "file": rp, "line": 1})
            # tokens
            for m in HEX.finditer(txt):
                ctx = txt[max(0, m.start() - 12):m.start()]
                if ext in (".c", ".cpp", ".h", ".py", ".rs", ".go", ".sh") and "color" not in ctx.lower() and "\"" not in ctx and "'" not in ctx:
                    continue
                if ext in (".html", ".htm", ".jsx", ".tsx") and ("href" in ctx or "&" in ctx):
                    continue
                hex_colors[norm_color(m.group(0))] += 1
            for cat, rules in TOKEN_RULES.items():
                for rx in rules:
                    for m in rx.finditer(txt):
                        v = re.sub(r"\s+", " ", m.group(0)).strip()[:90]
                        tokens[cat][v] += 1
            if ext in (".css", ".scss", ".sass", ".less", ".vue", ".svelte", ".html", ".htm"):
                for m in CSS_VAR.finditer(txt):
                    css_vars.setdefault(m.group(1), m.group(2).strip()[:80])
            if ext == ".xml" and re.search(r"<color\s+name=", txt):
                for m in re.finditer(r"<color\s+name=\"([^\"]+)\"[^>]*>([^<]+)</color>", txt):
                    named_colors[m.group(1)] = {"any": m.group(2).strip()}
            if ext in (".xaml", ".axaml"):
                for m in re.finditer(r"<(?:Color|SolidColorBrush)\s+x:Key=\"([^\"]+)\"[^>]*?(?:Color=\"([^\"]+)\"[^>]*/>|>([^<]+)<)", txt):
                    named_colors[m.group(1)] = {"any": (m.group(2) or m.group(3) or "").strip()}
            # strings
            for exts, rx in STRING_RULES:
                if ext in exts:
                    for m in rx.finditer(txt):
                        s = (m.group(1) or "").strip()
                        if len(s) < 2 or re.fullmatch(r"[\W\d_]+", s) or re.search(r"[{}();=]|=>|&&|\|\|", s):
                            continue
                        strings[s] += 1
                        string_src.setdefault(s, f"{rp}:{lineno(txt, m.start())}")
            # interactions
            for cat, rx in INTERACTION_RULES.items():
                for m in rx.finditer(txt):
                    inter_files[cat][rp] += 1
                    file_score[rp] += 1
                    if sum(1 for x in interactions[cat] if x["file"] == rp) < 6:
                        interactions[cat].append({"file": rp, "line": lineno(txt, m.start()), "match": m.group(0)[:40], "code": snippet(txt, m.start())})
            # bridge
            if ext in (".js", ".jsx", ".ts", ".tsx", ".mjs", ".vue", ".svelte", ".html", ".htm"):
                is_tauri = "@tauri-apps" in txt or "__TAURI" in txt
                for kind, rx in BRIDGE_RULES:
                    if kind.startswith("tauri") and not is_tauri:
                        continue
                    for m in rx.finditer(txt):
                        v = next((g for g in m.groups() if g), m.group(0))[:120]
                        bridge[kind][v] += 1
                        bridge_src.setdefault((kind, v), f"{rp}:{lineno(txt, m.start())}")

    # screen ranking: prioritise top-level-looking names
    def screen_rank(s):
        n = s["name"]
        pri = 0 if re.search(r"(App|Main|Root|Content|Home|Window|Screen|Page|Settings|Preferences|Dialog|Sheet|Login|Onboarding|Menu|Tray)", n) else 1
        return (pri, s["kind"], s["file"], s["line"])
    screens.sort(key=screen_rank)

    def top(counter, n):
        return [{"value": k, "count": v} for k, v in counter.most_common(n)]

    manifest = {
        "root": root,
        "files_scanned": files_scanned,
        "stacks": [{k: s[k] for k in ("stack", "tier", "platform", "roots", "file_count")} for s in (stack_info or {}).get("stacks", [])],
        "read_first": [{"file": f, "interaction_hits": c} for f, c in file_score.most_common(40)],
        "screens": screens[: limit * 3],
        "screen_count": len(screens),
        "tokens": {
            "hex_colors": top(hex_colors, 60),
            "named_colors": named_colors,
            "css_variables": dict(list(css_vars.items())[:200]),
            **{cat: top(c, 40) for cat, c in tokens.items()},
        },
        "strings": [{"text": k, "count": v, "src": string_src.get(k)} for k, v in strings.most_common(limit * 4)],
        "string_count": len(strings),
        "i18n_files": i18n_files[:50],
        "interactions": {cat: {"total_hits": sum(inter_files[cat].values()),
                               "top_files": [f for f, _ in inter_files[cat].most_common(8)],
                               "samples": interactions[cat][:limit]} for cat in INTERACTION_RULES},
        "bridge_calls": {k: [{"value": v, "count": c, "src": bridge_src.get((k, v))} for v, c in cnt.most_common(60)] for k, cnt in bridge.items()},
        "assets": {k: v[:200] for k, v in assets.items()},
        "asset_counts": {k: len(v) for k, v in assets.items()},
    }

    js = json.dumps(manifest, ensure_ascii=False, indent=2)
    if out_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        open(out_path, "w", encoding="utf-8").write(js)
    else:
        print(js)

    if md_path:
        L = [f"# UI manifest summary\n", f"- root: `{root}`", f"- files scanned: {files_scanned}",
             f"- screens found: {len(screens)}  strings: {len(strings)}  assets: {manifest['asset_counts']}", ""]
        if manifest["stacks"]:
            L.append("## Stacks")
            for s in manifest["stacks"]:
                L.append(f"- [{s['tier']}] {s['stack']} ({s['platform']}) roots={s['roots'][:3]} files={s['file_count']}")
            L.append("")
        L.append("## Read these files first (most interaction signals)")
        for r in manifest["read_first"][:25]:
            L.append(f"- `{r['file']}` ({r['interaction_hits']})")
        L.append("\n## Screens / windows / components (top 60)")
        for s in screens[:60]:
            L.append(f"- {s['name']} — {s['kind']} — `{s['file']}:{s['line']}`")
        L.append("\n## Design tokens")
        L.append("Hex colors: " + ", ".join(f"`{c['value']}`x{c['count']}" for c in manifest["tokens"]["hex_colors"][:30]))
        if named_colors:
            L.append("\nNamed colors: " + ", ".join(f"`{k}`={v}" for k, v in list(named_colors.items())[:40]))
        if css_vars:
            L.append("\nCSS variables: " + ", ".join(f"`{k}: {v}`" for k, v in list(css_vars.items())[:40]))
        for cat in TOKEN_RULES:
            vals = manifest["tokens"][cat][:12]
            if vals:
                L.append(f"\n{cat}: " + "; ".join(f"`{v['value']}`x{v['count']}" for v in vals))
        L.append("\n## Interactions (hits / top files)")
        for cat, d in manifest["interactions"].items():
            if d["total_hits"]:
                L.append(f"- **{cat}**: {d['total_hits']} hits — " + ", ".join(f"`{f}`" for f in d["top_files"][:4]))
        L.append("\n## Bridge calls (front end -> backend; mock these in tier A)")
        for k, lst in manifest["bridge_calls"].items():
            L.append(f"- {k}: " + ", ".join(f"`{x['value']}`" for x in lst[:15]))
        L.append("\n## Sample UI strings (top 60)")
        for s in manifest["strings"][:60]:
            L.append(f"- \"{s['text']}\" ({s['src']})")
        open(md_path, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"[ok] screens={len(screens)} strings={len(strings)} files={files_scanned} -> {out_path or 'stdout'}", file=sys.stderr)

if __name__ == "__main__":
    main()
