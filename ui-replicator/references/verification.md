# 最终自检清单（复制到 REPORT.md 末尾逐条标注 [通过]/[失败]/[不适用]）

## 结构
1. 输出目录符合 SKILL.md 第 0 节的契约（REPORT.md、INTERACTIONS.md、analysis/*、preview/*、screenshots/*）。
2. `analysis/stack.json` 中每个 UI 技术栈都有对应变体；没做的在 REPORT 中说明原因（例如：只是测试代码、辅助界面已合并到另一个变体）。
3. `preview/variants.json` 有效 JSON，每个 `src` 文件都存在；`meta.json` 填写了仓库名。

## 运行
4. 在 `preview/` 目录执行 `python3 -m http.server` 后能打开，外壳可以切换所有变体。
5. `screenshots/console.json` 中没有 `[error]`、`[pageerror]`、`[goto]`；`[requestfailed]` 只允许是被故意阻止的外网请求。
6. `[mock-unhandled]` 为空，或剩下的都不影响界面显示（在 REPORT 中逐条说明）。
7. 断网也能显示（没有 CDN 依赖）：`grep -rE "https?://(cdn|unpkg|fonts\.googleapis|cdnjs)" preview/variants` 没有结果。

## 忠实度
8. 界面文案全部来自源码（抽查 10 条，能在 `ui_manifest.json` 的 strings 或源码中搜到）。
9. tokens.css 中的颜色、字号、圆角主要来自源码；推测值都有 `[推测]` 注释。
10. 窗口或页面尺寸与源码一致（默认窗口大小、侧栏宽度、行高）。
11. 图标来自仓库资源，或是标注了 `[推测]` 的同名线框 SVG；没有用 Emoji 当图标。
12. 有原图时，diff 不超过 15%，或在 REPORT 中解释差异来源（例如：原图是旧版本）。

## 交互细节
13. 源码中所有 hover 效果都实现了（抽查 `ui_manifest.json` 的 interactions.hover 中的样本，逐条在复刻里找到对应效果）。
14. tooltip、右键菜单、快捷键、手势、动画：每类要么实现，要么在 INTERACTIONS.md 中标 `[未实现]` 并写原因。
15. 可交互控件具备 hover / pressed / focus-visible / disabled 四态（源码有的）。
16. 空状态 / 加载 / 错误三种状态：源码里存在的都能通过 `?scenario=` 看到。
17. 移动端变体：安全区没有被遮挡；手势用鼠标也能操作（拖动、长按）。
18. 用 `capture.py --actions` 至少截了 3 张交互状态图（例如 hover、右键菜单、弹窗），放在 screenshots/ 中。

## 文档
19. INTERACTIONS.md 按“页面 → 控件 → 状态”组织，每条写了源码 `file:line`。
20. REPORT.md 写了覆盖率、推测项、未实现项、启动方式。
