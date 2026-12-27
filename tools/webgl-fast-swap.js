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
})();
