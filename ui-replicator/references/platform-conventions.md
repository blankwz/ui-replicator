# 平台视觉与交互规范速查（源码没写明时的兜底值，用了要标 [推测]）

| 项 | macOS 14+ | Windows 11 | GNOME / libadwaita | iOS 17+ | Android M3 |
|---|---|---|---|---|---|
| 字体 | SF Pro 13px | Segoe UI Variable 14px | Cantarell/Adwaita Sans 14.6px | SF Pro 17px | Roboto 14-16px |
| 控件高度 | 22 (small 19, large 28) | 32 | 34 | 44 点击区 | 40 控件 / 48 点击区 |
| 圆角 | 按钮 5-6，窗口 10，卡片 10 | 控件 4，浮层 8，窗口 8 | 按钮 6，卡片 12，窗口 12 | 卡片 10-13，按钮胶囊或 12 | 按钮胶囊，卡片 12，对话框 28 |
| 强调色 | `#007AFF` / 深色 `#0A84FF` | `#005FB8` / `#60CDFF` | `#3584E4` | `#007AFF` | `#6750A4`（或动态取色） |
| 窗口背景 | `#ECECEC` 窗口 / `#FFFFFF` 内容；深色 `#1E1E1E` | Mica `#F3F3F3` / `#202020` | `#FAFAFB` / `#222226` | `#F2F2F7` 分组背景 / `#FFFFFF` | surface `#FEF7FF` / `#141218` |
| hover | 列表无 hover（只有选中态）；按钮几乎无变化；工具栏按钮显示圆角灰底 | 背景 +3.7% 黑 | 背景 +4% 黑 | 无 hover（iPad 指针除外） | 状态层 8% |
| pressed | 按钮颜色变深 | 背景 +2.4%，文字变淡 | 背景加深 | 透明度 0.3-0.5 或高亮底色 | 涟漪 + 10% |
| 选中 | 侧栏：强调色胶囊（失焦时为灰色 `rgba(0,0,0,.1)`） | 左侧 3px 强调色指示条 + 浅底 | 浅灰圆角底 | 勾选标记 / 强调色 | secondaryContainer 胶囊 |
| 焦点 | 3px 强调色外发光 | 2px 黑 + 1px 白双层框 | 2px 强调色描边 | 无（键盘时有） | 3px 外框 |
| tooltip | 约 1000ms，浅黄或深灰小框 | 约 500ms，圆角 4 | 约 500ms，深色圆角 | 无 | 长按触发 |
| 右键菜单 | 毛玻璃，圆角 6-8，条目高 22，hover 强调色整行 | 圆角 8，条目高 32，hover 浅灰 | 圆角 12，带箭头 | 长按 → 预览 + 菜单 | 长按 → 菜单 |
| 主操作按钮位置 | 对话框右下，主按钮在最右 | 右下，主按钮在左（OK 取消） | 标题栏两侧 | 顶部导航栏右侧 / 底部 | FAB 右下 / 顶栏右侧 |
| 标题栏 | 28px（统一工具栏 52px），红绿灯在左 | 32px，按钮在右 | 47px 居中标题 | 大标题 34pt | 64dp 顶栏 |
| 转场 | 淡入淡出 / sheet 从标题栏下滑出 | 页面从下方 40px 淡入（entrance） | 横向滑动 | push：从右推入，旧页左移 30% 并变暗 | 共享轴 / 淡入 + 放大 |
| 动效时长 | 0.2-0.35s | 167-250ms | 200-250ms | 0.35s 弹簧 | 300ms emphasized |

## 移动端安全区（预览外壳已画出状态栏和 home 指示条，内容要避开）
- iOS 390x844：顶部 54px（状态栏 + 灵动岛），底部 34px（home 指示条）。TabBar 49 + 34 = 83px。
- Android 412x915：顶部 32px 状态栏，底部 24px 手势条。NavigationBar 80px。
- 状态栏文字颜色：浅色背景用深色字（默认），深色背景时在 variants.json 设 `"statusBarInk":"#fff"`。

## 桌面端窗口
- 自绘标题栏（macOS `fullSizeContentView` / `hiddenTitleBar`、Electron `titleBarStyle:'hidden'`、Tauri `decorations:false`、WPF `WindowStyle=None`）：
  变体设 `"chrome":"none"`，在变体内自己画完整标题栏（macOS 红绿灯 12px、间距 8px、距左 20px、垂直居中于 52px 工具栏）。
- 菜单栏 App / 托盘面板：`platform:"tray"`，宽通常 300-380；macOS 面板圆角 10-12、毛玻璃；Windows 面板贴右下角。
- 窗口初始尺寸取源码（`defaultSize`、`BrowserWindow({width,height})`、`tauri.conf.json` windows[]、`Window Width/Height`、`.rc DIALOGEX`）。

## 浅色 / 深色
源码支持深色（有 `colorScheme`、`prefers-color-scheme`、`values-night`、`Assets` 中 dark appearance、`RequestedTheme`）时，
tokens.css 必须写两套，并响应 `?theme=` 和外壳发来的 `ui-replicator:theme` 消息（kit.js 已处理；A 档的原前端如果自己跟随系统主题，就不用处理）。
