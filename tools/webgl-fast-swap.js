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
  var gameGL = null;
  var uniformSlots;

  // Godot resolves many of these locations before a chapter loads. Two
  // handles for the same uniform in one program must share a slot. Keep
  // array uniforms and user shader parameters on the ordinary WebGL path.
  function trackUniformLocations(gl) {
    var scalar = /^(model_flags|instance_offset|positional_shadow_index|decal_count|decals[01]|batch_flags|specular_shininess_in|(omni|spot|directional)_light_(count|index))$/;
    var programs = new WeakMap();
    var slots = new WeakMap();
    var lookup = gl.getUniformLocation;
    var link = gl.linkProgram;
    gl.linkProgram = function (program) {
      programs.delete(program);
      return link.call(gl, program);
    };
    gl.getUniformLocation = function (program, name) {
      var loc = lookup.call(gl, program, name);
      var width = name === "uv_scale" ? 4 :
        name === "compressed_aabb_position" || name === "compressed_aabb_size" ? 3 : 0;
      if (loc && (width || scalar.test(name))) {
        var fields = programs.get(program);
        if (!fields) {
          fields = Object.create(null);
          programs.set(program, fields);
        }
        slots.set(loc, fields[name] || (fields[name] = { width: width }));
      }
      return loc;
    };
    return slots;
  }

  // Emscripten reuses the same WASM heap for successive draws. Compare
  // components at the supplied offset, never the identity of the array.
  function trackMeshVector(gl, slots, width) {
    var key = "uniform" + width + "f";
    var direct = gl[key];
    var upload = gl[key + "v"];
    var session = {};
    gl[key] = function (location) {
      var slot = slots.get(location);
      if (slot) slot.session = null;
      return direct.apply(gl, arguments);
    };
    gl[key + "v"] = function (location, data, offset, count) {
      var slot = slots.get(location);
      if (!slot || slot.width !== width || count !== width ||
          !(data instanceof Float32Array) || !Number.isInteger(offset) ||
          offset < 0 || offset + width > data.length) {
        if (slot) slot.session = null;
        return upload.apply(gl, arguments);
      }
      var x = data[offset], y = data[offset + 1], z = data[offset + 2];
      var w = width === 4 ? data[offset + 3] : 0;
      if (slot.session === session && Object.is(slot.x, x) && Object.is(slot.y, y) &&
          Object.is(slot.z, z) && Object.is(slot.w, w)) return;
      upload.call(gl, location, data, offset, count);
      slot.session = session;
      slot.x = x;
      slot.y = y;
      slot.z = z;
      slot.w = w;
    };
    return function () {
      gl[key] = direct;
      gl[key + "v"] = upload;
    };
  }

  // Godot 4.8 scales the 3D colour into the root viewport, then copies
  // depth there too. Chapter III only draws depth-independent canvas items
  // on top. Keep the earlier same-size scene depth copy for soft particles.
  function skipArchiveDepthUpscale(gl) {
    var bind = gl.bindFramebuffer;
    var drop = gl.deleteFramebuffer;
    var blit = gl.blitFramebuffer;
    var read = null, draw = null;
    gl.bindFramebuffer = function (target, buffer) {
      bind.call(gl, target, buffer);
      if (target === gl.FRAMEBUFFER || target === gl.READ_FRAMEBUFFER) read = buffer;
      if (target === gl.FRAMEBUFFER || target === gl.DRAW_FRAMEBUFFER) draw = buffer;
    };
    gl.deleteFramebuffer = function (buffer) {
      drop.call(gl, buffer);
      if (buffer === read) read = null;
      if (buffer === draw) draw = null;
    };
    gl.blitFramebuffer = function (x, y, w, h, dx, dy, dw, dh, mask, filter) {
      if (mask === gl.DEPTH_BUFFER_BIT && filter === gl.NEAREST &&
          read && draw && read !== draw && x === 0 && y === 0 && dx === 0 && dy === 0 &&
          w > 0 && h > 0 && w < dw && h < dh &&
          dw === gl.drawingBufferWidth && dh === gl.drawingBufferHeight &&
          Math.abs(w * dh - h * dw) <= Math.max(dw, dh)) return;
      return blit.apply(gl, arguments);
    };
    return function () {
      gl.bindFramebuffer = bind;
      gl.deleteFramebuffer = drop;
      gl.blitFramebuffer = blit;
    };
  }

  // The archive's WebGL renderer rebinds the same ink, noise, pose and
  // shadow textures for successive materials. Cache only the 2D binding
  // of each texture unit. Cube and array bindings are independent.
  var stopTracking = null;
  window.__rlArchiveBindings = function (enabled) {
    if (stopTracking) stopTracking();
    var gl = gameGL;
    if (!enabled || !gl || gl.isContextLost()) return;
    var activate = gl.activeTexture;
    var bind = gl.bindTexture;
    var drop = gl.deleteTexture;
    var scalar = gl.uniform1ui;
    var vector = gl.uniform1uiv;
    var slots = uniformSlots;
    var values = new WeakMap();
    var restoreBounds = trackMeshVector(gl, slots, 3);
    var restoreUV = trackMeshVector(gl, slots, 4);
    var restoreDepth = skipArchiveDepthUpscale(gl);
    gl.uniform1ui = function (location, value) {
      var slot = slots.get(location);
      if (slot && values.get(slot) === value) return;
      scalar.call(gl, location, value);
      if (slot) values.set(slot, value);
    };
    gl.uniform1uiv = function (location) {
      values.delete(slots.get(location));
      return vector.apply(gl, arguments);
    };
    var units = gl.getParameter(gl.MAX_COMBINED_TEXTURE_IMAGE_UNITS);
    var textures = new Array(units);
    var unit = -1; // Wait for Godot to select a unit explicitly.
    gl.activeTexture = function (value) {
      if (unit !== -1 && value === gl.TEXTURE0 + unit) return;
      activate.call(gl, value);
      var i = value - gl.TEXTURE0;
      unit = i >= 0 && i < units ? i : -1;
    };
    gl.bindTexture = function (target, texture) {
      if (target === gl.TEXTURE_2D && unit !== -1) {
        if (textures[unit] === texture && texture) return;
        bind.call(gl, target, texture);
        textures[unit] = texture;
      } else {
        bind.call(gl, target, texture);
        if (target === gl.TEXTURE_2D) textures.fill(undefined);
      }
    };
    gl.deleteTexture = function (texture) {
      drop.call(gl, texture);
      for (var i = 0; i < units; ++i) {
        if (textures[i] === texture) textures[i] = undefined;
      }
    };
    stopTracking = function () {
      restoreBounds();
      restoreUV();
      restoreDepth();
      gl.uniform1ui = scalar;
      gl.uniform1uiv = vector;
      gl.activeTexture = activate;
      gl.bindTexture = bind;
      gl.deleteTexture = drop;
      gl.canvas.removeEventListener("webglcontextlost", stopTracking);
      stopTracking = null;
    };
    gl.canvas.addEventListener("webglcontextlost", stopTracking);
  };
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
      // The WebGL 2 export renders 3D into Godot's own depth-equipped
      // framebuffers. Only the finished colour image goes to the canvas.
      if (type === "webgl2" && this.id === "canvas") overrides.depth = false;
      if (useDesync) {
        overrides.desynchronized = true;
      }
      attrs = Object.assign({}, attrs || {}, overrides);
    }
    var ctx = origGetContext.call(this, type, attrs);
    if (ctx && (type === "webgl2" || type === "webgl")) {
      // Godot checks the scissor flag before presenting each frame. Chromium's
      // general getParameter path can wait for the GPU. Ask for the same live
      // boolean directly, only on the game's own WebGL 2 context.
      if (type === "webgl2" && this.id === "canvas" && gameGL !== ctx) {
        if (stopTracking) stopTracking();
        gameGL = ctx;
        uniformSlots = trackUniformLocations(ctx);
        var getParameter = ctx.getParameter;
        ctx.getParameter = function (pname) {
          if (pname === this.SCISSOR_TEST && !this.isContextLost()) {
            return this.isEnabled(pname);
          }
          return getParameter.call(this, pname);
        };
      }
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
  var starts = [];
  var finishes = [];
  var lastTs = null;

  if (typeof window.requestAnimationFrame === "function") {
    var origRAF = window.requestAnimationFrame.bind(window);
    window.requestAnimationFrame = function (cb) {
      // No allocation or timing work on the normal game loop.
      if (!perfActive) return origRAF(cb);
      return origRAF(function (ts) {
        if (!perfActive) {
          return cb(ts);
        }
        var t0 = performance.now();
        // Callbacks for the same refresh share a timestamp.
        if (lastTs !== null && ts > lastTs) {
          rafs.push(ts - lastTs);
          if (rafs.length > 180) rafs.shift();
        }
        if (lastTs !== ts) {
          starts.push(Math.max(0, t0 - ts));
          finishes.push(0);
          if (starts.length > 180) {
            starts.shift();
            finishes.shift();
          }
        }
        lastTs = ts;
        var res = cb(ts);
        var t1 = performance.now();
        finishes[finishes.length - 1] = Math.max(0, t1 - ts);
        cbs.push(t1 - t0);
        if (cbs.length > 180) cbs.shift();
        return res;
      });
    };
  }

  function pct(sorted, percent) {
    if (!sorted.length) return 0;
    var rank = Math.ceil(sorted.length * percent / 100);
    return Math.round(sorted[rank - 1] * 10) / 10;
  }

  function updatePerfHud() {
    if (!perfActive || !perfEl) return;
    // A 16.7 ms median can hide a missed refresh every other frame.
    var elapsed = 0;
    for (var i = 0; i < rafs.length; i++) elapsed += rafs[i];
    var fps = elapsed > 0 ? Math.round(10000 * rafs.length / elapsed) / 10 : 0;
    var frames = rafs.slice().sort(function (a, b) { return a - b; });
    var callbacks = cbs.slice().sort(function (a, b) { return a - b; });
    var startTimes = starts.slice().sort(function (a, b) { return a - b; });
    var finishTimes = finishes.slice().sort(function (a, b) { return a - b; });
    var cv = document.getElementById("canvas") || mainCanvas;
    var sz = cv ? (cv.width + "x" + cv.height) : "?";
    var winSz = window.innerWidth + "x" + window.innerHeight;
    var dpr = Math.round((window.devicePixelRatio || 1) * 100) / 100;
    var coi = window.crossOriginIsolated ? 1 : 0;
    var r = window.__rlRenderer || rendererName || "unknown";
    perfEl.textContent =
      fps + " FPS | rAF p50=" + pct(frames, 50) + " p95=" + pct(frames, 95) +
      " p99=" + pct(frames, 99) + " max=" + pct(frames, 100) +
      " ms | cb p50=" + pct(callbacks, 50) + " p95=" + pct(callbacks, 95) + " ms\n" +
      "From rAF timestamp | start p95=" + pct(startTimes, 95) + " ms | finish p95=" +
      pct(finishTimes, 95) + " ms | gaps >25 ms=" + frames.filter(function (v) { return v > 25; }).length +
      "/" + frames.length + "\n" +
      "canvas=" + sz + " win=" + winSz + " DPR=" + dpr + " COI=" + coi + " | " + r;
  }

  function setPerfActive(on) {
    perfActive = !!on;
    if (perfActive) {
      rafs.length = 0;
      cbs.length = 0;
      starts.length = 0;
      finishes.length = 0;
      lastTs = null;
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
