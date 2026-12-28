# Red Ledger HD development rules

Read [PERFORMANCE.md](PERFORMANCE.md) before changing gameplay, levels, rendering, audio, assets or exports. Keep [DESIGN.md](DESIGN.md) and [POLISH.md](POLISH.md) as the design and release references.

- Target 60 FPS. In a rendered `budget` run, keep mean and p95 frame times at or below 16.67 ms, p99 at or below 25 ms and every frame at or below 50 ms.
- Keep 60 Hz physics, input response, enemy timing, hit detection, readable threats, interaction cues, captions and save compatibility across quality levels.
- Measure the affected scene before and after a change using the same settings. Fix the measured bottleneck first. Avoid lowering default quality or increasing a budget to make a test pass.
- Reuse the existing room culling, mesh batching, effect and audio pools, and loading-time warm-up. Bound new recurring work. Keep asset loads, shader compilation and expensive scene searches out of combat.
- Run the script check and the relevant gameplay tests. For scene or rendering changes run both scene audits and a rendered capture of the affected fight. For lifecycle changes run the leak test. For Web changes use the staged audited export and check a browser.
- Report the environment, results, missed budgets and untested targets. Headless runs cannot establish frame rate. Pair visual changes with a comparison in motion and check low and default quality. Only mark an item in `POLISH.md` complete with named evidence.
- When a budget needs to change, document the measured cost, player benefit and trade-off. Update the check and its documentation together.

## Shaders

- Follow the [shader budgets and checks](PERFORMANCE.md#shader-budgets-and-checks). Reuse `Mats.get_mat()` and the shared surface include. Use instance uniforms for individual hits, glow, fades and power. Keep gameplay animation on `game_time` so it follows pause.
- Keep ordinary walls, actors and weapons opaque. Isolate cutouts, dissolves and blended effects. Profile added texture reads, overdraw and full-screen passes on both Forward+ and Compatibility.
- Draw new first-use variants under the loading screen in `Warm` or the HUD warm-up. Verify the first use in a rendered fight with cold and warm caches. Protect cues, weapon projection, captions and reduced-flash settings at Low and default quality.
