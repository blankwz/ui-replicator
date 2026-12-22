# SwiftUI / AppKit / UIKit -> Web 映射表

先找入口：`@main struct X: App`（SwiftUI）或 `AppDelegate`/`NSApplicationDelegate`（AppKit），然后看
`WindowGroup` / `Settings` / `MenuBarExtra` / `NSStatusItem` / `NSWindowController`，确定有哪些窗口和弹层。

## 布局
| SwiftUI | Web（base.css / CSS） |
|---|---|
| `VStack(alignment: .leading, spacing: 8)` | `display:flex;flex-direction:column;align-items:flex-start;gap:8px` |
| `HStack(spacing: s)` | `display:flex;align-items:center;gap:s px`（SwiftUI HStack 默认垂直居中） |
| `ZStack(alignment:)` | `display:grid` 加子元素 `grid-area:1/1`，再用对齐属性 |
| `Spacer()` | `flex:1`（或父元素 `margin-left:auto`） |
| `Divider()` | 1px `var(--line)`，在 HStack 里是竖线 |
| 默认 spacing | 约 8pt；`.padding()` 无参数 = 16pt（iOS）/ macOS 也约 16 |
| `.frame(width:height:)` / `minWidth` / `maxWidth: .infinity` | `width` / `min-width` / `flex:1` 或 `width:100%` |
| `List` / `Form` | `.list` + `.row`；macOS `Form` 是右对齐标签的两列 grid，iOS 是分组圆角卡片 |
| `Section("X")` | `.section-title` 加一组 `.row`；iOS insetGrouped：卡片圆角 10、背景 `#f2f2f7` |
| `NavigationSplitView` | `.split`：`.sidebar`（约 220px，材质背景）+ `.main` |
| `NavigationStack` + `NavigationLink` | `data-screen` + `data-go`，iOS 用 push 动画，返回按钮在左上 |
| `TabView` | iOS：底部 TabBar（49pt，加上安全区）；macOS：顶部分段控件或 Settings 工具栏标签 |
| `ScrollView` | `overflow:auto` |
| `LazyVGrid(columns:)` | `display:grid;grid-template-columns:repeat(auto-fill,minmax(..,1fr))` |
| `.toolbar { ToolbarItem }` | 标题栏右侧的 `.toolbar`，按钮用 `.btn.ghost.icon` |
| `.sheet` / `.popover` / `.alert` / `.confirmationDialog` | `<dialog class="modal">`；iOS sheet 用 `.sheet`；popover 是带箭头的浮层 |
| `.inspector` | 右侧可收起面板（约 260px） |

## 修饰符
| SwiftUI | Web |
|---|---|
| `.font(.title/.headline/.body/.caption)` | macOS：title 22/semibold，headline 13/bold，body 13，callout 12，caption 10；iOS：largeTitle 34，title 28，headline 17 semibold，body 17，callout 16，subheadline 15，footnote 13，caption 12 |
| `.foregroundStyle(.secondary)` | `var(--ink-2)`；`.tertiary` 对应 `var(--ink-3)` |
| `.background(.ultraThinMaterial)` | `.material`（`backdrop-filter`） |
| `.clipShape(RoundedRectangle(cornerRadius: r))` / `.cornerRadius(r)` | `border-radius:r px`；`style: .continuous` 用近似值即可 |
| `.shadow(radius: r, y: y)` | `box-shadow:0 y px r*2 px rgba(0,0,0,.2)` 左右 |
| `.opacity`、`.scaleEffect`、`.rotationEffect`、`.offset` | 对应的 CSS 属性 |
| `.onHover { h in ... }` | `:hover` 样式；如果 hover 改变的是内容（显示按钮），用 `.reveal` |
| `.help("X")` | `data-tip="X"`（macOS tooltip 约 1s 延迟，设 `data-tip-delay="1000"`） |
| `.contextMenu { ... }` | `data-menu` + `<template id="menu-...">` |
| `.keyboardShortcut("r", modifiers: .command)` | `UI.shortcut("mod+r", fn)`，菜单项写 `data-sc="⌘R"` |
| `.disabled(cond)` | `disabled` / `aria-disabled="true"` |
| `.onTapGesture(count: 2)` | `dblclick` 或 `UI.gesture({doubleTap})` |
| `DragGesture` / `MagnificationGesture` | `UI.gesture({drag, dragEnd, pinch})` |
| `withAnimation(.spring())` / `.animation(.easeInOut(duration: d))` | `transition: ... var(--ease-spring)` 或 `d s ease-in-out` |
| `.transition(.move(edge:).combined(with: .opacity))` | 进入/离开的 keyframes |
| `.symbolEffect`、`.contentTransition(.numericText())` | 用 CSS 动画近似，并在 INTERACTIONS 中注明 |
| `.focused($x)` / `@FocusState` | `:focus-visible` 加 `autofocus` |
| `.badge(n)` | `.badge` |
| `.tint(color)` / `.accentColor` | 覆盖 `--accent` |
| `.buttonStyle(.borderedProminent/.bordered/.plain/.borderless)` | `.btn.primary` / `.btn` / 无样式按钮 / `.btn.ghost` |
| `.controlSize(.small/.large)` | `--hit` 改为 22 / 32 |
| `.listStyle(.sidebar/.inset/.plain)` | 侧栏选中态是圆角 6 的胶囊，用强调色或灰色背景（窗口失焦时变灰） |
| `Toggle` | macOS 默认是 checkbox，`.toggleStyle(.switch)` 才是开关；iOS 默认是开关（51x31） |
| `Picker` | macOS 默认弹出按钮（下拉）；`.segmented` 对应 `.seg`；`.radioGroup` 对应单选 |
| `Image(systemName: "x")` | 用 SF Symbols 同名线框 SVG 近似并标注 `[推测]`，常用的见文末 |

## AppKit
| AppKit | Web |
|---|---|
| `NSWindow(styleMask: [.titled,.closable,.fullSizeContentView])`、`titlebarAppearsTransparent` | 变体设 `"chrome":"none"`，自己画 `.titlebar`（52px，左侧留 80px 给红绿灯） |
| `NSStatusItem` + `NSMenu` | 单独一个 `platform:"tray"` 变体，菜单用 `.ui-menu` 样式常驻显示 |
| `NSPopover` | 带箭头的圆角 10 浮层 |
| `NSTableView` / `NSOutlineView` | 表格：行高 24（`.inset` 样式 28），隔行变色可选，表头 11pt 灰色 |
| `NSVisualEffectView(material: .sidebar)` | `.material` |
| `NSButton(bezelStyle: .rounded)` | `.btn`，高 22（regular） |
| `NSTrackingArea` + `mouseEntered/Exited` | hover 状态，阅读 `mouseEntered` 里改了什么 |
| `NSCursor.pointingHand.set()` | `cursor:pointer` |
| `NSAnimationContext.runAnimationGroup { ctx.duration = d }` | `transition-duration:d` |
| `NSAlert` | modal：左侧 64px 应用图标、粗体标题、说明文字、按钮右对齐（新系统是居中竖排） |
| `layer.cornerRadius`、`layer.backgroundColor` | 对应的 CSS |
| 手写 `draw(_ dirtyRect:)` | 精读绘制代码，按坐标 1:1 还原（坐标原点在左下角，y 轴要翻转） |

## UIKit
| UIKit | Web |
|---|---|
| `UINavigationController` | push 栈 + 大标题（34pt bold，滚动后缩成 17pt 的内联标题） |
| `UITabBarController` | 底部 TabBar，图标 25pt + 10pt 标签，选中为强调色 |
| `UITableView(.insetGrouped)` | 分组卡片，行高 44，分隔线左缩进 16 |
| `UISwipeActionsConfiguration` | `.swipe-row` |
| `UIContextMenuInteraction` | 长按：放大预览 + 菜单（`data-menu` 支持长按） |
| `UIRefreshControl` | `UI.pullToRefresh` |
| `UISheetPresentationController(detents: [.medium(), .large()])` | `.sheet`，max-height 50% 或 90% |
| storyboard / xib | XML 中的 `<constraints>` 和 frame 可以直接读出尺寸 |

## SF Symbols 常用近似（线框 SVG，1.5-2px 描边）
`gearshape` 齿轮 · `plus` · `xmark` · `chevron.right` · `magnifyingglass` · `ellipsis` 三点 · `display` 显示器 ·
`desktopcomputer` · `laptopcomputer` · `iphone` · `wifi` · `bolt` · `lock` · `doc.on.clipboard` · `arrow.up.arrow.down` ·
`keyboard` · `cursorarrow` · `rectangle.on.rectangle` · `square.and.arrow.up` 分享 · `trash` · `info.circle` · `checkmark.circle.fill`。
可以优先从仓库的 `Assets.xcassets/*.imageset` 或 `.symbolset` 里取真图。
