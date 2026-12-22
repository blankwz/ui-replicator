# Win32 / MFC / 自绘 UI -> Web 映射表

## 先确定是哪种 Win32 UI
1. **资源对话框**：`.rc` 中有 `IDD_xxx DIALOGEX x, y, w, h` → 坐标单位是 **DLU（对话框单位）**，不是像素。
   换算（Segoe UI 9pt，96 DPI）：水平 1 DLU ≈ 1.75px，垂直 1 DLU ≈ 1.875px（MS Shell Dlg 8pt 约为 1.5 / 1.625）。
   每个控件一行：`PUSHBUTTON "OK", IDOK, x, y, w, h`，按换算后的绝对坐标布局即可 1:1 还原。
2. **代码创建控件**：`CreateWindowEx(0, L"BUTTON", L"Text", WS_CHILD|BS_PUSHBUTTON, x, y, w, h, ...)` → 像素坐标（注意是否乘了 DPI 缩放）。
   常见类名：`BUTTON`（按 `BS_*` 区分按钮/复选框/单选/分组框）、`EDIT`、`STATIC`、`COMBOBOX`、`LISTBOX`、`SysListView32`、`SysTreeView32`、`msctls_trackbar32`、`msctls_progress32`、`SysTabControl32`、`SysLink`。
3. **完全自绘**（`WM_PAINT` 加 GDI/GDI+/Direct2D/DirectWrite 绘制，常见于现代风格托盘面板）：
   这类最重要，一般**由 Layout + Draw + Messages 三类文件组成**：
   - Layout：算出每个元素的矩形，有常量如 `kRowHeight = 44`、`kPadding = 12`、`kCornerRadius = 10`，直接用；
   - Draw / Render：颜色（`RGB(r,g,b)`、`D2D1::ColorF(0x...)`）、字号（`CreateFont(-MulDiv(pt, dpi, 72))` / `IDWriteTextFormat` size）、圆角、阴影；
   - Messages：`WM_MOUSEMOVE` + `TrackMouseEvent` → 记录 hover 的元素 → `InvalidateRect` → Draw 里根据 hover/pressed 改颜色。
     找出所有 `hover`、`pressed`、`m_hot`、`m_hoverIndex` 一类的变量，就知道哪些元素有 hover 效果、是什么效果。
   - `WM_LBUTTONDOWN/UP`（点击）、`WM_RBUTTONUP` + `TrackPopupMenu`（右键菜单）、`WM_MOUSEWHEEL`（滚动）、`WM_KEYDOWN`（键盘导航）、`WM_TIMER`（动画帧）。
   - 弹出菜单如果也是自绘（`PopupMenu.cpp` 一类）：条目高度、分隔线、hover 底色、圆角都在其中。

## 控件映射
| Win32 | Web |
|---|---|
| `DEFPUSHBUTTON` / `PUSHBUTTON` | `.btn.primary`（Win11 默认按钮是强调色）/ `.btn` |
| `AUTOCHECKBOX` / `AUTORADIOBUTTON` | checkbox / radio（Win11：20px，圆角 4，选中为强调色） |
| `GROUPBOX` | fieldset 风格的标题边框 |
| `EDITTEXT ES_PASSWORD` | `<input type=password class=field>` |
| `LTEXT` / `CTEXT` / `RTEXT` | 文本（左/中/右对齐） |
| `COMBOBOX CBS_DROPDOWNLIST` | select 样式的下拉 |
| `CONTROL "", IDC, "SysLink"` | 链接 |
| `MENU` 资源 + `MENUITEM "&Open\tCtrl+O"` | 菜单栏 / `.ui-menu`；`&` 后的字母显示下划线（按住 Alt 时），`\t` 后是快捷键 |
| `ACCELERATORS` 资源 | `UI.shortcut` |
| `TOOLTIPS_CLASS` + `TTM_ADDTOOL` | `data-tip`（约 500ms 延迟） |
| `Shell_NotifyIcon` + `NIF_INFO` | 托盘图标 + 气泡通知（Win10/11 显示为右下角 Toast） |
| `TrackPopupMenu`（托盘右键） | 托盘菜单：Win11 风格，圆角 8，条目高 32 |
| `DwmSetWindowAttribute(DWMWA_WINDOW_CORNER_PREFERENCE / DWMWA_SYSTEMBACKDROP_TYPE)` | 窗口圆角 / Mica（`#f3f3f3` / `#202020`）/ Acrylic（半透明 + 模糊） |
| `WS_EX_LAYERED` + `SetLayeredWindowAttributes` / `UpdateLayeredWindow` | 半透明/异形窗口：用透明背景 + 自画阴影 |
| `WS_POPUP` + 自定义位置（贴近任务栏） | 托盘弹出面板：`platform:"tray"`，Windows 下从右下角弹出 |
| `SetCursor(LoadCursor(NULL, IDC_HAND))` | `cursor:pointer` |
| `AnimateWindow` / `WM_TIMER` 插值 | CSS 动画：时长 = 定时器间隔 × 帧数 |
| `GetSysColor(COLOR_...)` / `ShouldAppsUseDarkMode` / 注册表 `AppsUseLightTheme` | 跟随系统主题：提供浅色和深色两套 tokens |

## Windows 11 默认外观速查
Segoe UI Variable 9pt（12px）用于对话框，正文 14px；窗口背景 `#f3f3f3` / 深色 `#202020`；强调色 `#005FB8` / 深色 `#60CDFF`；
控件高 32，圆角 4；菜单与浮层圆角 8；标题栏 32，按钮 46 宽。旧的 Win32 对话框（未启用主题清单 manifest）是 Win7 风格的灰色 `#f0f0f0`。
`app.manifest` 中有 `Microsoft.Windows.Common-Controls 6.0` 说明启用了视觉样式，有 `PerMonitorV2` 说明支持高 DPI。

## MFC
`CDialogEx` 加 `DoDataExchange` 中的 `DDX_Control` 列出控件；`ON_WM_MOUSEMOVE` 等消息映射与 Win32 相同；`CMFCRibbonBar` 是 Office 风格的功能区（ribbon），工作量大，可以截取主要分组。
