/* ui-replicator kit.js — tiny, dependency-free helpers for faithful UI replicas.
 * Declarative attributes (work without writing JS):
 *   data-screen="home"            screen container; data-go="settings" navigates; data-back goes back
 *   data-tip="Text" [data-tip-delay=ms] [data-tip-pos=top|bottom|left|right]   tooltip
 *   data-menu="menuId"            right-click (and long-press) opens <template id="menu-menuId">
 *   data-menu-click="menuId"      left-click opens the menu as a dropdown under the element
 *   data-open="dialogId" / data-close        <dialog class="modal" id="dialogId">
 *   data-sheet="sheetId"          opens bottom sheet <div class="sheet" id="sheetId"> (drag down to dismiss)
 *   data-tabs + [data-tab=x] / [data-panel=x]   segmented control / tab bar
 *   data-toast="Text"             click shows toast
 *   data-when="empty loading"     visible only in these scenarios (?scenario=...)
 *   .ripple                       Material ripple on press
 *   .swipe-row > .content + .actions        swipe left to reveal actions (mobile)
 * Menu template items: <div class="mi" data-action="rename" data-sc="⌘R">Rename</div>, <div class="sep"></div>,
 *   <div class="hdr">Title</div>, class "danger", aria-disabled="true".
 * JS API: UI.go(name), UI.back(), UI.toast(text,{type,ms}), UI.shortcut("mod+k", fn, "desc"), UI.gesture(el, handlers),
 *   UI.openMenu(id, x, y, anchorEl), UI.on("action:rename", fn), UI.scenario, UI.os, UI.pullToRefresh(scrollEl, fn).
 */
(function () {
  "use strict";
  var qs = new URLSearchParams(location.search);
  var doc = document, root = doc.documentElement;
  var bus = {};
  var UI = window.UI = {
    os: qs.get("os") || root.dataset.os || (/Mac|iPhone|iPad/.test(navigator.platform) ? "mac" : "win"),
    scenario: qs.get("scenario") || "default",
    on: function (n, f) { (bus[n] = bus[n] || []).push(f); },
    emit: function (n, d) { (bus[n] || []).forEach(function (f) { f(d); }); },
  };

  /* ---------- theme + scenario ---------- */
  function setTheme(t) { if (t) root.setAttribute("data-theme", t); }
  setTheme(qs.get("theme"));
  window.addEventListener("message", function (e) { if (e.data && e.data.type === "ui-replicator:theme") setTheme(e.data.theme); });
  root.setAttribute("data-scenario", UI.scenario);
  function applyScenario() {
    doc.querySelectorAll("[data-when]").forEach(function (el) {
      el.classList.toggle("on", el.getAttribute("data-when").split(/\s+/).indexOf(UI.scenario) >= 0);
    });
    doc.querySelectorAll("[data-unless]").forEach(function (el) {
      el.hidden = el.getAttribute("data-unless").split(/\s+/).indexOf(UI.scenario) >= 0;
    });
  }

  /* ---------- screens (hash routing with back stack) ---------- */
  var stack = [];
  UI.go = function (name, opts) {
    var target = doc.querySelector('[data-screen="' + name + '"]');
    if (!target) { console.warn("[kit] no screen", name); return; }
    var cur = doc.querySelector("[data-screen][data-active]");
    if (cur && cur !== target) { cur.removeAttribute("data-active"); if (!(opts && opts.replace)) stack.push(cur.dataset.screen); }
    target.setAttribute("data-active", "");
    root.setAttribute("data-nav", opts && opts.back ? "pop" : "push");
    if (location.hash.slice(1) !== name) history.replaceState(null, "", "#" + name + location.search.replace(/^\?/, "?"));
    doc.querySelectorAll("[data-go]").forEach(function (b) {
      if (b.closest("[data-nav-group]")) b.setAttribute("aria-current", b.dataset.go === name ? "page" : "false");
    });
    UI.emit("screen", name);
  };
  UI.back = function () { var p = stack.pop(); if (p) UI.go(p, { replace: true, back: true }); };

  /* ---------- tooltip ---------- */
  var tip = null, tipTimer = 0, tipFor = null, warm = 0;
  function showTip(el) {
    var text = el.getAttribute("data-tip"); if (!text) return;
    if (!tip) { tip = doc.createElement("div"); tip.className = "ui-tip"; tip.setAttribute("role", "tooltip"); doc.body.appendChild(tip); }
    tip.textContent = text; tip.classList.remove("show"); tip.style.left = "-9999px"; tip.style.top = "0";
    var r = el.getBoundingClientRect(), t = tip.getBoundingClientRect(), pos = el.getAttribute("data-tip-pos") || "bottom", g = 6, x, y;
    if (pos === "top") { x = r.left + r.width / 2 - t.width / 2; y = r.top - t.height - g; }
    else if (pos === "left") { x = r.left - t.width - g; y = r.top + r.height / 2 - t.height / 2; }
    else if (pos === "right") { x = r.right + g; y = r.top + r.height / 2 - t.height / 2; }
    else { x = r.left + r.width / 2 - t.width / 2; y = r.bottom + g; }
    x = Math.max(4, Math.min(innerWidth - t.width - 4, x)); y = Math.max(4, Math.min(innerHeight - t.height - 4, y));
    tip.style.left = x + "px"; tip.style.top = y + "px";
    requestAnimationFrame(function () { tip && tip.classList.add("show"); });
  }
  function hideTip() { clearTimeout(tipTimer); tipFor = null; if (tip) tip.classList.remove("show"); }
  doc.addEventListener("pointerover", function (e) {
    var el = e.target.closest && e.target.closest("[data-tip]");
    if (el === tipFor) return;
    hideTip(); if (!el || e.pointerType === "touch") return;
    tipFor = el;
    var d = el.getAttribute("data-tip-delay");
    d = d != null ? +d : parseInt(getComputedStyle(root).getPropertyValue("--tip-delay")) || 600;
    tipTimer = setTimeout(function () { showTip(el); warm = Date.now(); }, Date.now() - warm < 800 ? 50 : d); // warm-up like native
  });
  doc.addEventListener("pointerdown", hideTip, true);
  doc.addEventListener("scroll", hideTip, true);

  /* ---------- context / dropdown menus ---------- */
  var menu = null, menuItems = [], kbdIdx = -1;
  var menuAnchor = null;
  function closeMenu() {
    if (menuAnchor) { menuAnchor.removeAttribute("data-menu-open"); menuAnchor = null; }
    if (menu) { menu.remove(); menu = null; menuItems = []; kbdIdx = -1; UI.emit("menu-close"); }
  }
  UI.openMenu = function (id, x, y, anchor) {
    closeMenu(); hideTip();
    var tpl = doc.getElementById("menu-" + id); if (!tpl) { console.warn("[kit] no menu template", id); return; }
    menu = doc.createElement("div"); menu.className = "ui-menu"; menu.setAttribute("role", "menu"); menu.tabIndex = -1;
    menu.appendChild(tpl.content.cloneNode(true));
    menu.querySelectorAll(".mi").forEach(function (mi) {
      mi.setAttribute("role", "menuitem");
      if (mi.dataset.sc) { var s = doc.createElement("span"); s.className = "sc"; s.textContent = mi.dataset.sc; mi.appendChild(s); }
      mi.addEventListener("click", function () { var a = mi.dataset.action; closeMenu(); if (a) { UI.emit("action:" + a, anchor); UI.emit("action", { action: a, anchor: anchor }); } });
      mi.addEventListener("pointerenter", function () { setKbd(-1); });
    });
    menuItems = [].slice.call(menu.querySelectorAll('.mi:not([aria-disabled="true"])'));
    doc.body.appendChild(menu);
    var m = menu.getBoundingClientRect();
    if (x + m.width > innerWidth - 4) x = Math.max(4, x - m.width);
    if (y + m.height > innerHeight - 4) y = Math.max(4, innerHeight - m.height - 4);
    menu.style.left = x + "px"; menu.style.top = y + "px"; menu.focus();
    UI.emit("menu-open", id);
  };
  function setKbd(i) { menuItems.forEach(function (m) { m.classList.remove("kbd"); }); kbdIdx = i; if (i >= 0 && menuItems[i]) menuItems[i].classList.add("kbd"); }
  doc.addEventListener("contextmenu", function (e) {
    var el = e.target.closest && e.target.closest("[data-menu]");
    if (!el) { if (!e.target.closest("input,textarea")) e.preventDefault(); return; }   // native apps show no browser menu
    e.preventDefault();
    UI.openMenu(el.dataset.menu, e.clientX, e.clientY, el);
    el.setAttribute("data-menu-open", ""); menuAnchor = el;   // style [data-menu-open] like native (focus ring on row)
  });
  doc.addEventListener("pointerdown", function (e) { if (menu && !menu.contains(e.target)) closeMenu(); }, true);
  window.addEventListener("blur", closeMenu);
  window.addEventListener("resize", closeMenu);

  /* ---------- keyboard shortcuts ---------- */
  var shortcuts = [];
  function norm(combo) {
    return combo.toLowerCase().split("+").map(function (k) { return k === "mod" ? (UI.os === "mac" ? "meta" : "ctrl") : k === "cmd" ? "meta" : k === "option" ? "alt" : k; }).sort().join("+");
  }
  UI.shortcut = function (combo, fn, desc) { shortcuts.push({ k: norm(combo), fn: fn, desc: desc || "", combo: combo }); };
  UI.shortcuts = function () { return shortcuts.map(function (s) { return { combo: s.combo, desc: s.desc }; }); };
  doc.addEventListener("keydown", function (e) {
    if (menu) {
      if (e.key === "Escape") { closeMenu(); e.preventDefault(); return; }
      if (e.key === "ArrowDown") { setKbd((kbdIdx + 1) % menuItems.length); e.preventDefault(); return; }
      if (e.key === "ArrowUp") { setKbd((kbdIdx - 1 + menuItems.length) % menuItems.length); e.preventDefault(); return; }
      if (e.key === "Enter" && menuItems[kbdIdx]) { menuItems[kbdIdx].click(); e.preventDefault(); return; }
    }
    if (e.key === "Escape") { var open = doc.querySelector(".sheet.show"); if (open) { UI.closeSheet(open.id); return; } }
    var parts = [];
    if (e.metaKey) parts.push("meta"); if (e.ctrlKey) parts.push("ctrl"); if (e.altKey) parts.push("alt"); if (e.shiftKey) parts.push("shift");
    var key = e.key.length === 1 ? e.key.toLowerCase() : e.key.toLowerCase();
    if (["meta", "control", "alt", "shift"].indexOf(key) < 0) parts.push(key === " " ? "space" : key);
    var k = parts.sort().join("+");
    var typing = /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || e.target.isContentEditable;
    shortcuts.forEach(function (s) {
      if (s.k === k && (!typing || parts.length > 1)) { e.preventDefault(); s.fn(e); }
    });
  });

  /* ---------- gestures (pointer events: works with mouse and touch) ---------- */
  UI.gesture = function (el, h) {
    var sx, sy, st, lp, moved, pts = new Map(), startDist = 0, lastTap = 0;
    el.addEventListener("pointerdown", function (e) {
      pts.set(e.pointerId, e); sx = e.clientX; sy = e.clientY; st = Date.now(); moved = false;
      if (pts.size === 2) { var a = [].slice.call(pts.values()); startDist = Math.hypot(a[0].clientX - a[1].clientX, a[0].clientY - a[1].clientY); }
      if (h.longPress) lp = setTimeout(function () { if (!moved) { h.longPress(e); el.dispatchEvent(new CustomEvent("longpress", { detail: e })); } }, h.longPressMs || 500);
    });
    el.addEventListener("pointermove", function (e) {
      if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, e);
      if (Math.hypot(e.clientX - sx, e.clientY - sy) > 8) { moved = true; clearTimeout(lp); }
      if (pts.size === 2 && h.pinch) { var a = [].slice.call(pts.values()); h.pinch(Math.hypot(a[0].clientX - a[1].clientX, a[0].clientY - a[1].clientY) / startDist); }
      if (h.drag && pts.size === 1) h.drag({ dx: e.clientX - sx, dy: e.clientY - sy, e: e });
    });
    function up(e) {
      if (!pts.has(e.pointerId)) return; pts.delete(e.pointerId); clearTimeout(lp);
      var dx = e.clientX - sx, dy = e.clientY - sy, dt = Date.now() - st, ax = Math.abs(dx), ay = Math.abs(dy);
      if (h.dragEnd) h.dragEnd({ dx: dx, dy: dy, v: Math.max(ax, ay) / Math.max(dt, 1) });
      if (Math.max(ax, ay) > 40 && dt < 600) {
        if (ax > ay) (dx < 0 ? h.swipeLeft : h.swipeRight || function () {})(e);
        else (dy < 0 ? h.swipeUp : h.swipeDown || function () {})(e);
      } else if (!moved && dt < 300) {
        if (h.doubleTap && Date.now() - lastTap < 300) { h.doubleTap(e); lastTap = 0; } else { lastTap = Date.now(); h.tap && h.tap(e); }
      }
    }
    el.addEventListener("pointerup", up); el.addEventListener("pointercancel", up);
    // trackpad pinch on desktop arrives as ctrl+wheel
    if (h.pinch) el.addEventListener("wheel", function (e) { if (e.ctrlKey) { e.preventDefault(); h.pinch(1 - e.deltaY / 100); } }, { passive: false });
  };

  /* ---------- toast ---------- */
  UI.toast = function (text, o) {
    o = o || {};
    var box = doc.querySelector(".ui-toasts"); if (!box) { box = doc.createElement("div"); box.className = "ui-toasts"; doc.body.appendChild(box); }
    var t = doc.createElement("div"); t.className = "ui-toast " + (o.type || ""); t.textContent = text; box.appendChild(t);
    setTimeout(function () { t.classList.add("out"); setTimeout(function () { t.remove(); }, 250); }, o.ms || 2200);
  };

  /* ---------- sheet (mobile) ---------- */
  UI.openSheet = function (id) {
    var s = doc.getElementById(id); if (!s) return;
    var bd = doc.createElement("div"); bd.className = "sheet-backdrop"; bd.dataset.for = id; doc.body.appendChild(bd);
    bd.addEventListener("click", function () { UI.closeSheet(id); });
    requestAnimationFrame(function () { bd.classList.add("show"); s.classList.add("show"); });
    if (!s._g) {
      s._g = 1;
      UI.gesture(s, {
        drag: function (d) { if (d.dy > 0 && s.scrollTop <= 0) { s.style.transition = "none"; s.style.transform = "translateY(" + d.dy + "px)"; } },
        dragEnd: function (d) { s.style.transition = ""; s.style.transform = ""; if (d.dy > 120 || (d.dy > 30 && d.v > .6)) UI.closeSheet(id); },
      });
    }
  };
  UI.closeSheet = function (id) {
    var s = doc.getElementById(id), bd = doc.querySelector('.sheet-backdrop[data-for="' + id + '"]');
    if (s) s.classList.remove("show"); if (bd) { bd.classList.remove("show"); setTimeout(function () { bd.remove(); }, 300); }
  };

  /* ---------- pull to refresh ---------- */
  UI.pullToRefresh = function (scroller, fn) {
    var ind = doc.createElement("div"); ind.className = "ptr"; ind.innerHTML = '<div class="spinner"></div>'; scroller.prepend(ind);
    var pulling = false;
    UI.gesture(scroller, {
      drag: function (d) { if (scroller.scrollTop <= 0 && d.dy > 0) { pulling = true; ind.style.transition = "none"; ind.style.height = Math.min(70, d.dy / 2) + "px"; } },
      dragEnd: function (d) {
        ind.style.transition = "";
        if (pulling && d.dy > 110) { ind.style.height = "48px"; Promise.resolve(fn()).then(function () { setTimeout(function () { ind.style.height = "0"; }, 600); }); }
        else ind.style.height = "0";
        pulling = false;
      },
    });
  };

  /* ---------- swipe rows ---------- */
  function initSwipeRow(row) {
    var c = row.querySelector(".content"), acts = row.querySelector(".actions"); if (!c || !acts) return;
    var w = acts.getBoundingClientRect().width || 152, open = false;
    UI.gesture(c, {
      drag: function (d) { if (Math.abs(d.dx) > Math.abs(d.dy)) { c.style.transition = "none"; c.style.transform = "translateX(" + Math.min(0, Math.max(-w * 1.3, d.dx + (open ? -w : 0))) + "px)"; } },
      dragEnd: function (d) { c.style.transition = ""; open = d.dx + (open ? -w : 0) < -w / 2; c.style.transform = open ? "translateX(" + -w + "px)" : ""; },
      tap: function () { if (open) { open = false; c.style.transform = ""; } },
    });
  }

  /* ---------- ripple ---------- */
  doc.addEventListener("pointerdown", function (e) {
    var el = e.target.closest && e.target.closest(".ripple"); if (!el) return;
    var r = el.getBoundingClientRect(), s = Math.max(r.width, r.height), rp = doc.createElement("span");
    rp.className = "rp"; rp.style.width = rp.style.height = s + "px"; rp.style.left = e.clientX - r.left - s / 2 + "px"; rp.style.top = e.clientY - r.top - s / 2 + "px";
    if (getComputedStyle(el).position === "static") el.style.position = "relative";
    el.appendChild(rp); setTimeout(function () { rp.remove(); }, 500);
  });

  /* ---------- declarative click wiring ---------- */
  doc.addEventListener("click", function (e) {
    var t = e.target.closest ? e.target : e.target.parentElement; if (!t) return;
    var el;
    if ((el = t.closest("[data-go]"))) { UI.go(el.dataset.go); }
    if ((el = t.closest("[data-back]"))) { UI.back(); }
    if ((el = t.closest("[data-open]"))) { var d = doc.getElementById(el.dataset.open); if (d && d.showModal) d.showModal(); }
    if ((el = t.closest("[data-close]"))) { var dl = el.closest("dialog"); if (dl) dl.close(el.dataset.close || ""); var sh = el.closest(".sheet"); if (sh) UI.closeSheet(sh.id); }
    if ((el = t.closest("[data-sheet]"))) { UI.openSheet(el.dataset.sheet); }
    if ((el = t.closest("[data-toast]"))) { UI.toast(el.dataset.toast); }
    if ((el = t.closest("[data-menu-click]"))) { var r = el.getBoundingClientRect(); UI.openMenu(el.dataset.menuClick, r.left, r.bottom + 4, el); }
    if ((el = t.closest("[data-tab]"))) {
      var g = el.closest("[data-tabs]"); if (g) {
        g.querySelectorAll("[data-tab]").forEach(function (b) { b.setAttribute("aria-selected", b === el ? "true" : "false"); });
        var scope = g.closest("[data-screen]") || doc;
        scope.querySelectorAll("[data-panel]").forEach(function (p) { p.hidden = p.dataset.panel !== el.dataset.tab; });
      }
    }
    if ((el = t.closest("[data-select-group] > *"))) {   // single selection lists (sidebars)
      el.parentElement.querySelectorAll(":scope > *").forEach(function (x) { x.setAttribute("aria-selected", x === el ? "true" : "false"); });
    }
  });
  // dialogs: click on backdrop closes (like most native sheets) unless data-static
  doc.addEventListener("click", function (e) { if (e.target.tagName === "DIALOG" && !e.target.hasAttribute("data-static")) { var r = e.target.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) e.target.close(); } });

  /* ---------- boot ---------- */
  function boot() {
    applyScenario();
    doc.querySelectorAll(".swipe-row").forEach(initSwipeRow);
    var start = location.hash.slice(1) || (doc.querySelector("[data-screen][data-default]") || doc.querySelector("[data-screen]") || {}).dataset;
    if (typeof start === "object" && start) start = start.screen;
    if (start) UI.go(start, { replace: true });
    doc.querySelectorAll("[data-tabs]").forEach(function (g) { var s = g.querySelector('[data-tab][aria-selected="true"]') || g.querySelector("[data-tab]"); if (s) s.click(); });
    UI.emit("ready");
  }
  if (doc.readyState === "loading") doc.addEventListener("DOMContentLoaded", boot); else boot();
})();
