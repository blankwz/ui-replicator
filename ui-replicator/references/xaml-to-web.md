# XAML（WPF / WinUI 3 / UWP / MAUI / Avalonia）-> Web 映射表

先找入口：`App.xaml`（资源字典、主题）→ `MainWindow.xaml` / `Shell.xaml`（MAUI `AppShell`）→ 各 `Page`/`UserControl`。
资源：`Themes/*.xaml`、`Styles/*.xaml`、`ResourceDictionary` 中的 `Color` / `SolidColorBrush` / `Style` / `ControlTemplate`。
**ControlTemplate 中的 `VisualStateManager` / `Trigger` 就是各交互状态的定义，必须读。**

## 布局
| XAML | Web |
|---|---|
| `Grid` + `RowDefinitions="Auto,*,48"` / `ColumnDefinitions` | `display:grid;grid-template-rows:auto 1fr 48px`；`Grid.Row/Column/RowSpan` 对应 `grid-row/column` |
| `StackPanel Orientation=Horizontal Spacing=8` | flex + gap |
| `DockPanel` | flex 嵌套（Top/Bottom 用列，Left/Right 用行，最后一个子元素填满剩余空间） |
| `WrapPanel` / `UniformGrid` | `flex-wrap:wrap` / `grid repeat(n,1fr)` |
| `Canvas` + `Canvas.Left/Top` | `position:absolute` |
| `Border CornerRadius BorderThickness Padding Background` | 对应的 CSS 属性 |
| `Margin="l,t,r,b"` | `margin:t r b l`（**顺序不同！**XAML 是 左,上,右,下） |
| `HorizontalAlignment=Stretch/Center` | `justify-self` / `align-self` |
| `ScrollViewer` | `overflow:auto` |
| `ItemsControl` / `ListView` / `ListBox` / `DataGrid` | 列表/表格，`ItemTemplate` 就是行模板 |
| `TabControl` / `TabView`（WinUI） | 标签页：WinUI TabView 的标签是圆角顶部 8，选中的标签与内容区连成一体 |
| `NavigationView`（WinUI） | 左侧导航：宽 320，收起 48；选中项左侧有 3x16 的强调色指示条，切换时带动画 |
| `Frame.Navigate(typeof(Page))` | `UI.go` |
| `ContentDialog` | modal：圆角 8，标题 20 semibold，按钮区背景为 `LayerFill`，主按钮用强调色 |
| `Flyout` / `MenuFlyout` / `ContextMenu` / `ContextFlyout` | `.ui-menu`（WinUI：圆角 8，阴影 + 1px 描边，条目高 32） |
| `TeachingTip` / `InfoBar` | 气泡 / 页内横幅（信息/成功/警告/错误四色） |
| `CommandBar` / `AppBarButton` | 工具栏：图标 16、按钮高 40 宽 48 |
| `MAUI Shell` + `TabBar` / `FlyoutItem` | 移动端底部标签 / 抽屉；同时给 iOS 和 Android 各出一个变体 |

## 交互状态
| XAML | Web |
|---|---|
| `VisualState x:Name="PointerOver"` | `:hover` |
| `VisualState "Pressed"` | `:active` |
| `VisualState "Disabled"` | `[disabled]` |
| `VisualState "Focused"` / `FocusVisualPrimaryBrush` | `:focus-visible`（WinUI 焦点框：2px 外框 + 1px 内框） |
| `Selected` / `Checked` | aria-selected / aria-checked |
| `Trigger Property="IsMouseOver" Value="True"` | `:hover` |
| `ToolTipService.ToolTip="X"` / `ToolTip="X"` | `data-tip`（Windows 约 500ms 延迟） |
| `KeyboardAccelerator Key="S" Modifiers="Control"` / `InputBinding` | `UI.shortcut("ctrl+s")` |
| `Storyboard` + `DoubleAnimation Duration="0:0:0.2"` + `EasingFunction` | transition / keyframes |
| `ThemeShadow` / `Translation="0,0,32"` | box-shadow |
| `ManipulationDelta` / `PointerWheelChanged` | `UI.gesture` / wheel |
| `AllowDrop` + `Drop` | 拖放高亮（虚线框 + 浅强调色背景） |
| `x:Bind` / `{Binding}` | 不实现绑定，填入 mock 值 |

## Fluent 2 / WinUI 3 设计参数
- 字体：`"Segoe UI Variable Text","Segoe UI",sans-serif`；Caption 12，Body 14，BodyStrong 14/600，Subtitle 20/600，Title 28/600，Display 68。
- 浅色：背景 Mica `#F3F3F3`，卡片 `rgba(255,255,255,.7)` 加 1px `rgba(0,0,0,.06)` 描边，文字 `rgba(0,0,0,.9)` / 次要 `.61`，强调色 `#005FB8`。
- 深色：Mica `#202020`，卡片 `rgba(255,255,255,.05)`，文字 `#fff` / 次要 `rgba(255,255,255,.79)`，强调色 `#60CDFF`。
- 控件：高 32，圆角 4（Overlay 圆角 8），hover 背景 `rgba(0,0,0,.037)` / 深色 `rgba(255,255,255,.06)`，pressed `.024`。
- 标准按钮底部描边更深（立体效果）：`border-bottom-color: rgba(0,0,0,.16)`。
- 动效：快 83ms，正常 167ms，慢 250ms；曲线 `cubic-bezier(0,0,0,1)`（减速）。
- 标题栏：高 32（带标签时 48），右侧按钮 46x32，关闭按钮 hover 为 `#C42B1C`。

## WPF 经典 / 第三方库
- 用了 MahApps / MaterialDesignInXaml / HandyControl / ModernWpf / WPF-UI 时，去读库的主题色定义，或在 README 截图里取色，并注明。
- `Window WindowStyle=None AllowsTransparency=True` 表示自绘标题栏，变体设 `chrome:"none"`，自己画。

## Avalonia
语法基本同 WPF，样式写法像 CSS：`<Style Selector="Button:pointerover">` 直接对应 `:hover`。FluentTheme / SimpleTheme 默认值参照 Fluent。
