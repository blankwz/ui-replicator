# Flutter

## B 档：直接编译成 Web（优先）
条件：本机有 `flutter`（`flutter --version`），且项目没有强依赖 Web 不支持的插件。
```bash
cd <flutter-project>
flutter config --enable-web
flutter pub get
flutter build web --release --base-href ./     # 产物在 build/web
cp -R build/web OUT/preview/variants/<id>
python3 $SKILL/scripts/inject_mock.py OUT/preview/variants/<id>/index.html
```
- 平台插件（`MethodChannel`、`path_provider`、`sqflite`、`firebase_*`、蓝牙/相机）在 Web 上会抛异常：
  在 `main.dart` 外面另写一个 `lib/main_preview.dart`，用假的 Repository/Service 替换真实实现，然后
  `flutter build web -t lib/main_preview.dart --base-href ./`。**只新建文件，不修改原项目文件**（可以在副本目录里操作）。
- 运行时是 Canvas 渲染，DOM 里看不到元素：截图验证可以，`capture.py` 的 hover 选择器不可用，改用 `{"mouse":[x,y]}` 步骤。
- iOS（Cupertino）和 Android（Material）两种外观：用 `?platform=ios` 不会生效，要在 preview 入口里设
  `debugDefaultTargetPlatformOverride = TargetPlatform.iOS` 再编译一份作为 iOS 变体。
- 构建失败超过两次就转 C 档，不要无限调依赖。

## C 档：翻译
| Flutter | Web |
|---|---|
| `Column` / `Row`（`mainAxisAlignment` / `crossAxisAlignment`） | flex（`justify-content` / `align-items`） |
| `Expanded(flex: n)` / `Flexible` / `Spacer` | `flex:n` |
| `Stack` + `Positioned` | relative + absolute |
| `Container(padding, margin, decoration: BoxDecoration(color, borderRadius, boxShadow, gradient))` | 对应 CSS |
| `SizedBox(height: 16)` | 间隔 div / gap |
| `ListView.builder` / `GridView` / `CustomScrollView` + `SliverAppBar` | 列表 / grid / 可折叠顶栏 |
| `Scaffold(appBar, body, bottomNavigationBar, drawer, floatingActionButton)` | 同 Material 规格（见 android-to-web.md） |
| `CupertinoPageScaffold` / `CupertinoNavigationBar` / `CupertinoTabScaffold` | iOS 规格（见 swiftui-to-web.md 的 UIKit 部分） |
| `InkWell` / `GestureDetector(onTap, onLongPress, onPanUpdate, onScaleUpdate)` | `.ripple` / `UI.gesture` |
| `MouseRegion(onEnter, onExit, cursor)` | `:hover` + cursor |
| `Tooltip(message:)` | `data-tip` |
| `Dismissible` | `.swipe-row` |
| `RefreshIndicator` | `UI.pullToRefresh` |
| `showDialog` / `showModalBottomSheet` / `showMenu` / `PopupMenuButton` | modal / `.sheet` / `.ui-menu` |
| `SnackBar` | `UI.toast` |
| `AnimatedContainer(duration, curve)` / `Hero` / `AnimatedSwitcher` / `PageRouteBuilder` | transition / 共享元素（用缩放近似）/ 淡入淡出 / 页面转场 |
| `Navigator.push` / go_router `routes` / auto_route | screens（go_router 的 path 列表就是 screens 全集） |
| `Shortcuts` + `Actions` / `CallbackShortcuts` | `UI.shortcut` |
| `ThemeData(colorScheme: ColorScheme.fromSeed(seedColor: X))` | 用种子色生成 M3 色板：取近似值，标注 `[推测]` |
| `Theme.of(context).textTheme.titleLarge` | M3 字体排版数值 |

`flutter_screenutil` 设计稿尺寸（`designSize: Size(375, 812)`）说明设计按 375 宽来做，数值要按 390/375 换算。
