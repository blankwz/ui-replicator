/* ui-replicator mock bridge.
 * Load BEFORE any app script. Makes a web front end run with no backend:
 *   Tauri (v1 window.__TAURI__ / v2 __TAURI_INTERNALS__), Electron preload objects + ipcRenderer,
 *   Wails (window.go / window.runtime), fetch, XMLHttpRequest, WebSocket, EventSource,
 *   RTCPeerConnection, getUserMedia / getDisplayMedia (animated fake screen), webkit/webview2 bridges.
 *
 * Data comes from window.__UI_MOCKS__ (define it in mock-data.js loaded right after this file):
 *   window.__UI_MOCKS__ = {
 *     scenario: "connected",                      // or from ?scenario=...
 *     invoke:  { "get_peers": [{name:"mac-mini"}], "connect": (args) => ({ok:true}) },   // tauri/wails/electron invoke
 *     ipc:     { "settings:get": {theme:"dark"} },                                       // electron ipcRenderer.invoke
 *     fetch:   { "GET /api/status": {online:true}, "/api/peers": [...], "POST /api/login": {status:401, body:{error:"x"}} },
 *     ws:      { "*": { onOpen: [ {type:"hello"} ], reply: (msg) => ({type:"ack"}) } },
 *     events:  [ {name:"peer-update", payload:{...}, delay: 1500} ],                     // tauri/wails/electron events
 *     preload: { "electronAPI": { getVersion: () => "1.2.3" } },                         // contextBridge names
 *     screen:  { label: "Remote Desktop", width: 1920, height: 1080 },                    // fake media stream
 *     latency: 120                                                                        // ms
 *   };
 * Values may be plain data, functions (args, ctx) => data, or {status, body, headers, delay}.
 * Every unmocked call is logged once with console.info("[mock] unhandled ...") and resolves to null/{}.
 */
(function () {
  "use strict";
  if (window.__UI_MOCK_INSTALLED__) return;
  window.__UI_MOCK_INSTALLED__ = true;

  var qs = new URLSearchParams(location.search);
  var cs = document.currentScript;
  // data-platform="web|tauri|electron|wails|webview" on the <script> tag (set by inject_mock.py --platform)
  var PLATFORM = (qs.get("mockPlatform") || (cs && cs.getAttribute("data-platform")) || "web").toLowerCase();
  var M = function () { return window.__UI_MOCKS__ || {}; };
  var scenario = function () { return qs.get("scenario") || M().scenario || "default"; };
  var latency = function () { var l = M().latency; return typeof l === "number" ? l : 80; };
  var logged = {};
  function unhandled(kind, key) {
    var k = kind + ":" + key;
    if (logged[k]) return;
    logged[k] = 1;
    console.info("[mock] unhandled " + kind + " -> " + key + "  (add it to window.__UI_MOCKS__." + kind + ")");
    (window.__UI_MOCK_UNHANDLED__ = window.__UI_MOCK_UNHANDLED__ || []).push(k);
  }
  function resolveVal(v, args) {
    try {
      if (typeof v === "function") v = v(args, { scenario: scenario() });
      if (v && typeof v === "object" && v.__scenarios) v = v.__scenarios[scenario()] ?? v.__scenarios.default;
    } catch (e) { return Promise.reject(e); }
    return Promise.resolve(v);
  }
  function delay(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function lookup(table, key) {
    if (!table) return undefined;
    if (Object.prototype.hasOwnProperty.call(table, key)) return table[key];
    var keys = Object.keys(table);
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i];
      if (k.indexOf("*") >= 0) {
        var rx = new RegExp("^" + k.replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*") + "$");
        if (rx.test(key)) return table[k];
      }
    }
    return undefined;
  }
  function call(kind, key, args) {
    var tbl = M()[kind];
    var v = lookup(tbl, key);
    if (v === undefined && kind !== "invoke") v = lookup(M().invoke, key);
    if (v === undefined) { unhandled(kind, key); return delay(latency()).then(function () { return null; }); }
    return delay(latency()).then(function () { return resolveVal(v, args); });
  }

  /* ---------- event bus shared by tauri / wails / electron ---------- */
  var listeners = {};
  function on(name, cb) { (listeners[name] = listeners[name] || []).push(cb); return function () { off(name, cb); }; }
  function off(name, cb) { listeners[name] = (listeners[name] || []).filter(function (f) { return f !== cb; }); }
  function emit(name, payload) { (listeners[name] || []).slice().forEach(function (cb) { try { cb(payload); } catch (e) { console.error(e); } }); }
  window.__UI_MOCK_EMIT__ = emit;
  window.addEventListener("load", function () {
    (M().events || []).forEach(function (ev) {
      setTimeout(function () { resolveVal(ev.payload).then(function (p) { emit(ev.name, p); }); }, ev.delay || 500);
    });
  });

  /* ---------- Tauri v1 + v2 (only when PLATFORM=tauri, otherwise apps would think they run in Tauri) ---------- */
  if (PLATFORM === "tauri") {
  var tauriInvoke = function (cmd, args) {
    if (cmd === "plugin:event|listen") return Promise.resolve(Math.floor(Math.random() * 1e9));
    if (cmd === "plugin:event|unlisten" || cmd === "plugin:event|emit") return Promise.resolve(null);
    if (/^plugin:(window|webview|app|os|path|shell|dialog|notification|clipboard-manager|process|updater|store|fs)\|/.test(cmd)) {
      var v = lookup(M().invoke, cmd);
      if (v !== undefined) return resolveVal(v, args);
      if (/\|(version|get_version|name|get_name)$/.test(cmd)) return Promise.resolve("1.0.0");
      if (/is_(maximized|fullscreen|minimized|focused|visible)$/.test(cmd)) return Promise.resolve(cmd.indexOf("visible") >= 0 || cmd.indexOf("focused") >= 0);
      if (/(platform|type)$/.test(cmd)) return Promise.resolve("macos");
      return Promise.resolve(null);
    }
    return call("invoke", cmd, args);
  };
  var tauriEvent = {
    listen: function (name, cb) { return Promise.resolve(on(name, function (p) { cb({ event: name, payload: p, id: 0 }); })); },
    once: function (name, cb) { var u = on(name, function (p) { u(); cb({ event: name, payload: p, id: 0 }); }); return Promise.resolve(u); },
    emit: function (name, payload) { emit(name, payload); return Promise.resolve(); },
  };
  window.__TAURI_INTERNALS__ = window.__TAURI_INTERNALS__ || {
    invoke: tauriInvoke,
    transformCallback: function (cb) { var id = Math.floor(Math.random() * 1e9); window["_" + id] = cb; return id; },
    convertFileSrc: function (p) { return p; },
    metadata: { currentWindow: { label: "main" }, currentWebview: { label: "main", windowLabel: "main" }, windows: [{ label: "main" }], webviews: [{ label: "main", windowLabel: "main" }] },
    plugins: {},
  };
  window.__TAURI_EVENT_PLUGIN_INTERNALS__ = window.__TAURI_EVENT_PLUGIN_INTERNALS__ || { unregisterListener: function () {} };
  window.__TAURI__ = window.__TAURI__ || {
    invoke: tauriInvoke, tauri: { invoke: tauriInvoke }, core: { invoke: tauriInvoke }, event: tauriEvent,
    window: { appWindow: { listen: tauriEvent.listen, minimize: noop, maximize: noop, close: noop, setTitle: noop, startDragging: noop, isMaximized: function () { return Promise.resolve(false); } },
              getCurrentWindow: function () { return window.__TAURI__.window.appWindow; } },
  };
  }
  function noop() { return Promise.resolve(); }

  /* ---------- Electron ---------- */
  var ipcRenderer = {
    invoke: function (ch) { var a = [].slice.call(arguments, 1); return call("ipc", ch, a); },
    send: function (ch) { unhandledOrCall(ch, [].slice.call(arguments, 1)); },
    sendSync: function (ch) { var v = lookup(M().ipc, ch); return typeof v === "function" ? v([].slice.call(arguments, 1)) : (v ?? null); },
    on: function (ch, cb) { on(ch, function (p) { cb({ sender: ipcRenderer }, p); }); return ipcRenderer; },
    once: function (ch, cb) { var u = on(ch, function (p) { u(); cb({ sender: ipcRenderer }, p); }); return ipcRenderer; },
    removeListener: function () { return ipcRenderer; }, removeAllListeners: function () { return ipcRenderer; }, off: function () { return ipcRenderer; },
  };
  function unhandledOrCall(ch, a) { if (lookup(M().ipc, ch) !== undefined) call("ipc", ch, a); else unhandled("ipc", ch); }
  if (PLATFORM === "electron") {
    window.ipcRenderer = window.ipcRenderer || ipcRenderer;
    window.electron = window.electron || { ipcRenderer: ipcRenderer, process: { platform: "darwin", versions: {} } };
  }
  // contextBridge-exposed objects: auto-proxy any method -> invoke table lookup "<name>.<method>" or "<method>"
  function makePreload(name, impl) {
    return new Proxy(impl || {}, {
      get: function (t, prop) {
        if (prop in t) return t[prop];
        if (typeof prop !== "string" || prop === "then") return undefined;
        return function () {
          var a = [].slice.call(arguments);
          if (/^on[A-Z]/.test(prop) && typeof a[0] === "function") { var evt = prop.slice(2); evt = evt[0].toLowerCase() + evt.slice(1); return on(evt, a[0]); }
          var key = name + "." + prop;
          if (lookup(M().invoke, key) !== undefined) return call("invoke", key, a);
          return call("invoke", prop, a);
        };
      },
    });
  }
  // Installs window[<name>] for every key of __UI_MOCKS__.preload (any platform). Missing methods auto-resolve via invoke table.
  function installPreloads() {
    var p = M().preload || {};
    Object.keys(p).forEach(function (n) { window[n] = makePreload(n, p[n]); });
  }
  window.__UI_MOCK_INSTALL_PRELOADS__ = installPreloads;

  /* ---------- Wails ---------- */
  if (PLATFORM === "wails") {
  window.go = window.go || new Proxy({}, {
    get: function (_, pkg) {
      return new Proxy({}, { get: function (_, struct) {
        return new Proxy({}, { get: function (_, method) {
          return function () { var a = [].slice.call(arguments); var full = pkg + "." + struct + "." + method; return lookup(M().invoke, full) !== undefined ? call("invoke", full, a) : call("invoke", String(method), a); };
        } });
      } });
    },
  });
  window.runtime = window.runtime || {
    EventsOn: function (n, cb) { return on(n, cb); }, EventsOnMultiple: function (n, cb) { return on(n, cb); }, EventsOnce: function (n, cb) { var u = on(n, function (p) { u(); cb(p); }); return u; },
    EventsOff: function () {}, EventsEmit: function (n, p) { emit(n, p); },
    WindowMinimise: function () {}, WindowMaximise: function () {}, WindowToggleMaximise: function () {}, WindowUnmaximise: function () {},
    WindowSetTitle: function (t) { document.title = t; }, WindowFullscreen: function () {}, WindowUnfullscreen: function () {}, WindowCenter: function () {},
    WindowIsMaximised: function () { return Promise.resolve(false); }, Quit: function () {}, Hide: function () {}, Show: function () {},
    BrowserOpenURL: function (u) { console.info("[mock] open url", u); }, Environment: function () { return Promise.resolve({ platform: "darwin", arch: "arm64", buildType: "production" }); },
    ClipboardGetText: function () { return Promise.resolve(""); }, ClipboardSetText: function () { return Promise.resolve(true); },
    LogPrint: function () {}, LogInfo: function () {}, LogDebug: function () {}, LogError: function () {}, LogWarning: function () {},
  };
  }

  /* ---------- webkit / WebView2 bridges (PLATFORM=webview: native app hosting a web view) ---------- */
  if (PLATFORM === "webview" && !window.webkit) window.webkit = { messageHandlers: new Proxy({}, { get: function (_, n) { return { postMessage: function (m) { console.info("[mock] webkit." + String(n), m); } }; } }) };
  if (PLATFORM === "webview" && !window.chrome) window.chrome = {};
  if (PLATFORM === "webview" && !window.chrome.webview) window.chrome.webview = { postMessage: function (m) { console.info("[mock] webview2", m); }, addEventListener: function () {}, removeEventListener: function () {} };

  /* ---------- fetch / XHR ---------- */
  var realFetch = window.fetch ? window.fetch.bind(window) : null;
  // Variants live in a sub folder (preview/variants/<id>/) but apps often request root-absolute assets ("/i18n/en.json").
  var BASE_DIR = location.pathname.replace(/[^/]*$/, "");
  function rebase(url) {
    if (typeof url !== "string" || url[0] !== "/" || url[1] === "/" || url.indexOf(BASE_DIR) === 0) return url;
    return isLocalAsset(url) ? BASE_DIR + url.slice(1) : url;
  }
  window.__UI_MOCK_REBASE__ = rebase;
  function isLocalAsset(url) {
    try {
      var u = new URL(url, location.href);
      if (u.origin !== location.origin) return false;
      return /\.(js|mjs|css|json|png|jpe?g|gif|svg|webp|ico|woff2?|ttf|otf|wasm|map|html?|txt|webmanifest|mp3|mp4|webm)$/i.test(u.pathname) && !/\/api\//.test(u.pathname);
    } catch (e) { return false; }
  }
  function fetchKey(method, url) {
    var u; try { u = new URL(url, location.href); } catch (e) { return [method + " " + url, url]; }
    var path = u.origin === location.origin ? u.pathname + u.search : u.href;
    var pathNoQ = u.origin === location.origin ? u.pathname : u.origin + u.pathname;
    return [method + " " + path, path, method + " " + pathNoQ, pathNoQ];
  }
  function mockResponse(method, url, body) {
    var keys = fetchKey(method, url), v;
    for (var i = 0; i < keys.length && v === undefined; i++) v = lookup(M().fetch, keys[i]);
    if (v === undefined) return null;
    return delay(latency()).then(function () { return resolveVal(v, { method: method, url: url, body: body }); }).then(function (r) {
      var status = 200, headers = { "content-type": "application/json" }, payload = r;
      if (r && typeof r === "object" && ("status" in r || "body" in r) && Object.keys(r).every(function (k) { return ["status", "body", "headers", "delay"].indexOf(k) >= 0; })) {
        status = r.status || 200; payload = r.body; headers = Object.assign(headers, r.headers || {});
      }
      var text = typeof payload === "string" ? payload : JSON.stringify(payload ?? null);
      if (typeof payload === "string" && !(r && r.headers && r.headers["content-type"])) headers["content-type"] = "text/plain";
      return { status: status, headers: headers, text: text };
    });
  }
  window.fetch = function (input, init) {
    var url = typeof input === "string" ? input : (input && input.url) || String(input);
    var method = ((init && init.method) || (input && input.method) || "GET").toUpperCase();
    var p = mockResponse(method, url, init && init.body);
    if (p) return p.then(function (r) { return new Response(r.status === 204 ? null : r.text, { status: r.status, headers: r.headers }); });
    if (realFetch && isLocalAsset(url)) return realFetch(typeof input === "string" ? rebase(input) : input, init);
    unhandled("fetch", method + " " + url);
    return delay(latency()).then(function () { return new Response("{}", { status: 200, headers: { "content-type": "application/json" } }); });
  };
  var RealXHR = window.XMLHttpRequest;
  function MockXHR() { this._x = new RealXHR(); this.readyState = 0; this.status = 0; this.responseText = ""; this.response = null; this._h = {}; this.upload = { addEventListener: function () {} }; this._ls = {}; }
  MockXHR.prototype.open = function (m, u) { this._m = (m || "GET").toUpperCase(); this._u = u; this.readyState = 1; if (isLocalAsset(u)) { this._real = true; var args = [].slice.call(arguments); args[1] = rebase(u); this._x.open.apply(this._x, args); } };
  MockXHR.prototype.setRequestHeader = function (k, v) { if (this._real) this._x.setRequestHeader(k, v); };
  MockXHR.prototype.getResponseHeader = function (k) { return this._real ? this._x.getResponseHeader(k) : (this._h[k.toLowerCase()] || null); };
  MockXHR.prototype.getAllResponseHeaders = function () { return this._real ? this._x.getAllResponseHeaders() : ""; };
  MockXHR.prototype.addEventListener = function (n, cb) { (this._ls[n] = this._ls[n] || []).push(cb); };
  MockXHR.prototype.removeEventListener = function () {};
  MockXHR.prototype.abort = function () {};
  MockXHR.prototype._fire = function (n) { var self = this; if (typeof self["on" + n] === "function") self["on" + n]({ target: self }); (self._ls[n] || []).forEach(function (cb) { cb({ target: self }); }); };
  MockXHR.prototype.send = function (body) {
    var self = this;
    if (self._real) {
      var x = self._x;
      x.onreadystatechange = function () { self.readyState = x.readyState; if (x.readyState === 4) { self.status = x.status; self.responseText = x.responseText; self.response = x.response; self._fire("readystatechange"); self._fire("load"); self._fire("loadend"); } };
      x.send(body); return;
    }
    var p = mockResponse(self._m, self._u, body) || (unhandled("fetch", self._m + " " + self._u), delay(latency()).then(function () { return { status: 200, headers: {}, text: "{}" }; }));
    p.then(function (r) {
      self.readyState = 4; self.status = r.status; self.responseText = r.text; self._h = r.headers || {};
      try { self.response = self.responseType === "json" ? JSON.parse(r.text) : r.text; } catch (e) { self.response = r.text; }
      self._fire("readystatechange"); self._fire("load"); self._fire("loadend");
    });
  };
  window.XMLHttpRequest = MockXHR;

  /* ---------- WebSocket / EventSource ---------- */
  function MockWS(url) {
    var self = this; self.url = String(url); self.readyState = 0; self.protocol = ""; self.binaryType = "blob"; self.bufferedAmount = 0; self._ls = {};
    var cfg = lookup(M().ws, self.url) || lookup(M().ws, "*") || null;
    if (!cfg) unhandled("ws", self.url);
    setTimeout(function () {
      self.readyState = 1; self._fire("open", {});
      ((cfg && cfg.onOpen) || []).forEach(function (m, i) { setTimeout(function () { self._recv(m); }, 50 * (i + 1)); });
      ((cfg && cfg.stream) || []).forEach(function (s) { setInterval(function () { resolveVal(s.message).then(function (m) { self._recv(m); }); }, s.every || 1000); });
    }, latency());
    self._cfg = cfg;
  }
  MockWS.CONNECTING = 0; MockWS.OPEN = 1; MockWS.CLOSING = 2; MockWS.CLOSED = 3;
  MockWS.prototype.CONNECTING = 0; MockWS.prototype.OPEN = 1; MockWS.prototype.CLOSING = 2; MockWS.prototype.CLOSED = 3;
  MockWS.prototype.addEventListener = function (n, cb) { (this._ls[n] = this._ls[n] || []).push(cb); };
  MockWS.prototype.removeEventListener = function (n, cb) { this._ls[n] = (this._ls[n] || []).filter(function (f) { return f !== cb; }); };
  MockWS.prototype._fire = function (n, ev) { if (typeof this["on" + n] === "function") this["on" + n](ev); (this._ls[n] || []).forEach(function (cb) { cb(ev); }); };
  MockWS.prototype._recv = function (m) { this._fire("message", { data: typeof m === "string" ? m : JSON.stringify(m) }); };
  MockWS.prototype.send = function (data) {
    var self = this, cfg = self._cfg;
    if (cfg && cfg.reply) { var parsed = data; try { parsed = JSON.parse(data); } catch (e) {} resolveVal(cfg.reply, parsed).then(function (r) { if (r != null) [].concat(r).forEach(function (m) { setTimeout(function () { self._recv(m); }, latency()); }); }); }
  };
  MockWS.prototype.close = function () { this.readyState = 3; this._fire("close", { code: 1000, reason: "", wasClean: true }); };
  window.WebSocket = MockWS;
  function MockES(url) { var self = this; self.url = url; self.readyState = 1; self._ls = {}; unhandled("eventsource", url); setTimeout(function () { self._fire("open", {}); }, latency()); }
  MockES.prototype.addEventListener = MockWS.prototype.addEventListener; MockES.prototype.removeEventListener = MockWS.prototype.removeEventListener;
  MockES.prototype._fire = MockWS.prototype._fire; MockES.prototype.close = function () { this.readyState = 2; };
  window.EventSource = MockES;

  /* ---------- fake media stream (remote desktop / video call UIs) ---------- */
  function fakeStream(kind) {
    var s = M().screen || {}; var w = s.width || 1280, h = s.height || 720;
    var c = document.createElement("canvas"); c.width = w; c.height = h; var g = c.getContext("2d"); var t0 = performance.now();
    function draw() {
      var t = (performance.now() - t0) / 1000;
      var grd = g.createLinearGradient(0, 0, w, h); grd.addColorStop(0, "#1e293b"); grd.addColorStop(1, "#0f172a"); g.fillStyle = grd; g.fillRect(0, 0, w, h);
      g.fillStyle = "rgba(255,255,255,.08)"; for (var i = 0; i < 6; i++) g.fillRect(60 + i * 140, h - 90, 110, 70);
      g.fillStyle = "#e2e8f0"; g.fillRect(w * 0.18, h * 0.16, w * 0.5, h * 0.55); g.fillStyle = "#cbd5e1"; g.fillRect(w * 0.18, h * 0.16, w * 0.5, 28);
      g.fillStyle = "#3b82f6"; g.beginPath(); g.arc(w / 2 + Math.cos(t) * w * 0.25, h / 2 + Math.sin(t * 1.3) * h * 0.2, 10, 0, 7); g.fill();
      g.fillStyle = "#94a3b8"; g.font = "600 " + Math.round(h / 24) + "px -apple-system,Segoe UI,sans-serif"; g.fillText((s.label || "Mock " + kind) + "  " + new Date().toLocaleTimeString(), 40, 60);
      requestAnimationFrame(draw);
    }
    draw();
    return c.captureStream ? c.captureStream(30) : new MediaStream();
  }
  window.__UI_MOCK_STREAM__ = fakeStream;
  if (navigator.mediaDevices) {
    navigator.mediaDevices.getUserMedia = function () { return Promise.resolve(fakeStream("camera")); };
    navigator.mediaDevices.getDisplayMedia = function () { return Promise.resolve(fakeStream("screen")); };
    navigator.mediaDevices.enumerateDevices = function () { return Promise.resolve([{ kind: "videoinput", label: "Mock Camera", deviceId: "mock" }, { kind: "audioinput", label: "Mock Mic", deviceId: "mock" }]); };
  }

  /* ---------- WebRTC: fake peer that "connects" and delivers a fake video track ---------- */
  function MockPC() {
    var self = this; self._ls = {}; self.connectionState = "new"; self.iceConnectionState = "new"; self.signalingState = "stable"; self.localDescription = null; self.remoteDescription = null; self._channels = [];
  }
  MockPC.prototype.addEventListener = MockWS.prototype.addEventListener; MockPC.prototype.removeEventListener = MockWS.prototype.removeEventListener; MockPC.prototype._fire = MockWS.prototype._fire;
  MockPC.prototype.createOffer = function () { return Promise.resolve({ type: "offer", sdp: "v=0 mock" }); };
  MockPC.prototype.createAnswer = function () { return Promise.resolve({ type: "answer", sdp: "v=0 mock" }); };
  MockPC.prototype.setLocalDescription = function (d) { this.localDescription = d || { type: "offer", sdp: "v=0 mock" }; var self = this; setTimeout(function () { self._fire("icecandidate", { candidate: null }); self.iceGatheringState = "complete"; self._fire("icegatheringstatechange", {}); }, 50); return Promise.resolve(); };
  MockPC.prototype.setRemoteDescription = function (d) {
    var self = this; self.remoteDescription = d;
    setTimeout(function () {
      self.connectionState = "connected"; self.iceConnectionState = "connected";
      self._fire("iceconnectionstatechange", {}); self._fire("connectionstatechange", {});
      var st = fakeStream("remote"); var tr = st.getVideoTracks()[0];
      if (tr) self._fire("track", { track: tr, streams: [st], receiver: {}, transceiver: {} });
      self._channels.forEach(function (ch) { ch.readyState = "open"; ch._fire("open", {}); });
    }, latency() * 2);
    return Promise.resolve();
  };
  MockPC.prototype.addIceCandidate = function () { return Promise.resolve(); };
  MockPC.prototype.addTransceiver = function () { return { receiver: { track: null }, sender: {}, setCodecPreferences: function () {} }; };
  MockPC.prototype.addTrack = function () { return {}; };
  MockPC.prototype.getStats = function () { return Promise.resolve(new Map()); };
  MockPC.prototype.getSenders = function () { return []; }; MockPC.prototype.getReceivers = function () { return []; }; MockPC.prototype.getTransceivers = function () { return []; };
  MockPC.prototype.close = function () { this.connectionState = "closed"; this._fire("connectionstatechange", {}); };
  MockPC.prototype.createDataChannel = function (label) {
    var ch = { label: label, readyState: "connecting", bufferedAmount: 0, binaryType: "arraybuffer", _ls: {}, send: function () {}, close: function () { ch.readyState = "closed"; } };
    ch.addEventListener = MockWS.prototype.addEventListener; ch.removeEventListener = MockWS.prototype.removeEventListener; ch._fire = MockWS.prototype._fire;
    this._channels.push(ch); return ch;
  };
  window.RTCPeerConnection = MockPC; window.webkitRTCPeerConnection = MockPC;

  /* ---------- misc browser APIs that commonly throw in file/preview contexts ---------- */
  try { if (navigator.serviceWorker) navigator.serviceWorker.register = function () { return Promise.resolve({ unregister: function () {} }); }; } catch (e) {}
  if (window.Notification) { try { Notification.requestPermission = function () { return Promise.resolve("granted"); }; } catch (e) {} }

  // inject_mock.py adds <script>__UI_MOCK_INSTALL_PRELOADS__()</script> right after mock-data.js

  // scenario + theme control from the preview shell
  window.addEventListener("message", function (e) {
    var d = e.data || {};
    if (d.type === "ui-replicator:emit") emit(d.name, d.payload);
    if (d.type === "ui-replicator:theme") document.documentElement.setAttribute("data-theme", d.theme);
  });
})();
