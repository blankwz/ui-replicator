# Jetpack Compose / Android XML -> Web 映射表

先找入口：`AndroidManifest.xml` 中带 `MAIN/LAUNCHER` 的 Activity → `setContent { AppTheme { ... } }` →
`NavHost(startDestination=...)` 的每个 `composable("route")` 就是一个 screen。主题在 `ui/theme/Color.kt / Theme.kt / Type.kt`
（或 `res/values/colors.xml / themes.xml`、`values-night/`）。

## Compose 布局
| Compose | Web |
|---|---|
| `Column(verticalArrangement = Arrangement.spacedBy(8.dp))` | `flex-direction:column;gap:8px`（1dp ≈ 1px，预览按 412dp 宽） |
| `Row(horizontalArrangement = SpaceBetween, verticalAlignment = CenterVertically)` | `display:flex;justify-content:space-between;align-items:center` |
| `Box(contentAlignment = Center)` | `display:grid;place-items:center`，子元素叠放用 `grid-area:1/1` |
| `Modifier.weight(1f)` | `flex:1` |
| `Modifier.fillMaxWidth()/fillMaxSize()` | `width:100%` / `flex:1` |
| `Modifier.padding(h=16.dp, v=8.dp)` | `padding:8px 16px` |
| `Modifier.size(48.dp)` | `width/height:48px` |
| `Modifier.clip(RoundedCornerShape(12.dp))` | `border-radius:12px` |
| `Modifier.background(color, shape)` | `background` + `border-radius` |
| `Modifier.border(1.dp, color)` | `border` |
| `LazyColumn { items(...) }` | `.list`；`stickyHeader` 用 `position:sticky` |
| `LazyVerticalGrid(GridCells.Adaptive(160.dp))` | `grid-template-columns:repeat(auto-fill,minmax(160px,1fr))` |
| `Scaffold(topBar, bottomBar, floatingActionButton, snackbarHost)` | 顶栏 64 / 底栏 80 / FAB 56（右下 16 边距）/ `UI.toast` |
| `TopAppBar` / `CenterAlignedTopAppBar` / `LargeTopAppBar` | 高 64；Large 为 152，滚动时折叠 |
| `NavigationBar` + `NavigationBarItem` | 底部 80px，选中项图标外有 64x32 胶囊指示器（`secondaryContainer`） |
| `NavigationRail` / `ModalNavigationDrawer` | 左侧 80px 栏 / 360px 抽屉，从左滑入，带遮罩 |
| `ModalBottomSheet` | `.sheet`（顶部圆角 28，拖拽条 32x4） |
| `AlertDialog` | modal：圆角 28，标题 24sp，按钮为右对齐的文字按钮 |
| `DropdownMenu` / `ExposedDropdownMenuBox` | `.ui-menu`（Material 风格：圆角 4，无毛玻璃，阴影 elevation 3） |
| `Card` / `ElevatedCard` / `OutlinedCard` | 圆角 12，`surfaceContainerLow`，elevation 1 |
| `Button` / `FilledTonalButton` / `OutlinedButton` / `TextButton` | 高 40，胶囊形，左右 padding 24，字体 labelLarge 14sp/500 |
| `IconButton` | 40x40，点击区 48，按下有圆形涟漪 |
| `Switch` | 52x32 轨道，选中时滑块 24、未选中 16，带动画 |
| `Checkbox` / `RadioButton` / `Slider` | 原生 input 加 Material 样式 |
| `TextField` / `OutlinedTextField` | 高 56，标签浮动动画，聚焦时下划线/边框 2px 强调色 |
| `Snackbar` | 底部深色条，圆角 4，可带动作按钮 |
| `Badge` / `BadgedBox` | `.badge` |
| `Tooltip` / `PlainTooltip` | `data-tip`（长按触发） |

## Compose 交互
| Compose | Web |
|---|---|
| `Modifier.clickable { }` | `.ix.ripple`（Material 默认有涟漪） |
| `Modifier.combinedClickable(onLongClick=)` | `UI.gesture({longPress})` 或 `data-menu` |
| `Modifier.hoverable` / `collectIsHoveredAsState` | `:hover`（桌面 / ChromeOS） |
| `pointerInput { detectTapGestures / detectDragGestures / detectTransformGestures }` | `UI.gesture({tap, doubleTap, longPress, drag, pinch})` |
| `SwipeToDismissBox` | `.swipe-row` |
| `PullToRefreshBox` | `UI.pullToRefresh` |
| `animate*AsState(tween(300))` / `spring()` | `transition:300ms` / `var(--ease-spring)` |
| `AnimatedVisibility(enter = fadeIn()+slideInVertically())` | keyframes |
| `Crossfade` / `AnimatedContent` | 透明度切换 |
| `BackHandler` | `data-back`，加上 Esc 快捷键 |
| `onKeyEvent` / `onPreviewKeyEvent` | `UI.shortcut` |

## Material 3 设计参数（主题未自定义时的默认值）
- 浅色：primary `#6750A4`，onPrimary `#FFFFFF`，primaryContainer `#EADDFF`，secondaryContainer `#E8DEF8`，
  surface `#FEF7FF`，surfaceContainer `#F3EDF7`，onSurface `#1D1B20`，onSurfaceVariant `#49454F`，outline `#79747E`，error `#B3261E`。
- 深色：primary `#D0BCFF`，surface `#141218`，surfaceContainer `#211F26`，onSurface `#E6E0E9`。
- 如果用了 `dynamicColor = true`（Android 12+ 跟随壁纸取色），用户手机上的颜色因人而异：用源码里的兜底色板并注明。
- 字体排版：displayLarge 57，headlineLarge 32，headlineSmall 24，titleLarge 22，titleMedium 16/500，bodyLarge 16，bodyMedium 14，labelLarge 14/500，labelSmall 11/500。字体 Roboto，中文用 Noto Sans SC。
- 状态层：hover 8%，focus 10%，pressed 10%，dragged 16%（用 onSurface 或内容色叠加）。
- 形状：extraSmall 4，small 8，medium 12，large 16，extraLarge 28，full 胶囊。
- 动效：standard `cubic-bezier(.2,0,0,1)` 300ms；emphasized `cubic-bezier(.2,0,0,1)` 500ms。

## Android XML
| XML | Web |
|---|---|
| `LinearLayout orientation=vertical` | flex column；`layout_weight` 对应 `flex` |
| `ConstraintLayout` | 读约束关系，通常用 flex/grid 还原；`app:layout_constraintDimensionRatio` 对应 `aspect-ratio` |
| `FrameLayout` | grid 叠放 |
| `RecyclerView` + item 布局 | `.list` + 按 item xml 写的模板 |
| `MaterialToolbar` / `BottomNavigationView` / `FloatingActionButton` | 同 Compose 对应组件 |
| `android:background="?attr/selectableItemBackground"` | `.ix.ripple` |
| `res/drawable/*.xml` 的 `<selector>` | 各状态样式：`state_pressed` 对应 `:active`，`state_selected/checked` 对应 aria 属性，`state_enabled=false` 对应 disabled |
| `<shape>` corners/solid/stroke | border-radius / background / border |
| `res/values/dimens.xml` | 写进 tokens.css 的间距 |
| `res/menu/*.xml` | 工具栏溢出菜单 / 底部导航条目 / 上下文菜单 |
| `res/navigation/*.xml` | 页面跳转图：每个 fragment 一个 screen，action 对应 `data-go` |
| `res/anim/*.xml`、`res/animator` | 时长、插值器对应 CSS 动画 |
