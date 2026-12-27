/* Use zero-copy WebGL2 swapchain presentation, high-performance GPU selection,
   stale COI cleanup, CacheStorage pack caching, and software-WebGL detection. */
(function () {
  var origGetContext = HTMLCanvasElement.prototype.getContext;
  var mainCanvas = null;
  var rendererName = "";
  var swBannerShown = false;
  var SW_RE = /swiftshader|llvmpipe|software|basic render driver|mesa offscreen|apple software/i;
  var perfActive = false;
  var useDesync = false;
  var usePdb = false;
  try {
    var qs = new URLSearchParams(window.location.search);
    perfActive = qs.get("perf") === "1";
    useDesync = qs.get("desync") === "1";
    usePdb = qs.get("pdb") === "1";
  } catch (e) {}

  function showSoftwareBanner(name) {
    if (swBannerShown) return;
    swBannerShown = true;
    var render = function () {
      if (!document.body || document.getElementById("rl-sw-warn")) return;
      var bar = document.createElement("div");
      bar.id = "rl-sw-warn";
      bar.style.cssText =
        "position:fixed;top:0;left:0;right:0;z-index:100000;background:#7f1d1d;color:#fff;" +
        "font:13px/1.4 system-ui,-apple-system,sans-serif;padding:8px 36px 8px 12px;" +
        "box-shadow:0 2px 8px rgba(0,0,0,0.5);";
      bar.textContent =
        "Hardware acceleration is off (WebGL is running on CPU: " + name + "). " +
        'Enable "Use graphics acceleration when available" in Chrome Settings → System and relaunch Chrome.';
      var close = document.createElement("button");
      close.textContent = "×";
      close.style.cssText =
        "position:absolute;top:4px;right:8px;background:none;border:0;color:#fff;" +
        "font-size:18px;cursor:pointer;line-height:1;";
      close.onclick = function () { bar.remove(); };
      bar.appendChild(close);
      document.body.appendChild(bar);
    };
    if (document.body) render();
    else window.addEventListener("DOMContentLoaded", render);
  }

  HTMLCanvasElement.prototype.getContext = function (type, attrs) {
    if (type === "webgl2" || type === "webgl") {
      var overrides = {
        preserveDrawingBuffer: usePdb,
        powerPreference: "high-performance",
      };
      if (useDesync) {
        overrides.desynchronized = true;
      }
      attrs = Object.assign({}, attrs || {}, overrides);
    }
    var ctx = origGetContext.call(this, type, attrs);
    if (ctx && (type === "webgl2" || type === "webgl")) {
      if (this.id === "canvas" || !mainCanvas) {
        mainCanvas = this;
      }
      if (!rendererName) {
        try {
          var dbg = ctx.getExtension("WEBGL_debug_renderer_info");
          rendererName = dbg
            ? String(ctx.getParameter(dbg.UNMASKED_RENDERER_WEBGL) || "")
            : String(ctx.getParameter(ctx.RENDERER) || "");
        } catch (e) {
          try { rendererName = String(ctx.getParameter(ctx.RENDERER) || ""); } catch (e2) {}
        }
        window.__rlRenderer = rendererName;
        if (rendererName && SW_RE.test(rendererName)) {
          showSoftwareBanner(rendererName);
        }
      }
    }
    return ctx;
  };

  /* Chrome-safe diagnostic overlay: ?perf=1 or Backquote (`) toggle, plus F3 preventDefault. */
  var perfEl = null;
  var perfTimer = null;
  var rafs = [];
  var cbs = [];
  var lastTs = 0;

  if (typeof window.requestAnimationFrame === "function") {
    var origRAF = window.requestAnimationFrame.bind(window);
    window.requestAnimationFrame = function (cb) {
      return origRAF(function (ts) {
        if (!perfActive) {
          return cb(ts);
        }
        if (lastTs) {
          rafs.push(ts - lastTs);
          if (rafs.length > 180) rafs.shift();
        }
        lastTs = ts;
        var t0 = performance.now();
        var res = cb(ts);
        cbs.push(performance.now() - t0);
        if (cbs.length > 180) cbs.shift();
        return res;
      });
    };
  }

  function pct(arr, p) {
    if (!arr.length) return 0;
    var s = arr.slice().sort(function (a, b) { return a - b; });
    return Math.round(s[Math.min(s.length - 1, Math.floor(s.length * p))] * 10) / 10;
  }

  function updatePerfHud() {
    if (!perfActive || !perfEl) return;
    var p50 = pct(rafs, 0.5);
    var p95 = pct(rafs, 0.95);
    var c50 = pct(cbs, 0.5);
    var c95 = pct(cbs, 0.95);
    var fps = p50 > 0 ? Math.round((1000 / p50) * 10) / 10 : 0;
    var cv = document.getElementById("canvas") || mainCanvas;
    var sz = cv ? (cv.width + "x" + cv.height) : "?";
    var winSz = window.innerWidth + "x" + window.innerHeight;
    var dpr = Math.round((window.devicePixelRatio || 1) * 100) / 100;
    var coi = window.crossOriginIsolated ? 1 : 0;
    var r = window.__rlRenderer || rendererName || "unknown";
    perfEl.textContent =
      fps + " FPS | rAF p50=" + p50 + " p95=" + p95 + " ms | cb p50=" + c50 + " p95=" + c95 + " ms\n" +
      "canvas=" + sz + " win=" + winSz + " DPR=" + dpr + " COI=" + coi + " | " + r;
  }

  function setPerfActive(on) {
    perfActive = !!on;
    if (perfActive) {
      rafs.length = 0;
      cbs.length = 0;
      lastTs = 0;
      var mount = function () {
        if (!perfActive || !document.body) return;
        if (!perfEl) {
          perfEl = document.createElement("pre");
          perfEl.id = "rl-perf-hud";
          perfEl.style.cssText =
            "position:fixed;top:6px;left:6px;z-index:99999;background:rgba(0,0,0,0.82);" +
            "color:#8dff8d;font:12px/1.35 monospace;padding:6px 8px;margin:0;" +
            "pointer-events:none;white-space:pre;border:1px solid rgba(141,255,141,0.35);" +
            "contain:layout style paint;will-change:contents;";
          document.body.appendChild(perfEl);
        }
        perfEl.style.display = "block";
        updatePerfHud();
        if (!perfTimer) perfTimer = setInterval(updatePerfHud, 400);
      };
      if (document.body) mount();
      else window.addEventListener("DOMContentLoaded", mount);
    } else {
      if (perfEl) perfEl.style.display = "none";
      if (perfTimer) {
        clearInterval(perfTimer);
        perfTimer = null;
      }
    }
  }

  if (perfActive) {
    setPerfActive(true);
  }

  window.addEventListener("keydown", function (e) {
    if (e.code === "F3") {
      e.preventDefault();
      return;
    }
    if (e.code === "Backquote" && !e.ctrlKey && !e.altKey && !e.metaKey) {
      var tag = (e.target && e.target.tagName) ? e.target.tagName.toUpperCase() : "";
      if (tag === "INPUT" || tag === "TEXTAREA" || (e.target && e.target.isContentEditable)) return;
      setPerfActive(!perfActive);
    }
  }, true);

  if (navigator.serviceWorker && navigator.serviceWorker.getRegistrations) {
    navigator.serviceWorker.getRegistrations().then(function (regs) {
      var jobs = [];
      for (var i = 0; i < regs.length; i++) {
        var r = regs[i];
        var url = (r.active && r.active.scriptURL) || (r.waiting && r.waiting.scriptURL) || (r.installing && r.installing.scriptURL) || "";
        if (url.indexOf("coi-serviceworker") !== -1) {
          jobs.push(r.unregister());
        }
      }
      if (jobs.length && window.crossOriginIsolated) {
        Promise.all(jobs).then(function () {
          try {
            if (!sessionStorage.getItem("__rl_coi_cleaned")) {
              sessionStorage.setItem("__rl_coi_cleaned", "1");
              window.location.reload();
            }
          } catch (e) {}
        }).catch(function () {});
      }
    }).catch(function () {});
  }

  if (typeof window.fetch === "function" && window.caches && typeof window.caches.open === "function") {
    var origFetch = window.fetch.bind(window);
    var cleanedOlder = false;
    window.fetch = function (input, init) {
      var ver = window.__RL_CACHE_VER;
      if (!ver || typeof ver !== "string") {
        return origFetch(input, init);
      }
      var method = "GET";
      var reqUrl = "";
      var parsed = null;
      try {
        method = ((init && init.method) || (input && input.method) || "GET").toUpperCase();
        reqUrl = typeof input === "string" ? input : (input && input.url) || String(input);
        parsed = new URL(reqUrl, window.location.href);
      } catch (e) {
        return origFetch(input, init);
      }
      if (method !== "GET" || parsed.origin !== window.location.origin || !/\.(pck|wasm)$/i.test(parsed.pathname)) {
        return origFetch(input, init);
      }
      var cacheKey = parsed.href;
      var cacheName = "red-ledger-" + ver;
      return window.caches.open(cacheName).then(function (cache) {
        return cache.match(cacheKey).then(function (hit) {
          if (hit) {
            return hit;
          }
          return origFetch(input, init).then(function (resp) {
            if (resp && resp.ok && resp.status === 200) {
              try {
                var clone = resp.clone();
                cache.put(cacheKey, clone).catch(function () {});
              } catch (e) {}
              if (!cleanedOlder && typeof window.caches.keys === "function") {
                cleanedOlder = true;
                try {
                  window.caches.keys().then(function (keys) {
                    for (var i = 0; i < keys.length; i++) {
                      if (keys[i].indexOf("red-ledger-") === 0 && keys[i] !== cacheName) {
                        window.caches.delete(keys[i]).catch(function () {});
                      }
                    }
                  }).catch(function () {});
                } catch (e) {}
              }
            }
            return resp;
          });
        });
      }).catch(function () {
        return origFetch(input, init);
      });
    };
  }
})();
