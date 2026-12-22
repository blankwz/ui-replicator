# 即时模式 / 自绘 GUI（egui、iced、Slint、Dear ImGui、Tkinter、Fyne、Cairo/Wayland 自绘）-> Web

这一类没有声明式布局文件，**UI 结构 = 每帧调用的绘制函数顺序**。做法：
1. 找到每帧入口（egui `fn update(&mut self, ctx, frame)`、ImGui 主循环里 `ImGui::NewFrame()` 到 `Render()` 之间、iced `fn view(&self)`、Tkinter 的 `mainloop` 前的构建代码、Cairo 的 `draw` 回调）。
2. 按调用顺序列出控件树，条件分支（`if self.show_settings {}`）就是不同的 screen 或弹层，写进 screens。
3. 样式来自主题对象（`egui::Visuals`、`ImGuiStyle`、iced `Theme`），没改就用库的默认值（见下）。

## egui / eframe
| egui | Web |
|---|---|
| `TopBottomPanel::top` / `SidePanel::left(...).resizable(true)` / `CentralPanel` | 顶栏 / 可拖宽的侧栏（hover 边缘时显示 `col-resize` 光标）/ 主区域 |
| `Window::new("T").collapsible().resizable()` | 浮动窗口：可拖动标题栏，带折叠三角 |
| `ui.horizontal(|ui| ...)` / `ui.vertical` / `Grid::new` / `ScrollArea` | flex row / column / grid / overflow |
| `ui.heading` / `label` / `small` / `strong` / `monospace` | 文字层级：heading 约 18-20px，正文 12.5-14px |
| `ui.button` / `small_button` / `selectable_label` / `checkbox` / `radio_value` / `toggle_value` | 控件 |
| `Slider` / `DragValue` | 滑块 / 拖动改数值（hover 光标 `ew-resize`） |
| `ComboBox` / `menu_button` / `context_menu` | 下拉 / 菜单 / 右键菜单 |
| `.on_hover_text("x")` / `on_hover_ui` | `data-tip`（egui 默认几乎立刻弹出，约 0-300ms） |
| `response.hovered()` / `clicked()` / `double_clicked()` / `dragged()` | hover / click / dblclick / drag |
| `ctx.input(|i| i.key_pressed(Key::X) && i.modifiers.command)` | `UI.shortcut` |
| `ctx.animate_bool(id, v)` | 约 0.1s 线性过渡 |

egui 默认深色主题：背景 `#1b1b1b`、面板 `#1b1b1b`、窗口 `#1b1b1b`、控件未激活 `#3c3c3c` → hover `#464646` → 激活 `#373737`，
文字 `#8c8c8c`，强文字 `#ffffff`，选中 `#005c80`（描边 `#c0deff`），超链接 `#5aaaff`；圆角 2（窗口 6），item spacing 8x3，按钮 padding 4x1；
字体为 Ubuntu-Light/Hack 风格，正文 12.5px。浅色主题：背景 `#f8f8f8`，控件 `#e6e6e6`，hover `#dcdcdc`，选中 `#90d1ff`。

## Dear ImGui
默认深色样式：窗口背景 `rgba(15,15,15,.94)`，标题栏 `#294a7a`（激活），按钮 `rgba(66,150,250,.40)` → hover `#4296fa` → 按下 `#0f87fa`，
Frame 背景 `rgba(41,74,122,.54)`，文字 `#ffffff`，字体 ProggyClean 13px；圆角 0，WindowPadding 8，FramePadding 4x3，ItemSpacing 8x4。
`ImGui::IsItemHovered()` 后面通常跟 `SetTooltip`，就是 tooltip 内容；`BeginPopupContextItem` 是右键菜单。

## iced
`Column::new().spacing(10).padding(20)` → flex；`button(...).style(...)`、`text_input`、`pick_list`、`scrollable`、`container`；
`view` 函数中 `match self.state` 的分支就是不同 screen。主题有 Light / Dark / 内置调色板（Dracula、Nord 等），读 `fn theme(&self)`。

## Slint
`.slint` 文件是声明式的，接近 QML：`VerticalLayout { spacing; padding }`、`TouchArea { has-hover; clicked => {} }`、
`states [ hovered when ta.has-hover : { background: ... } ]`、`animate background { duration: 150ms; }`，可直接对应 CSS。

## Tkinter / customtkinter / ttk
`pack(side, fill, expand, padx, pady)` / `grid(row, column, sticky)` / `place(x, y)` 对应 flex / grid / absolute；
`bind("<Enter>")` 就是 hover；`bind("<Button-3>")` 是右键；`bind_all("<Control-s>")` 是快捷键；ttk 主题（clam/aqua/vista）决定外观；
customtkinter 默认：`#1f6aa5` 强调色，深色背景 `#242424`，圆角 6，按钮高 28。

## Cairo / Wayland layer-shell / 纯自绘（Linux 面板、托盘、OSD）
与 Win32 自绘相同：找 `*_layout.c`（矩形常量）、`*_draw.c` / `*_render.c`（`cairo_set_source_rgba`、`cairo_rectangle`、圆角路径、
`pango_font_description_from_string("Sans 11")`）、`*_events.c`（`pointer_motion` 更新 hover 索引 → 重绘；`pointer_button`；`keyboard_key`）。
layer-shell 的锚点（`zwlr_layer_surface_v1_set_anchor` 加 margin）决定面板出现在屏幕的哪个角，预览中用 `platform:"tray"` 或 `linux` 变体模拟。
