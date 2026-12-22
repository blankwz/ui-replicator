/* ui-replicator preview shell. Reads variants.json (+ optional meta.json) and frames each variant. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var state = { variants: [], cur: null, theme: localStorage.getItem("uir-theme") || "light", frame: true, zoom: "fit", scenario: "" };
  var MOBILE = { ios: [390, 844], android: [412, 915] };

  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function now() { var d = new Date(); return d.getHours() + ":" + String(d.getMinutes()).padStart(2, "0"); }
  var ICON = {
    sig: '<svg width="18" height="12" viewBox="0 0 18 12" fill="currentColor"><rect x="0" y="8" width="3" height="4" rx="1"/><rect x="5" y="5.5" width="3" height="6.5" rx="1"/><rect x="10" y="3" width="3" height="9" rx="1"/><rect x="15" y="0" width="3" height="12" rx="1"/></svg>',
    wifi: '<svg width="16" height="12" viewBox="0 0 16 12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M1.5 4.2a9.5 9.5 0 0 1 13 0"/><path d="M4.2 7a5.6 5.6 0 0 1 7.6 0"/><circle cx="8" cy="10" r="1" fill="currentColor"/></svg>',
    bat: '<svg width="26" height="12" viewBox="0 0 26 12" fill="none"><rect x=".5" y=".5" width="22" height="11" rx="3.5" stroke="currentColor" opacity=".4"/><rect x="2" y="2" width="18" height="8" rx="2" fill="currentColor"/><rect x="24" y="4" width="1.6" height="4" rx=".8" fill="currentColor" opacity=".4"/></svg>',
    min: '<svg width="10" height="10"><path d="M0 5h10" stroke="currentColor"/></svg>',
    max: '<svg width="10" height="10"><rect x=".5" y=".5" width="9" height="9" fill="none" stroke="currentColor"/></svg>',
    close: '<svg width="10" height="10"><path d="M0 0l10 10M10 0L0 10" stroke="currentColor"/></svg>',
  };

  function variantUrl(v) {
    var u = v.src + (v.src.indexOf("?") >= 0 ? "&" : "?") + "theme=" + state.theme;
    if (state.scenario) u += "&scenario=" + encodeURIComponent(state.scenario);
    return u;
  }

  function build(v) {
    var dev = $("device"); dev.innerHTML = ""; dev.className = "device";
    var p = v.platform || "web";
    var iframe = el("iframe"); iframe.src = variantUrl(v); iframe.title = v.label || v.id;
    iframe.setAttribute("allow", "clipboard-read; clipboard-write; fullscreen; display-capture; camera; microphone");
    iframe.addEventListener("load", function () { post({ type: "ui-replicator:theme", theme: state.theme }); });
    var W, H;
    if (MOBILE[p]) {
      W = MOBILE[p][0]; H = MOBILE[p][1];
      if (!state.frame) { dev.classList.add("f-none"); dev.style.width = W + "px"; dev.style.height = H + "px"; dev.appendChild(iframe); return [W, H]; }
      var pad = p === "ios" ? 14 : 10;
      dev.classList.add(p === "ios" ? "f-ios" : "f-android");
      dev.style.width = W + pad * 2 + "px"; dev.style.height = H + pad * 2 + "px";
      var scr = el("div", "screen"); scr.appendChild(iframe);
      if (v.statusBarInk) dev.style.setProperty("--sb-ink", v.statusBarInk);
      if (p === "ios") {
        scr.appendChild(el("div", "island"));
        scr.appendChild(el("div", "sb", "<span>9:41</span><span style='display:flex;gap:6px;align-items:center'>" + ICON.sig + ICON.wifi + ICON.bat + "</span>"));
        scr.appendChild(el("div", "home"));
      } else {
        scr.appendChild(el("div", "cam"));
        scr.appendChild(el("div", "sb", "<span>" + now() + "</span><span style='display:flex;gap:6px;align-items:center'>" + ICON.wifi + ICON.sig + ICON.bat + "</span>"));
        scr.appendChild(el("div", "nav"));
      }
      dev.appendChild(scr);
      return [W + pad * 2, H + pad * 2];
    }
    W = v.width || (p === "tray" || p === "tray-mac" || p === "tray-win" ? 360 : 1280);
    H = v.height || (p === "tray" || p === "tray-mac" || p === "tray-win" ? 480 : 800);
    var chrome = state.frame && v.chrome !== "none";
    if (p === "tray" || p === "tray-mac") {
      dev.classList.add("f-tray");
      var mb = el("div", "menubar", "<span>" + ICON.wifi + "</span><span class='me'>" + (v.trayIcon || "&#9679;") + "</span><span>" + now() + "</span>");
      var pop = el("div", "pop"); pop.style.width = W + "px"; pop.style.height = H + "px"; pop.appendChild(iframe);
      if (state.frame) dev.appendChild(mb);
      dev.appendChild(pop);
      return [Math.max(720, W + 60), H + (state.frame ? 32 : 0)];
    }
    if (p === "tray-win") {
      dev.classList.add("f-tray-win");
      var popW = el("div", "pop"); popW.style.width = W + "px"; popW.style.height = H + "px"; popW.appendChild(iframe);
      dev.appendChild(popW);
      if (state.frame) {
        var tbW = el("div", "taskbar", "<span style='width:80px'></span><span class='tb-center'><i></i><i></i><i></i><i></i></span><span class='tb-tray'><span class='me'>" + (v.trayIcon || "&#9679;") + "</span><span>" + ICON.wifi + "</span><span>" + now() + "</span></span>");
        dev.appendChild(tbW);
      }
      return [Math.max(760, W + 24), H + (state.frame ? 48 : 0)];
    }
    var bar = 0, body = el("div", "body"); body.appendChild(iframe);
    if (p === "macos") {
      dev.classList.add("f-macos");
      if (chrome) { bar = 28; dev.appendChild(el("div", "tb", "<div class='lights'><i>&times;</i><i>&minus;</i><i>+</i></div><div class='ttl'>" + (v.windowTitle || v.label || "") + "</div>")); }
    } else if (p === "windows") {
      dev.classList.add("f-windows");
      if (chrome) { bar = 32; dev.appendChild(el("div", "tb", "<span class='ttl'>" + (v.windowTitle || v.label || "") + "</span><span class='wb'><span>" + ICON.min + "</span><span>" + ICON.max + "</span><span class='x'>" + ICON.close + "</span></span>")); }
    } else if (p === "linux") {
      dev.classList.add("f-linux");
      if (chrome) { bar = 46; dev.appendChild(el("div", "tb", (v.windowTitle || v.label || "") + "<span class='wb'><span>&minus;</span><span>&#9633;</span><span>&times;</span></span>")); }
    } else {
      dev.classList.add(chrome ? "f-web" : "f-none");
      if (chrome) { bar = 38; dev.appendChild(el("div", "tb", "<div class='lights'><i></i><i></i><i></i></div><div class='url'>" + (v.url || "https://app.example.com/") + "</div>")); }
    }
    if (!state.frame) dev.className = "device f-none";
    dev.appendChild(body);
    dev.style.width = W + "px"; dev.style.height = H + bar + "px";
    return [W, H + bar];
  }

  function fit(size) {
    var dev = $("device"), stage = $("scaler");
    var z = state.zoom === "fit" ? Math.min(1, (stage.clientWidth - 56) / size[0], (stage.clientHeight - 56) / size[1]) : parseFloat(state.zoom);
    dev.style.transform = "scale(" + z + ")";
    dev.style.margin = (-(1 - z) * size[1] / 2) + "px " + (-(1 - z) * size[0] / 2) + "px";
  }

  var lastSize = [0, 0];
  function select(id) {
    var v = state.variants.find(function (x) { return x.id === id; }) || state.variants[0];
    if (!v) return;
    state.cur = v;
    history.replaceState(null, "", "?v=" + encodeURIComponent(v.id));
    [].forEach.call(document.querySelectorAll(".tab"), function (t) { t.setAttribute("aria-selected", t.dataset.id === v.id ? "true" : "false"); });
    var sc = $("scenario"); sc.innerHTML = "<option value=''>default</option>" + (v.scenarios || []).map(function (s) { return "<option" + (s === state.scenario ? " selected" : "") + ">" + s + "</option>"; }).join("");
    if ((v.scenarios || []).indexOf(state.scenario) < 0) state.scenario = "";
    lastSize = build(v); fit(lastSize);
    $("open").href = variantUrl(v);
    $("pTitle").textContent = v.label || v.id;
    $("pMeta").innerHTML = [["平台", v.platform], ["档位", v.tier], ["技术栈", v.stack], ["覆盖", v.coverage], ["源码", v.source]].filter(function (r) { return r[1]; })
      .map(function (r) { return "<dt>" + r[0] + "</dt><dd>" + String(r[1]).replace(/</g, "&lt;") + "</dd>"; }).join("");
    $("pNotes").textContent = v.notes || "";
  }

  function post(msg) { var f = document.querySelector("#device iframe"); if (f && f.contentWindow) f.contentWindow.postMessage(msg, "*"); }

  function applyTheme() {
    document.documentElement.setAttribute("data-theme", state.theme);
    $("theme").textContent = state.theme === "dark" ? "浅色" : "深色";
    localStorage.setItem("uir-theme", state.theme);
  }

  function init(variants, meta) {
    state.variants = variants;
    if (meta.title) { $("title").textContent = meta.title; document.title = meta.title + " - UI Replica"; }
    if (meta.subtitle) $("subtitle").textContent = meta.subtitle;
    var tabs = $("tabs");
    variants.forEach(function (v) {
      var b = el("button", "tab", (v.label || v.id) + (v.tier ? "<span class='tier'>" + v.tier + "</span>" : ""));
      b.dataset.id = v.id; b.setAttribute("role", "tab");
      b.onclick = function () { select(v.id); };
      tabs.appendChild(b);
    });
    applyTheme();
    select(new URLSearchParams(location.search).get("v"));
  }

  $("zoom").onchange = function (e) { state.zoom = e.target.value; fit(lastSize); };
  $("scenario").onchange = function (e) { state.scenario = e.target.value; select(state.cur.id); };
  $("theme").onclick = function () { state.theme = state.theme === "dark" ? "light" : "dark"; applyTheme(); post({ type: "ui-replicator:theme", theme: state.theme }); };
  $("frameToggle").onclick = function () { state.frame = !state.frame; this.setAttribute("aria-pressed", String(!state.frame)); select(state.cur.id); };
  $("info").onclick = function () { var p = $("panel"); p.hidden = !p.hidden; this.setAttribute("aria-pressed", String(!p.hidden)); fit(lastSize); };
  window.addEventListener("resize", function () { fit(lastSize); });
  document.addEventListener("keydown", function (e) {
    if (e.target.tagName === "SELECT") return;
    var i = state.variants.indexOf(state.cur);
    if (e.key === "]" && i < state.variants.length - 1) select(state.variants[i + 1].id);
    if (e.key === "[" && i > 0) select(state.variants[i - 1].id);
  });

  Promise.all([
    fetch("variants.json").then(function (r) { return r.json(); }),
    fetch("meta.json").then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }),
  ]).then(function (res) { init(res[0], res[1]); }).catch(function (e) {
    $("stage").innerHTML = "<p style='padding:40px'>无法读取 variants.json：" + e + "<br>请用 <code>python3 -m http.server</code> 在 preview/ 目录启动，不要直接双击打开。</p>";
  });
})();
