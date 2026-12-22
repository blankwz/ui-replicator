# REPORT.md 模板

```markdown
# <repo> UI 复刻报告

- 源：<github url 或路径> @ <commit 短哈希>（`git -C $SRC rev-parse --short HEAD`）
- 生成时间：<日期>
- 启动：`cd <repo>-ui-replica/preview && python3 -m http.server 8765`，打开 http://localhost:8765

## 1. 技术栈与处理方式
| 平台 | 技术栈 | 档位 | 处理方式 | 变体 id |
|---|---|---|---|---|
| Web 查看器 | 原生 JS + CSS | A | 原文件复制 + mock-bridge(web) | web |
| macOS | AppKit + 少量 SwiftUI | C | 翻译 | macos |
| Windows 托盘面板 | Win32 自绘（Direct2D） | C | 翻译 | windows-panel |

## 2. 覆盖率
| 变体 | 清单 screens | 已实现 | 覆盖率 | 场景 |
|---|---|---|---|---|
| macos | 6 | 5 | 83% | default / empty / error |
未实现的页面及原因：……

## 3. 设计参数来源
- 真实值：颜色 N 个，字号 N 个，圆角 N 个（来源：文件列表）
- 推测值：……（每条写依据）

## 4. 验证
| 检查 | 结果 |
|---|---|
| 控制台错误 | 0（screenshots/console.json） |
| 未 mock 调用 | 0 |
| 原图比对 | web: 6.2%（original-hero.png），第 2 轮 |
| 交互截图 | hover-row.png、context-menu.png、settings.png |

## 5. 已知差异
- ……

## 6. 自检清单
（逐条粘贴 references/verification.md 并标注 [通过]/[失败]/[不适用]）
```
