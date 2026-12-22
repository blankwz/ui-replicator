# Qt Widgets / QML / GTK / wxWidgets -> Web 映射表

## Qt Widgets
入口：`main.cpp` 中的 `QApplication` → `MainWindow`（`.ui` 文件 + `.cpp` 中 `setupUi` 之后手动加的控件）。
**样式：`setStyleSheet(...)` 或 `.qss` 文件就是 CSS 的近亲，可以几乎原样搬过来**（`QPushButton:hover` 对应 `.btn:hover`）。

| Qt | Web |
|---|---|
| `QVBoxLayout` / `QHBoxLayout` + `setSpacing` / `setContentsMargins(l,t,r,b)` | flex + gap + padding（注意 margins 顺序是 左,上,右,下） |
| `QGridLayout addWidget(w,row,col,rs,cs)` | grid |
| `QFormLayout` | 两列 grid，标签右对齐（macOS）或左对齐（Windows/Linux） |
| `addStretch()` | `flex:1` 的空元素 |
| `QSplitter` | 可拖动分隔条：hover 时显示 `col-resize` 光标 |
| `QStackedWidget` | `data-screen` |
| `QTabWidget` | 标签页 |
| `QToolBar` / `QMenuBar` / `QStatusBar` | 顶部工具栏 / 菜单栏（Windows/Linux 在窗口内，macOS 在屏幕顶部）/ 底部状态栏（高 22） |
| `QDockWidget` | 可停靠面板：标题栏带浮动和关闭按钮 |
| `QListWidget` / `QTreeView` / `QTableView` | 列表/树/表格；树有展开箭头，表格有可调列宽的表头 |
| `QDialog` / `QMessageBox` | modal |
| `QMenu` + `QAction(icon, text, shortcut)` | `.ui-menu`，`data-sc` |
| `QSystemTrayIcon` + `setContextMenu` | `tray` 变体：托盘图标 + 菜单 |
| `setToolTip` | `data-tip` |
| `QShortcut` / `QKeySequence` | `UI.shortcut` |
| `enterEvent` / `leaveEvent` / `paintEvent` | hover；`paintEvent` 是自绘，按 QPainter 调用 1:1 还原 |
| `QPropertyAnimation(duration, easingCurve)` | transition |
| `setEnabled(false)` | disabled |
| `setFixedSize` / `resize(w,h)` / `setMinimumSize` | 变体宽高 |

默认外观：Fusion 风格（Linux 常见）是浅灰 `#efefef` 背景、控件高 24、圆角 2-3；Windows 使用 windowsvista 原生风格；macOS 使用原生 Aqua。

## QML / Qt Quick
| QML | Web |
|---|---|
| `ColumnLayout` / `RowLayout` / `GridLayout` + `Layout.fillWidth` | flex / grid |
| `anchors.fill: parent`、`anchors.centerIn` | absolute inset:0 / grid 居中 |
| `Rectangle { radius; color; border }` | div + CSS |
| `MouseArea { hoverEnabled; onEntered; onClicked; cursorShape }` | hover / click / cursor |
| `HoverHandler` / `TapHandler` / `DragHandler` / `PinchHandler` | `:hover` / `UI.gesture` |
| `states: State { when: ...; PropertyChanges }` + `transitions` | 状态 class + transition |
| `Behavior on opacity { NumberAnimation { duration: 150 } }` | `transition: opacity 150ms` |
| `StackView` / `SwipeView` / `TabBar` / `Drawer` | 页面栈 / 横滑分页 / 标签 / 抽屉 |
| `Popup` / `Dialog` / `Menu` / `ToolTip` | 浮层 / modal / `.ui-menu` / `data-tip` |
| `Shortcut { sequence: "Ctrl+Q" }` | `UI.shortcut` |
| Material / Universal / Fusion / Imagine 样式 | 读 `qtquickcontrols2.conf` 中的 `Style` 和 `Material.accent` |

## GTK 4 / libadwaita（Linux 原生）
入口：`gtk_application_new` / `Adw.Application` → `.ui` / `.blp`（Blueprint）模板 → `GtkApplicationWindow` / `AdwApplicationWindow`。
样式：`style.css`（GTK 自己的 CSS，可直接参考）；libadwaita 的 `.suggested-action`、`.destructive-action`、`.flat`、`.pill`、`.card`、`.boxed-list`、`.navigation-sidebar` 等 class 都有固定外观。

| GTK | Web |
|---|---|
| `GtkBox orientation spacing` | flex |
| `GtkHeaderBar` / `AdwHeaderBar` | 标题栏：高 47，标题居中加粗，窗口按钮在右侧 |
| `AdwNavigationSplitView` / `AdwNavigationView` | 侧栏 + 内容 / push 栈 |
| `AdwViewSwitcher` / `AdwTabView` | 顶部切换器 / 标签页 |
| `AdwPreferencesWindow/Page/Group` + `AdwActionRow` / `AdwSwitchRow` / `AdwEntryRow` | 设置页：圆角 12 的 boxed-list，行高 50+ |
| `AdwToast` | `UI.toast` |
| `AdwStatusPage` | 空状态：大图标 + 标题 + 说明 |
| `GtkPopoverMenu`（来自 `GMenu`） | `.ui-menu`，带箭头，圆角 12 |
| `AdwBreakpoint` | 窄窗口自适应：用 media query |

libadwaita 默认值：强调色 `#3584e4`，窗口背景 `#fafafb` / 深色 `#222226`，卡片 `#ffffff` / `#36363a`，圆角：按钮 6、卡片 12、窗口 12，字体 Cantarell / Adwaita Sans 11pt（约 14.6px）。

## wxWidgets
`wxBoxSizer(wxVERTICAL)` 加 `Add(w, proportion, flags, border)` 对应 flex（proportion 对应 flex 值，border 对应 padding）。wx 使用原生控件，外观按所在平台的规范画。菜单 `wxMenu::Append(id, "&Open\tCtrl+O")`：`\t` 后面是快捷键，`&` 后的字母是助记键（显示为下划线）。
