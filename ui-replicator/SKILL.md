---
name: ui-replicator
description: >-
  Replicate the complete UI layer (front end only, no real functionality) of any GitHub repo, local
  code folder, or live web page URL as a runnable, clickable HTML/React prototype so the user can see,
  learn and reuse it. Covers web (React/Vue/Svelte/plain HTML), desktop (Electron/Tauri/Wails/SwiftUI/
  AppKit/WPF/WinUI/Avalonia/Qt/GTK/Win32/egui/Flutter) and mobile (iOS SwiftUI/UIKit, Android Compose/
  XML, Flutter, React Native). Captures fine interaction details: hover, pressed, focus, disabled,
  tooltips, context menus, shortcuts, gestures, animations. User only needs to provide a path or URL;
  the agent proactively asks concise multiple-choice questions when scope/mock/target choices exist.
  中文触发：复刻界面 / 提取 UI / 看看这个仓库的 GUI 长什么样 / 把这个 App 的页面做成 HTML /
  学习它的前端交互细节 / ui 复刻 / copy 这个项目或网页的界面。
argument-hint: "<github-url | local-path | web-url>"
---

# ui-replicator：任意仓库 / 目录 / 网页的 UI 层复刻

目标：用户只需提供一个 **GitHub 仓库、本地文件夹或线上网页 URL**，自动输出一个**可在浏览器中打开、可点击、细节到悬停态**的 UI 复刻原型，
外加一份**交互细节说明文档**。只复刻外观与交互，不实现业务功能（全部用假数据）。

核心原则：**用户只给目标，不写长提示词；能运行原代码就绝不翻译；有范围或 mock 分歧时先侦察再向用户发选择题确认；最后截图并按清单自检。**

## 默认必做项（无需用户提醒，每次自动执行）
1. **自动补齐 Mock 数据**：A 档前端必须补齐 `mock-data.js`，让界面默认进入“有数据 / 已连接”的真实可用态，并附带 `empty` / `loading` / `error`（及源码有的 `auth` 等）场景。
2. **自动截取交互态图**：每次必须写 `analysis/actions.json` 并至少截取 3-5 张交互状态图（hover / 右键菜单 / tooltip / 弹窗 / 弹层等），且亲自读图检查画面无错位、无报错。
3. **自动执行 20 条验收自检**：最后必须按 `references/verification.md` 逐条自检并写入 `REPORT.md`。

## 主动拷问规则（先侦察，再出选择题，最多问 1 轮）
用户往往只发一句“用 ui-replicator 复刻 `<路径或网址>`”。**不要反问空泛问题**，必须先完成第 1-2 步侦察（拿到真实技术栈列表或看清网页内容），再判断是否需要向用户发选择题（把以下有分歧的项合并成 **1 轮、2-3 道选择题**，每题第一项标 `(推荐)`）：
1. **复刻哪些端 / 页面**（仅当识别出 2 个以上平台，或网页有多个子页时问）：列出实际识别到的端名（如 `全部 4 端 (推荐)` / `只做桌面端` / `只做移动端` / 自选组合）。
2. **输出代码形式**（仅当用户未指定时问）：`纯静态 HTML 预览，开箱即看 (推荐)` / `纯静态预览 + 额外生成 React+TS 工程`。
3. **默认展示态与 Mock 数据风格**（仅当应用有多种入口态如 登录页 vs 已登录工作台，或线上网页需要登录时问）：`直接进入有数据/已连接的主界面 + 附带空/加载/错误场景 (推荐)` / `从登录或引导页开始`（若网页需登录，询问是否由用户在浏览器登录后继续，还是只复刻公开页）。

如果目标只有单个端、无需登录、且用户已说“直接做/默认即可”，**直接开干，不要打扰用户**。

本 Skill 目录记为 `$SKILL`（即本文件所在目录，先 `export SKILL=<本文件所在目录的绝对路径>`）。所有脚本只依赖 Python 3.8+ 标准库、git、node（截图用）。

## 快速流程（照做即可，细节见后文）
```bash
export SKILL=/path/to/ui-replicator  OUT=$PWD/<repo>-ui-replica
mkdir -p $OUT/analysis $OUT/screenshots
SRC=$(bash $SKILL/scripts/fetch_repo.sh <url-or-path> $PWD/.ui-src | tail -1)
python3 $SKILL/scripts/detect_stack.py $SRC > $OUT/analysis/stack.json
python3 $SKILL/scripts/extract_manifest.py $SRC --stack-json $OUT/analysis/stack.json \
        --out $OUT/analysis/ui_manifest.json --md $OUT/analysis/ui_manifest.md
cp -R $SKILL/templates/preview-shell $OUT/preview && rm -rf $OUT/preview/variants/example
# A 档：构建/复制前端 -> inject_mock.py -> 填 mock-data.js
# C 档：cp -R $SKILL/templates/variant-starter $OUT/preview/variants/<id> -> 精读源码逐页实现
# 编辑 $OUT/preview/variants.json 与 meta.json
python3 $SKILL/scripts/capture.py $OUT/preview $OUT/screenshots --actions $OUT/analysis/actions.json
# 查看截图 -> 修 -> 重截；最后写 REPORT.md + INTERACTIONS.md
```

---

## 0. 产出契约（必须严格遵守，验证方会按此检查）

在用户工作区创建 `<repo-name>-ui-replica/`，结构固定：

```
<repo-name>-ui-replica/
  REPORT.md                 # 必须：总结报告（模板见 references/report-template.md）
  INTERACTIONS.md           # 必须：交互细节说明（模板见 references/interaction-spec.md）
  analysis/
    stack.json              # 必须：detect_stack.py 原始输出
    ui_manifest.json        # 必须：extract_manifest.py 原始输出
    ui_manifest.md          # 必须：清单的可读摘要
  preview/                  # 必须：统一预览外壳（从 $SKILL/templates/preview-shell 复制）
    index.html
    variants.json           # 每个平台/界面一项
    variants/<id>/...       # 每个变体一个目录，入口 index.html
  screenshots/              # 必须：每个变体至少 1 张复刻截图；有原图则放 original-*.png 并比对
```

硬性要求：
1. `preview/` 用 `python3 -m http.server` 启动后，`index.html` 能切换所有变体，无控制台报错。
2. 每个变体**不得依赖外网**（CDN 资源须下载到本地 `vendor/`），不得调用真实后端。
3. 每个可交互控件必须实现：默认 / hover / active(pressed) / focus-visible / disabled（若源码有）。
4. 源码中出现的 tooltip、右键菜单、快捷键、手势、动画必须实现，或在 `INTERACTIONS.md` 中注明“未实现 + 原因”。
5. 所有界面文案使用源码中的真实字符串（含多语言时默认取英文或源码默认语言），不得自己编。
6. 颜色、字号、圆角、间距优先取源码真实值，并汇总到 `tokens.css`；推测值须在 REPORT 中标注 `[推测]`。

---

## 1. 获取源码（或抓取线上网页）

### 1a. GitHub 仓库或本地文件夹
```bash
bash $SKILL/scripts/fetch_repo.sh <github-url-or-local-path> <work-dir>
# 输出最后一行为源码根目录绝对路径，记为 $SRC
```
- GitHub URL：浅克隆（`--depth 1`，含子模块的不拉子模块）。本地路径：直接使用，不复制。
- 同时下载 README 及 `docs/`、`screenshots/`、`assets/` 中的图片作为**原图参考**（脚本会列出）。

### 1b. 线上网页 URL（无源码时）
当输入是普通网页 URL（非 GitHub 仓库、非本地路径）时：
1. 用浏览器工具（或 Playwright）打开目标网页，截取原图存入 `OUT/screenshots/original-desktop.png`（若为响应式/移动端页面，同时截 `original-mobile.png`）。
2. 在页面中提取 DOM 结构、计算样式（颜色/字体/圆角/阴影/间距）、实际文案、SVG 图标，并实际触发 hover、下拉菜单、弹窗、Tab 切换等交互，记录变化细节并截交互原图。
3. 将采集结果整理写入 `OUT/analysis/stack.json`（标记 `stack: "live-web"`, `tier: "C"`）和 `OUT/analysis/ui_manifest.json` / `.md`。
4. 走 **C 档模板**（`templates/variant-starter`）复刻为**零外网依赖、离线可点击**的静态 HTML 原型（或按用户选择输出 React 工程），并用 `screenshot_diff.py` 与 `original-*.png` 比对（diff <= 15%）。
5. 若目标页被登录墙或反爬验证拦截，停止并提示用户：由用户在可见浏览器中完成登录/验证后继续，或改复刻公开页。

## 2. 识别技术栈

```bash
python3 $SKILL/scripts/detect_stack.py $SRC > OUT/analysis/stack.json
```
输出每个 UI 技术栈的：`stack`、`tier`(A/B/C)、`platform`、`roots`、`file_count`、`entry_hints`、`evidence`。
一个仓库常有**多个**栈（如 web + macOS SwiftUI + Windows Win32），每个都要处理，各自成为一个变体。

不确定时人工补查：看 README 的截图、`package.json`、`*.xcodeproj`、`build.gradle`、`*.csproj`、`CMakeLists.txt`。

## 3. 提取 UI 清单

```bash
python3 $SKILL/scripts/extract_manifest.py $SRC --stack-json OUT/analysis/stack.json \
        --out OUT/analysis/ui_manifest.json --md OUT/analysis/ui_manifest.md
```
清单内容：screens（页面/窗口/对话框）、components、design tokens（颜色/字体/尺寸）、strings、
assets（图标图片）、interactions（hover/tooltip/菜单/快捷键/手势/动画，带 `file:line`）、
navigation hints、bridge calls（前端调用后端的点，A 档 mock 用）。

**清单是线索不是答案**：脚本基于正则，必然有遗漏。之后按 screens 列表逐个打开源文件精读，
把读到的细节补进 `INTERACTIONS.md`。读源码的优先级：
入口/根视图 → 主窗口/首页 → 设置页 → 对话框/弹层 → 菜单栏/托盘/右键菜单 → 空状态/错误状态/加载态。

## 4. 按档位生成变体

先复制预览外壳：`cp -R $SKILL/templates/preview-shell OUT/preview`，删除其中的 `variants/example` 和 variants.json 里的示例项，填写 `meta.json`。然后对每个栈：

### A 档（最准）：Web 技术栈 —— 运行原前端 + mock 后端
适用：React/Vue/Svelte/Angular/Solid/纯 HTML、Electron、Tauri、Wails、Capacitor/Ionic、Next/Nuxt(SPA 模式)。
1. 定位前端根（含 `package.json` 或 `index.html` 的目录）。
2. 安装依赖并构建静态产物：`npm ci || npm install`，然后 `npm run build`（或 `vite build`）。
   构建失败时：尝试 `npx vite build --base ./`；再不行则退回 C 档对该前端做翻译。
3. 把构建产物复制到 `OUT/preview/variants/<id>/`，用注入脚本挂上 mock：
   ```bash
   python3 $SKILL/scripts/inject_mock.py OUT/preview/variants/<id>/index.html --platform <web|tauri|electron|wails|webview>
   ```
   `--platform` 只填真实外壳（纯网页用 `web`），否则前端会误判运行环境。脚本会自动把 `/xxx.js` 这类根绝对路径改成相对路径。
   这会复制 `mock-bridge.js` 到变体目录，并在所有其他脚本之前加载。它会拦截：
   Tauri `invoke`/事件、Electron `ipcRenderer`/preload 暴露对象、Wails `window.go`/`runtime`、
   `fetch`/`XMLHttpRequest`、`WebSocket`、`EventSource`、`RTCPeerConnection`、`getUserMedia`/`getDisplayMedia`（返回动态测试画面）。
4. 根据清单里的 `bridge_calls`，在变体目录新建 `mock-data.js`，填写每个命令/接口的假返回值
   （格式见 `references/mock-bridge.md`），让界面进入“有数据”的状态；
   同时提供 URL 参数切换场景：`?scenario=empty|loading|error|connected`。
5. 纯静态 HTML 仓库：直接复制，跳过构建。

### B 档（接近原版）：可编译到 Web 的跨平台栈
- Flutter：`flutter build web --web-renderer html`（新版用 `--wasm` 或默认），平台通道用 mock 替代；
  无 Flutter SDK 时退回 C 档。详见 `references/flutter.md`。
- Compose Multiplatform 有 wasmJs target 时可直接构建；否则 C 档。
- React Native/Expo：若有 `react-native-web` 或 Expo，`npx expo export -p web`；否则 C 档。

### C 档（翻译）：原生 UI —— 清单 + 精读 → HTML/React
适用：SwiftUI/UIKit/AppKit、Android XML/Compose、WPF/WinUI/MAUI/Avalonia (XAML)、Qt Widgets/QML、
GTK、Win32/MFC (.rc)、wxWidgets、egui/iced/Slint/Dear ImGui、Tkinter/PyQt。
1. 读对应映射表：`references/<stack>-to-web.md`（见文末索引）。
2. 复制起步模板：`cp -R $SKILL/templates/variant-starter OUT/preview/variants/<id>`。
   模板已提供：`tokens.css`（设计参数）、`base.css`（hover/pressed/focus/disabled 约定）、
   `kit.js`（hash 路由页面切换、tooltip、右键菜单、快捷键、滑动/长按/双指手势、toast、sheet/modal、场景切换）。
3. 先填 `tokens.css`（来自清单 tokens + 精读），再按 screens 逐页实现，每页一个 `<section data-screen="...">`。
4. 平台外观要像原平台：macOS 用 SF 字体栈、毛玻璃侧栏、红黄绿按钮；Windows 用 Segoe UI、Mica/Fluent；
   iOS 用 44pt 点击区、大标题、底部 TabBar、sheet 手势；Android 用 Material 3、48dp 点击区、涟漪效果。
   平台规范速查见 `references/platform-conventions.md`。
5. 输出形式：默认是**无构建的静态 HTML+CSS+JS**（打开就能看，最便于学习）。
   用户指定 `--target react` 时，额外在 `OUT/react/` 生成 Vite+React+TS 工程，组件拆分与页面一一对应，
   并 `npm run build` 后把产物作为变体放进 preview。

### 移动端额外要求
- 变体在 `variants.json` 中设置 `"platform":"ios"` 或 `"android"`，外壳会套手机外框（390x844 / 412x915）。
- 实现：状态栏、导航栏/返回、TabBar/BottomNav、下拉刷新、列表滑动删除、长按菜单、sheet 拖拽关闭、
  键盘弹出时的布局（可用按钮模拟）、横竖屏（若源码支持）。
- 手势统一用 `kit.js` 的 `UI.gesture(el, {swipeLeft, swipeRight, longPress, pinch})`，鼠标也能操作。

## 5. 注册变体

编辑 `OUT/preview/variants.json`：
```json
[
  {"id":"web","label":"Web 客户端","platform":"web","src":"variants/web/index.html","width":1280,"height":800,"tier":"A"},
  {"id":"macos","label":"macOS App","platform":"macos","src":"variants/macos/index.html","width":1100,"height":720,"tier":"C"},
  {"id":"android","label":"Android","platform":"android","src":"variants/android/index.html","tier":"C"}
]
```
platform 可选：`web | macos | windows | linux | ios | android | tray | tray-mac | tray-win`（`tray`/`tray-mac` = macOS 顶部菜单栏弹窗，`tray-win` = Windows 底部任务栏托盘弹窗）。

## 6. 截图与验证（必须做）

```bash
python3 $SKILL/scripts/capture.py OUT/preview OUT/screenshots [--actions OUT/analysis/actions.json]  # 自动起临时服务器
python3 $SKILL/scripts/screenshot_diff.py OUT/screenshots/original-x.png OUT/screenshots/web.png --out OUT/screenshots/diff-web.png  # 有原图时
```
- `actions.json` 用来截交互状态（hover / 右键菜单 / tooltip / 弹窗 / 快捷键），格式见 `capture.py` 头部注释，至少 3 条：
  `[{"variant":"macos","name":"hover-row","steps":[{"hover":".list .row:nth-child(2)"},{"wait":300}]}]`
- 首次运行会在 `$SKILL/.runtime` 安装 playwright（约 1 分钟）。
- `capture.py` 会对每个变体及其 scenarios 截图，并收集控制台错误和未 mock 的调用，写入 `screenshots/console.json`。有 `[error]`/`[pageerror]` 必须修；
  `[mock-unhandled]` 说明界面停在了错误/空状态（例如 A 档原前端显示“连接失败”），必须在 mock-data.js 补齐后重截。
- **截完必须亲自查看截图**（用读图工具打开 png），确认画面不是空白、错误页或错位，再写 REPORT。
- 有原图时：diff 超过 15% 需要再修一轮，最多三轮，把每轮 diff 写进 REPORT。
- 没有 playwright/浏览器时：在 REPORT 中注明，并至少用 `node --check` 检查 JS 语法。

逐项自检清单在 `references/verification.md`，完成后在 REPORT 末尾逐条打 `[通过]/[失败]/[不适用]`。

## 7. 写 REPORT.md 与 INTERACTIONS.md

- `REPORT.md`：技术栈与档位、每个变体覆盖了哪些页面（覆盖率 = 已实现 screens / 清单 screens）、
  推测项、未实现项、如何启动、验证结果。
- `INTERACTIONS.md`：按页面 → 控件列出：状态表现、触发方式、快捷键、动画参数、源码位置 `file:line`。
  这是给用户“学习细节”用的，越具体越好（例如：“侧栏条目 hover 背景 rgba(0,0,0,.06)，圆角 6px，过渡 120ms ease-out；
  右键弹出 3 项菜单：Connect / Rename / Remove，Remove 为红色”）。

---

## 大仓库策略
- screens 超过 12 个或多个平台时：按“平台 × 页面组”拆分并行（子代理 / workflow），每个子任务只读自己负责的源文件，
  共享同一份 `tokens.css`；最后由主流程汇总 variants.json 并统一截图验证。
- 源码超大时只读 UI 相关目录（stack.json 的 `roots`），不要通读业务/协议/编解码代码。

## 禁止事项
- 不实现真实网络/协议/文件操作；不保留任何密钥或真实服务器地址（替换为 `example.com`）。
- 不用 Emoji 代替原图标；图标优先复用仓库内资源（svg/png/icns 转 png/xcassets），否则用 SF Symbols/Material Symbols
  同名的线框 SVG 近似并标注 `[推测]`。
- 不凭想象补页面：源码中不存在的页面不做。

## 参考索引（按需读取，不要一次全读）
| 文件 | 何时读 |
|---|---|
| references/swiftui-to-web.md | SwiftUI / AppKit / UIKit |
| references/android-to-web.md | Jetpack Compose / Android XML |
| references/xaml-to-web.md | WPF / WinUI / UWP / MAUI / Avalonia |
| references/qt-gtk-to-web.md | Qt Widgets / QML / GTK / wxWidgets |
| references/win32-to-web.md | Win32 / MFC / .rc 资源 / Windows 托盘 |
| references/immediate-mode-to-web.md | egui / iced / Slint / Dear ImGui / Tkinter |
| references/flutter.md | Flutter（B 档构建或 C 档翻译） |
| references/mock-bridge.md | A 档 mock 数据格式 |
| references/platform-conventions.md | 各平台视觉与交互规范速查 |
| references/interaction-spec.md | INTERACTIONS.md 模板 |
| references/report-template.md | REPORT.md 模板 |
| references/verification.md | 最终自检清单 |
