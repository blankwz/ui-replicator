# ui-replicator

An Agent Skill that replicates the complete UI layer (front end appearance and interaction details only, no real backend) of any GitHub repository, local code folder, or live web page URL into an offline, clickable HTML/React prototype with an interaction spec document.

## Highlights

- **Three-tier strategy**:
  - **Tier A (Web / Electron / Tauri / Wails / Capacitor)**: Runs the original front end with `mock-bridge.js` replacing backend/IPC/WebSocket/WebRTC calls.
  - **Tier B (Flutter / Compose Multiplatform / React Native)**: Compiles to Web when SDK is available, otherwise falls back to Tier C.
  - **Tier C (SwiftUI / AppKit / UIKit / Android Compose & XML / WPF & WinUI & Avalonia / Qt / GTK / Win32 / egui / ImGui / Cairo)**: Extracts a structured `ui_manifest.json` first, then translates screens using per-stack reference maps and `variant-starter`.
- **Unified preview shell**: Switch variants across Web, macOS, Windows, Linux, iOS, Android, macOS menu bar (`tray-mac`), and Windows tray (`tray-win`), with scenario switching (`empty` / `loading` / `error` / `auth`), theme toggle, and zoom.
- **Automated capture & verification**: Playwright screenshot runner (`capture.py`) with scripted hover/menu/tooltip/dialog states, console error check, pure-Python pixel diff (`screenshot_diff.py`), and a 20-point verification checklist.
- **Minimal prompt**: Give only a path or URL; the agent inspects first and asks concise multiple-choice questions only when scope/target/mock choices exist.

## Install

Clone this repository and symlink `ui-replicator/` into your agent's skills directory:

```bash
git clone https://github.com/blankwz/ui-replicator.git
ln -s "$PWD/ui-replicator/ui-replicator" ~/.claude/skills/ui-replicator
# Also works with ~/.gemini/config/skills, ~/.agents/skills, ~/.codex/skills
```

## Usage

```text
用 ui-replicator copy https://github.com/LewisOrton/tailremote
用 ui-replicator copy /path/to/local-repo
用 ui-replicator copy https://example.com
```

## Structure

```text
ui-replicator/
  SKILL.md                  # Full workflow, output contract, and default rules
  scripts/                  # fetch_repo.sh, detect_stack.py, extract_manifest.py,
                            # inject_mock.py, mock-bridge.js, capture.py, screenshot_diff.py
  templates/
    preview-shell/          # Multi-platform device-framed preview UI
    variant-starter/        # Zero-dependency starter (tokens.css, base.css, kit.js)
  references/               # Per-stack mapping guides, mock-bridge docs, templates, checklist
```
