// Run with node test/web_bindings.cjs. Compare the bindings seen by the
// game after each operation, including when two units share one texture.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

class Canvas extends EventTarget {
  constructor(id) {
    super();
    this.id = id;
    this.gl = {
      canvas: this, TEXTURE0: 33984, TEXTURE_2D: 3553,
      READ_FRAMEBUFFER: 36008, DRAW_FRAMEBUFFER: 36009, FRAMEBUFFER: 36160,
      DEPTH_BUFFER_BIT: 256, NEAREST: 9728, drawingBufferWidth: 1920, drawingBufferHeight: 1080,
      copies: [], bindFramebuffer() {}, deleteFramebuffer() {},
      blitFramebuffer(...args) { this.copies.push(args); },
      MAX_COMBINED_TEXTURE_IMAGE_UNITS: 35661,
      isContextLost() { return false; },
      getExtension() { return null; },
      getParameter(key) { return key === this.MAX_COMBINED_TEXTURE_IMAGE_UNITS ? 16 : "test"; },
      activations: 0, writes: 0,
      activeTexture(unit) { this.activations++; this.unit = unit - this.TEXTURE0; },
      linkProgram(program) { program.uniforms = {}; },
      getUniformLocation(program, name) { return { program, name }; },
      uniform1ui(loc, value) {
        this.writes++;
        if (loc) loc.program.uniforms[loc.name] = value;
      },
      uniform1uiv(loc, values) { loc.program.uniforms[loc.name] = values[0]; },
      vectors: [],
      uniform3f(loc, ...xyz) { this.vectors.push(xyz); },
      uniform4f(loc, ...xyzw) { this.vectors.push(xyzw); },
      uniform3fv(loc, data, offset = 0, count = data.length) {
        this.vectors.push(Array.from(data.slice(offset, offset + count)));
      },
      uniform4fv(loc, data, offset = 0, count = data.length) {
        this.vectors.push(Array.from(data.slice(offset, offset + count)));
      },
      unit: 0, bindings: new Map(), calls: 0,
      bindTexture(target, tex) {
        this.calls++;
        this.bindings.set(this.unit + ":" + target, tex);
      },
      deleteTexture(tex) {
        for (const [k, value] of this.bindings) if (value === tex) this.bindings.delete(k);
      },
    };
  }
  getContext(type, attrs) { this.gl.options = attrs; return this.gl; }
}

const window = { location: { search: "" }, addEventListener() {} };
vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../tools/webgl-fast-swap.js"), "utf8"), {
  window, HTMLCanvasElement: Canvas, navigator: {}, document: {}, URLSearchParams, Float32Array,
});
const gl = new Canvas("canvas").getContext("webgl2");
const other = new Canvas("aux").getContext("webgl2");
const original = gl.bindTexture;
const originalUniform = gl.uniform1ui;
const originalBounds = gl.uniform3fv;
const originalUV = gl.uniform4fv;
const originalBlit = gl.blitFramebuffer;
const originalFramebuffer = gl.bindFramebuffer;
const originalDelete = gl.deleteFramebuffer;
assert.equal(gl.options.depth, false);
assert.equal(gl.options.desynchronized, undefined);
assert.equal(other.options.depth, undefined);
assert.equal(new Canvas("canvas").getContext("webgl", { depth: true }).options.depth, true);
const program = { uniforms: {} }, second = { uniforms: {} };
const flags = gl.getUniformLocation(program, "model_flags");
const alias = gl.getUniformLocation(program, "model_flags");
const otherFlags = gl.getUniformLocation(second, "model_flags");
const size = gl.getUniformLocation(program, "compressed_aabb_size");
const sizeAlias = gl.getUniformLocation(program, "compressed_aabb_size");
const otherSize = gl.getUniformLocation(second, "compressed_aabb_size");
const uv = gl.getUniformLocation(program, "uv_scale");
const position = gl.getUniformLocation(program, "compressed_aabb_position");
const userParam = gl.getUniformLocation(program, "custom_bounds");
const enable = window.__rlArchiveBindings;
const a = {}, b = {}, cube = {};
const bind = t => gl.bindTexture(gl.TEXTURE_2D, t);
enable(true);
const heap = new Float32Array([80, 0, 2, 3, 4, 0, 2, 3, 4]);
gl.uniform3fv(size, heap, 1, 3);
gl.uniform3fv(sizeAlias, heap, 5, 3);
gl.uniform3fv(otherSize, heap, 5, 3);
gl.uniform3fv(position, heap, 5, 3);
assert.equal(gl.vectors.length, 3);
heap[1] = -0;
gl.uniform3fv(size, heap, 1, 3);
assert.deepEqual(gl.vectors.at(-1), [-0, 2, 3]);
heap[1] = 8;
gl.uniform3fv(size, heap, 1, 3);
assert.deepEqual(gl.vectors.at(-1), [8, 2, 3]);
gl.uniform3f(sizeAlias, 1, 1, 1);
gl.uniform3fv(size, heap, 1, 3);
gl.uniform3fv(sizeAlias, new Float32Array([2, 2, 2]));
gl.uniform3fv(size, heap, 1, 3);
gl.uniform3fv(userParam, heap, 1, 3);
gl.uniform3fv(userParam, heap, 1, 3);
assert.equal(gl.vectors.length, 11);
gl.uniform4fv(uv, heap, 5, 4);
gl.uniform4fv(uv, heap, 5, 4);
heap[8] = 9;
gl.uniform4fv(uv, heap, 5, 4);
assert.equal(gl.vectors.length, 13);
assert.deepEqual(gl.vectors.at(-1), [0, 2, 3, 9]);
const upscale = [0, 0, 1278, 719, 0, 0, 1920, 1080, 256, 9728];
const source = {}, hud = {};
gl.blitFramebuffer(...upscale); // unknown targets
gl.bindFramebuffer(gl.FRAMEBUFFER, source);
gl.blitFramebuffer(...upscale); // same target
gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, hud);
gl.blitFramebuffer(...upscale);
assert.equal(gl.copies.length, 2);
for (const copy of [
  [0, 0, 1278, 719, 0, 0, 1278, 719, 256, 9728], // scene effects
  [0, 0, 1920, 1080, 0, 0, 1920, 1080, 16384, 9728], // final colour
  [0, 0, 1278, 719, 0, 0, 1920, 1080, 16640, 9728], // colour and depth
  [0, 0, 1278, 719, 0, 0, 1600, 900, 256, 9728], // another target size
  [0, 0, 256, 256, 0, 0, 1920, 1080, 256, 9728], // different aspect
  [1, 0, 1278, 719, 0, 0, 1920, 1080, 256, 9728], // subregion
]) {
  gl.blitFramebuffer(...copy);
  assert.deepEqual(gl.copies.at(-1), copy);
}
gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
gl.blitFramebuffer(...upscale);
assert.equal(gl.copies.length, 9);
gl.bindFramebuffer(gl.READ_FRAMEBUFFER, source);
gl.deleteFramebuffer(hud);
gl.blitFramebuffer(...upscale);
gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, {});
gl.deleteFramebuffer(source);
gl.blitFramebuffer(...upscale);
assert.equal(gl.copies.length, 11);
gl.uniform1ui(flags, 0);
gl.uniform1ui(flags, 0);
gl.uniform1ui(otherFlags, 0);
assert.equal(gl.writes, 2);
gl.uniform1ui(alias, 3);
gl.uniform1ui(flags, 0);
assert.equal(program.uniforms.model_flags, 0);
gl.uniform1uiv(alias, new Uint32Array([1]));
gl.uniform1ui(flags, 0);
assert.equal(program.uniforms.model_flags, 0);
gl.linkProgram(program);
gl.uniform3fv(gl.getUniformLocation(program, "compressed_aabb_size"), heap, 1, 3);
assert.equal(gl.vectors.length, 14);
const fresh = gl.getUniformLocation(program, "model_flags");
gl.uniform1ui(fresh, 0);
assert.equal(program.uniforms.model_flags, 0);
const custom = gl.getUniformLocation(program, "other");
gl.uniform1ui(custom, 1);
gl.uniform1ui(custom, 1);
assert.equal(gl.writes, 8);
for (const name of ["decals0", "decals1", "batch_flags", "specular_shininess_in"]) {
  const loc = gl.getUniformLocation(program, name);
  const previous = gl.writes;
  gl.uniform1ui(loc, 2);
  gl.uniform1ui(loc, 2);
  gl.uniform1ui(loc, 4);
  assert.equal(gl.writes, previous + 2);
  assert.equal(program.uniforms[name], 4);
}
bind(a);
bind(a);
assert.equal(gl.calls, 2); // Existing active unit unknown on entry.
gl.activeTexture(gl.TEXTURE0);
gl.activeTexture(gl.TEXTURE0);
assert.equal(gl.activations, 1);
bind(a);
bind(a);
gl.activeTexture(gl.TEXTURE0 + 1);
bind(a);
gl.bindTexture(34067, cube);
bind(a);
gl.activeTexture(gl.TEXTURE0);
bind(a);
assert.equal(gl.calls, 5);
assert.equal(gl.bindings.get("1:34067"), cube);
bind(null);
bind(b);
bind(b);
assert.equal(gl.calls, 7);
assert.equal(gl.bindings.get("0:3553"), b);
assert.equal(gl.bindings.get("1:3553"), a);
gl.deleteTexture(b);
assert.equal(gl.bindings.has("0:3553"), false);
bind(a);
assert.equal(gl.calls, 8);
other.bindTexture(3553, a);
other.bindTexture(3553, a);
assert.equal(other.calls, 2);
enable(false);
assert.equal(gl.uniform3fv, originalBounds);
assert.equal(gl.uniform4fv, originalUV);
assert.equal(gl.deleteFramebuffer, originalDelete);
assert.equal(gl.bindTexture, original);
assert.equal(gl.blitFramebuffer, originalBlit);
assert.equal(gl.bindFramebuffer, originalFramebuffer);
assert.equal(gl.uniform1ui, originalUniform);
gl.uniform1ui(fresh, 2);
bind(b);
enable(true);
enable(true);
gl.uniform3fv(otherSize, heap, 5, 3);
assert.equal(gl.vectors.length, 15);
gl.uniform1ui(fresh, 0);
assert.equal(program.uniforms.model_flags, 0);
gl.activeTexture(gl.TEXTURE0);
bind(a);
assert.equal(gl.bindings.get("0:3553"), a);
gl.canvas.dispatchEvent(new Event("webglcontextlost"));
assert.equal(gl.uniform3fv, originalBounds);
assert.equal(gl.uniform4fv, originalUV);
assert.equal(gl.deleteFramebuffer, originalDelete);
assert.equal(gl.blitFramebuffer, originalBlit);
assert.equal(gl.bindFramebuffer, originalFramebuffer);
assert.equal(gl.bindTexture, original);
assert.equal(gl.uniform1ui, originalUniform);
enable(false);
enable(true);
gl.uniform3fv(otherSize, heap, 5, 3);
assert.equal(gl.vectors.length, 16);
enable(false);
console.log("Chapter III texture, uniform and framebuffer checks passed");
