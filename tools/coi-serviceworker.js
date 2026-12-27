/* Cross-Origin Isolation Service Worker for GitHub Pages (header injection only, no asset caching). */
if (typeof window === "undefined") {
  self.addEventListener("install", () => self.skipWaiting());
  self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

  self.addEventListener("fetch", (event) => {
    const req = event.request;
    if (req.cache === "only-if-cached" && req.mode !== "same-origin") {
      return;
    }
    event.respondWith(
      fetch(req).then((response) => {
        if (response.status === 0) {
          return response;
        }
        const headers = new Headers(response.headers);
        headers.set("Cross-Origin-Embedder-Policy", "require-corp");
        headers.set("Cross-Origin-Opener-Policy", "same-origin");
        headers.set("Cross-Origin-Resource-Policy", "cross-origin");
        return new Response(response.body, {
          status: response.status,
          statusText: response.statusText,
          headers,
        });
      })
    );
  });
} else {
  (() => {
    if (window.crossOriginIsolated) {
      try {
        sessionStorage.removeItem("coiReloaded");
      } catch (_) {}
      return;
    }
    if (!window.isSecureContext || !("serviceWorker" in navigator)) {
      return;
    }
    const reloadOnce = () => {
      try {
        if (sessionStorage.getItem("coiReloaded")) {
          return;
        }
        sessionStorage.setItem("coiReloaded", "1");
      } catch (_) {}
      window.location.reload();
    };
    navigator.serviceWorker
      .register("./coi-serviceworker.js")
      .then((reg) => {
        if (reg.active) {
          reloadOnce();
          return;
        }
        const sw = reg.installing || reg.waiting;
        if (sw) {
          sw.addEventListener("statechange", () => {
            if (sw.state === "activated") {
              reloadOnce();
            }
          });
        }
      })
      .catch((err) => {
        console.warn("coi-serviceworker registration failed:", err);
      });
  })();
}
