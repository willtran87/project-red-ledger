// Run with node test/web_pacing.cjs. Synthetic timestamps check the HUD maths only.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const hud = { style: {} };
let tick, refresh, keydown, now = 0;
const window = {
  location: { search: "?perf=1" },
  requestAnimationFrame(fn) { tick = fn; return 42; },
  addEventListener(event, fn) { if (event === "keydown") keydown = fn; },
};
const script = path.join(__dirname, "../tools/webgl-fast-swap.js");
vm.runInNewContext(fs.readFileSync(script, "utf8"), {
  window, URLSearchParams, navigator: {}, HTMLCanvasElement: class {},
  document: {
    body: { appendChild() {} },
    createElement() { return hud; },
    getElementById() { return null; },
  },
  performance: { now() { return now; } },
  setInterval(fn) { refresh = fn; return 1; },
  clearInterval() {},
});

function frame(timestamp, lag = 0, duration = 0) {
  now = timestamp + lag;
  assert.equal(window.requestAnimationFrame(() => { now += duration; }), 42);
  tick(timestamp);
}

// 100 intervals in 1708 ms, including one extra callback on the same refresh.
frame(0);
for (let i = 1; i <= 95; i++) frame(i * 16);
frame(95 * 16);
for (let i = 1; i <= 4; i++) frame(95 * 16 + i * 32);
frame(1708);
refresh();
assert.match(hud.textContent, /^58\.5 FPS .*p50=16 p95=16 p99=32 max=60 ms/);
assert.match(hud.textContent, /gaps >25 ms=5\/100/);

// Old stalls expire after 180 intervals. Time with the overlay off is excluded.
for (let i = 1; i <= 180; i++) frame(1708 + i * 1000 / 60);
refresh();
assert.match(hud.textContent, /^60 FPS .*max=16\.7 ms/);
keydown({ code: "Backquote" });
const gameFrame = () => {};
assert.equal(window.requestAnimationFrame(gameFrame), 42);
assert.equal(tick, gameFrame);
tick(8000);
keydown({ code: "Backquote" });
frame(9000, 8, 7);
frame(9000, 15, 3);
frame(9020, 1, 10);
refresh();
assert.match(hud.textContent, /^50 FPS .*max=20 ms/);
assert.match(hud.textContent, /start p95=8 ms .*finish p95=18 ms .*gaps >25 ms=0\/1/);
console.log("Web pacing HUD OK");
