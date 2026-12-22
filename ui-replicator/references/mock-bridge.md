# A 档 mock 数据格式（mock-data.js）

`inject_mock.py` 会在变体 `index.html` 的最前面依次加载：
`mock-bridge.js`（拦截层）→ `mock-data.js`（你写的数据）→ 安装 preload 对象。

## 平台参数
`--platform` 决定伪装成哪种外壳。**只伪装真实使用的那一种**，否则网页会误以为自己运行在桌面外壳里：
| platform | 会定义的全局对象 | 适用 |
|---|---|---|
| `web`（默认） | 只拦截 fetch / XHR / WebSocket / EventSource / WebRTC / 媒体设备 | 纯网页、PWA |
| `tauri` | `__TAURI__`、`__TAURI_INTERNALS__`（v1+v2 的 invoke、event、window 插件） | Tauri |
| `electron` | `window.electron`、`window.ipcRenderer` + `preload` 中声明的对象 | Electron |
| `wails` | `window.go.<pkg>.<Struct>.<Method>`、`window.runtime` | Wails |
| `webview` | `window.webkit.messageHandlers.*`、`window.chrome.webview` | 原生 App 内嵌网页（WKWebView / WebView2） |

## 完整示例
```js
window.__UI_MOCKS__ = {
  scenario: "connected",           // 默认场景；URL ?scenario=empty 可覆盖
  latency: 150,                    // 每个请求的模拟延迟，让加载态能被看到
  invoke: {                        // Tauri invoke / Wails 方法 / preload 方法共用
    "get_devices": { __scenarios: {
      default:  [{ id: "a", name: "studio-mac", os: "macos", online: true, ip: "100.64.0.2" },
                 { id: "b", name: "office-pc",  os: "windows", online: false, lastSeen: "2h ago" }],
      empty: [],
      error: () => { throw new Error("tailscale not running"); },   // 函数里抛错 = Promise reject
    }},
    "connect": (args) => ({ ok: true, sessionId: "s1", target: args && args.id }),
    "main.App.GetVersion": "1.4.2",                                   // Wails 全名优先，找不到时按方法名
    "electronAPI.getSettings": { theme: "system", startAtLogin: true }, // preload 全名优先
  },
  ipc: { "settings:get": { theme: "dark" } },                         // Electron ipcRenderer.invoke('settings:get')
  fetch: {                                                            // 按 "METHOD path" → "path" → 去掉 query 的顺序匹配，支持 * 通配
    "GET /api/status": { online: true, peers: 3 },
    "/api/peers*": [{ name: "studio-mac" }],
    "POST /api/login": { status: 401, body: { error: "Invalid code" } },   // 指定状态码
    "https://api.github.com/*": { tag_name: "v1.4.2" },               // 外网请求也会被拦截
  },
  ws: {                                                               // WebSocket
    "*": {
      onOpen: [{ type: "hello", version: 2 }],                        // 连上后依次推送
      reply: (msg) => msg.type === "ping" ? { type: "pong" } : null,  // 收到消息后的回复
      stream: [{ every: 1000, message: () => ({ type: "stats", fps: 58 + Math.round(Math.random() * 4), rtt: 18 }) }],
    },
  },
  events: [                                                           // Tauri listen / Wails EventsOn / Electron ipcRenderer.on
    { name: "device-online", payload: { id: "b" }, delay: 3000 },
  ],
  preload: {                                                          // contextBridge.exposeInMainWorld 的名字
    electronAPI: { platform: "darwin" },                              // 没写的方法自动转到 invoke 表
  },
  screen: { label: "studio-mac — Desktop", width: 2560, height: 1600 },  // 假屏幕流（远程桌面/会议类）
};
```

## 规则
- 数据来源：`ui_manifest.json` 的 `bridge_calls` 列出所有调用点。打开调用处的代码，看返回值被怎么用（字段名、类型），按需构造数据。
- 每个界面至少准备 `default`，以及源码里存在的 `empty` / `loading` / `error` 场景，并在 `variants.json` 的 `scenarios` 中声明。
  loading 场景可以写 `() => new Promise(() => {})`（永远不返回）。
- 打开浏览器控制台时，所有未 mock 的调用会打印 `[mock] unhandled ...`；`capture.py` 会把它们写进 `console.json` 的 `[mock-unhandled]`。
  交付前，影响界面显示的调用应全部补齐。
- WebRTC 会被替换成假连接：`setRemoteDescription` 之后自动进入 connected 状态，触发 `track` 事件并送出动态测试画面，DataChannel 变为 open。
  如果信令走 fetch/WebSocket，记得 mock 信令接口返回一个假 answer（`{type:"answer",sdp:"v=0 mock"}`）。
- 预览外壳发来的消息：`{type:"ui-replicator:emit", name, payload}` 可以手动触发事件，`{type:"ui-replicator:theme"}` 切换主题。
- 禁止在 mock 中写入真实 token、真实服务器地址、真实用户数据。
