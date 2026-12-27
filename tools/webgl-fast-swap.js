/* Use zero-copy WebGL2 swapchain presentation and high-performance GPU selection. */
(function () {
  const origGetContext = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (type, attrs) {
    if (type === "webgl2" || type === "webgl") {
      attrs = Object.assign({}, attrs || {}, {
        preserveDrawingBuffer: false,
        powerPreference: "high-performance",
      });
    }
    return origGetContext.call(this, type, attrs);
  };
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
