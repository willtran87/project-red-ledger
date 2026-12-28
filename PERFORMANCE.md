# Red Ledger HD performance budget

Aim for smooth 60 FPS during play, including first shots, reinforcements, broken furniture and boss effects. The budget is a test of the work a frame takes. Players can still use faster displays.

**Chapter III Web status, 28 December 2026.** In three rendered runs, the updated build averaged 55.41 FPS. One frame exceeded 50 ms. The [combat budget](#combat-budget) remains open. The [Windows trace](#windows-trace) and the [WebGL submission changes](#submission-changes) explain what was measured. Each historical comparison uses its own control build.

## Frame times

| Metric | Target | How to use it |
|---|---:|---|
| Mean frame time and 95th percentile | ≤ 16.67 ms each | At least 95% of frames fit one 60 Hz interval, with sustained throughput near 60 FPS or better. |
| 99th percentile | ≤ 25 ms | Catch repeated slow frames that a good average hides. |
| Worst gameplay frame | ≤ 50 ms | Investigate even a single longer stall. Record the room, action and any pipeline creation. |
| Native GPU time | 14.5 ms in play, 9 ms in the empty-room survey | Existing `Game.WANT_MS` and `Game.EMPTY_MS` guide **Hold 60 frames**. Leave room for action. |
| Physics | Aim for ≤ 3 ms per 60 Hz tick at p95 | Profile busy fights, navigation and debris when this grows. Keep simulation timing stable. |

The first three rows are enforced by the native bot's `budget` mode. GPU and physics are profiling targets. CPU and GPU work can overlap, so adding those times will misstate the frame cost.

### Measure the same fight

Use Godot 4.8 from the project root. Replace `godot` with its executable path if needed. Import a fresh checkout once with `godot --headless --path . --import`.

```sh
godot --path . --resolution 1920x1080 res://test/bot.tscn -- ch=2 budget
```

- This measures the opening 30 seconds of Chapter III at normal speed, seed 1, Field Adjuster, default High graphics and Hold 60 enabled. It disables VSync and the FPS cap for this test only. Loading and paused menus are excluded. The timer uses wall-clock intervals between game loop callbacks. GPU timings may be unavailable.
- Use `ch=0` through `ch=4` individually. `frames=15` is a short check, in seconds. Require at least 300 samples, actual draws, exit code 0 and `FRAME_BUDGET OK`. For diagnosis use the existing `speed=1 free frames=30` mode without `budget`, optionally with `ab=draws` to isolate costs.
- Save the revision, hardware, OS, driver or browser, build type, resolution, quality, 3D scale, seed, route, frame statistics, draw calls and primitives. Compare three runs on a quiet machine, keeping cold and warm results separate. Investigate a repeatable 10% increase in frame time, draws, primitives, peak memory or load time even inside the limits. Retain outliers and explain any excluded runs.

### Release checks

- **Native** uses the existing M1 Max target at 3840×2160 output, High with Hold 60 on. Also try fixed detail and normal VSync to check pacing and image quality. The shipping presets exclude `test/`, so verify real play in the release app with a profiler or a test-enabled release build. Repeat the heaviest fights and the final boss. Opening captures alone miss them.
- **Web** targets desktop WebGL 2 at 1920×1080 output, Medium, Hold 60 off. Check a real release export in Chromium and Firefox on integrated as well as discrete graphics. Record the device and refresh rate. At 60 Hz look for smooth presentation, count missed refreshes and review stalls over 50 ms. Browser scheduling can quantize timings. Desktop Compatibility audits only test scene structure.
- **First use and endurance** need a cold launch, a cached launch, a late chapter download, a checkpoint reload and a one-hour session. Record time to title and control, peak RAM and GPU memory, frame pacing after the device warms up, and growth after returning to the title. Check slow or failed downloads, focus loss, pointer recapture and audio resume.

### Reading the browser overlay

Use the [local Web build](README.md#play) or the published game. Press the backquote key to toggle the overlay or open the page with `?perf=1`. Start a fresh sample after loading by toggling it off and back on. Allow 180 refresh intervals for a full window. Keep the tab in front and record the canvas size, browser window size, GPU and graphics preset.

| Counter | Interpretation |
|---|---|
| FPS and rAF | FPS uses elapsed time across the sampled animation intervals. The median can still read 16.7 ms when several refreshes were missed. Check p95, p99, maximum and the count over 25 ms. |
| cb | Time spent inside callbacks, including engine work and any waits during submission. |
| start and finish | The first callback entry and last return for a refresh, each relative to its animation timestamp. A late start leaves less time for the game. The two p95 values may come from different frames. |

The overlay cannot measure physical display time. Turn it off for budget captures. The release excludes the automated bot. A passing Pages build checks the export and scene limits, while frame pacing requires a rendered fight.

## Repeatable checks

```sh
godot --headless --path . res://test/check.tscn
node test/web_bindings.cjs
node test/web_pacing.cjs
godot --headless --path . res://test/interactions.tscn
godot --headless --path . --rendering-method forward_plus res://test/perf_audit.tscn -- assert
godot --headless --path . --rendering-method gl_compatibility res://test/perf_audit.tscn -- assert
godot --headless --path . res://test/leak.tscn -- rounds=3
python3 tools/export_web.py --godot /path/to/godot --audit --out dist
```

| Check | Limits and interpretation |
|---|---|
| Scene cost | [SCENE_LIMITS](test/perf_audit.gd) caps triangles, total surfaces and tree-visible surfaces at spawn for the title and each chapter. Limits allow about 15% above the larger measured count across the two renderers. These counts include off-camera geometry. Measure actual draw calls in the bot. |
| Lighting and geometry | Preserve indexed meshes, shared opaque shaders, room visibility, sleeping enemy culling, cached navigation and warm-up checks. Keep the Web shadow lamp caps of 0/2/3/4 and desktop Compatibility caps of 0/3/4/6 from Low through Ultra. |
| Retained memory | Run [leak](test/leak.gd) in the debug engine. After round two, average growth per full pass must stay below 4 MiB of tracked memory and 400 objects, with no increase in orphan count at the end. Also inspect peak memory in release builds. |
| Web size | [Audited export](tools/export_web.py) allows 160 MiB for the required startup files and 210 MiB for the entire output directory. These are file sizes before HTTP compression. Use a clean output folder. Keep later chapter assets in split packs. The Pages workflow runs the Compatibility audit and both size checks before deployment. |

## Shader budgets and checks

Keep shader work within the existing frame budget. The native 14.5 ms GPU target covers the whole view, including lighting, shadows, particles and overlays.

| Budget | Forward+ | Compatibility | Verification |
|---|---:|---:|---|
| Custom mesh shaders on the title screen | 2 | 3 | Scene audit |
| Custom mesh shaders per chapter at spawn | 7 | 5 | Scene audit |
| Texture calls on the most expensive ordinary opaque surface with ink | 6 | 5 | Review the active path in [surface.gdshaderinc](src/shaders/surface.gdshaderinc) |
| Extra full-screen passes or screen copies by default | 0 | 0 | Profile and justify any addition |

The first two ceilings use the highest counts measured across the title and five chapters. [The audit](test/perf_audit.gd) counts distinct `Shader` resources on mesh and multimesh surfaces before warm-up, including hidden geometry. Built-in materials, the HUD and particle draw passes fall outside this count. Texture calls are a source review threshold. Check actual GPU time before changing a limit.

### Authoring rules

- **Materials.** Reuse [Mats](src/world/mats.gd) and the shared surface include. Keep per-object variation in instance uniforms. Preserve the packed texture channels, color-space hints and vertex colors for wear, occlusion, grime and emission. Use the global `game_time` for effects that should freeze on pause.
- **Opaque surfaces.** Keep `ALPHA`, `discard` and screen or depth reads out of ordinary wall, actor and weapon paths. Use the cutout variant for grates. Switch ordinary debris to the dissolve material only while it fades. Preserve the native ember variant and Compatibility's shared opaque shader for walls, moving objects, weapons and unfaded embers. Only the batched Chapter III Web rigs use the opaque local variant with [pose data](src/enemies/web_pose.gd). It shares the surface include and uses three vertex texture reads for one rigid transform. Keep these reads out of scenery, weapons and the fragment stage.
- **Pixel cost.** Reuse noise samples and move work to vertices when interpolation preserves detail. Bound loops and overlapping transparent layers. For water, smoke, glass and the damage overlay, measure the largest screen coverage in a fight. Keep the existing Web fallbacks and check depth edges in both renderers.
- **First use.** Draw representative meshes with the real material, lighting, shadow and decal combinations behind the loading screen. Use [Warm](src/fx/warm.gd) for world effects and [the HUD](src/ui/hud.gd) for overlays. Keep warmed shaders referenced and remove temporary objects. Loading a shader file alone cannot verify that the GPU pipeline is ready.

### Evidence for a shader change

1. Run both scene audits. They also check material routing, reuse, the dissolve cache and whether fading one mesh leaves the shared material intact.
2. Repeat the affected fight with identical settings, first from a cold start and then with warm caches. Record load time, render scale, GPU p95 where available, frame percentiles and worst frame. Exercise the first shot, hit, debris fade and damage overlay. Check water and boss effects in chapters that use them.
3. The bot's `PIPELINES` summary reports increases in Godot's mesh, surface and draw compilation counters during measured play. Investigate increases that coincide with frames over 16.67 ms. Use the room and timestamp to reproduce them. A counter change alone cannot establish the cause of a stall. The 50 ms ceiling applies regardless of cause.
4. Compare motion at Low and the platform default. Check silhouettes, hazard timing, red cues, weapon clipping near walls, caption contrast, reduced flashes, flicker and shader errors. For Web, test the audited build in a browser with a fresh cache and again after reload.

## What to optimize first

1. **Hitches**. Check first use of each weapon, enemy, shader, sound and breakable. Prepare expensive assets behind the loading screen. Reuse effects and voices, expire debris, and free off-tree templates when a level closes.
2. **CPU**. Profile physics, AI and navigation separately. Stagger noncritical searches, reuse queries and cache references. Keep collision and active threats accurate even outside the camera view.
3. **GPU**. Inspect room visibility, shadow casters, overdraw, material variants and render scale. Batch static props per room. Rebuild visibility and navigation caches after layout changes with `godot --headless --path . -s res://tools/bake_world_cache.gd`, then check doors, secrets and routes.
4. **Player experience**. Reduce optional effects before compromising contrast, enemy silhouettes, aim feedback or UI clarity. Keep automatic resolution changes out of combat. Review gameplay in motion for flicker and stutter. Check controller response, HUD and caption readability, reduced flash and shake settings, and voice clarity during a fight. Use the [test list](README.md#tests) and record release evidence in [POLISH.md](POLISH.md).

## Local measurements on 27 December 2026

Godot 4.8 on Windows, working tree based on `cd67996`. Both headless scene audits passed. The Web export measured 152.22 MiB for startup and 195.99 MiB overall. The three-round leak test reported 0.1 MiB and five additional objects in the last round, with zero orphan nodes.

Chapter III, 30 seconds per run, seed 1, Field Adjuster, 1080p output, High, Hold 60 on, 0.919 render scale. These captures used the debug engine with Forward+, Vulkan, an RTX 3090, Xeon Gold 6148 CPUs and the dummy audio driver. A trace showed the debris fade shader loading during combat. After moving that load behind the loading screen, four of six remaining stalls occurred in the opening 0.2 seconds across three runs. The table shows the final three runs with HUD and damage overlay warm-up added too.

| Run | Mean ms | p95 ms | p99 ms | Worst ms | Frames over 50 ms | GPU p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 10.50 | 18.30 | 25.10 | 66.36 | 1 | 5.04 |
| 2 | 7.21 | 12.73 | 16.45 | 40.69 | 0 | 4.70 |
| 3 | 10.32 | 15.28 | 18.79 | 136.57 | 2 | 4.38 |

Only run 2 passed every frame limit. No opening stall exceeded 50 ms in these runs, but machine load and encounters varied, so the improvement cannot be attributed to HUD warm-up alone. Profile the `desk` fight at 7–10 seconds and `stacks` at 13 seconds on quiet release hardware. The three long frames there reported no new pipelines. The Mac and browser release checks remain open.

## Chapter III browser combat on 27 December 2026

**Result.** At the default Web quality, frames over 50 ms fell from 117 of 2,630 (4.45%) to 55 of 3,042 (1.81%). The median of the three p95 results fell from 50.0 to 39.0 ms. The pooled mean fell from 27.81 to 25.05 ms, including a long pause in the third run. **The 60 FPS budget still fails.** No WebGL shader compile or link calls occurred during these measured fights.

**Setup.** Godot 4.8 stable release Web template, Windows, two Xeon Gold 6148 CPUs, RTX 3090, in-app Chromium 159, WebGL 2 via ANGLE D3D11. Served locally. In separate test exports, include `test/`, boot [the bot](test/bot.gd) with `ch=2 budget frames=22 seed=1 diff=2 speed=1 quiet`, skip the click-to-resume gate for the bot and retain browser frame pacing. Override the bot's desktop graphics preset with Web Medium, Hold 60 off, 0.666 scale, fixed 1920 × 1080 canvas displayed at 1280 × 720. Run the opening route through reception toward the stacks once and reload twice. No forced cache clear. Enemy activity and host load varied.

Frame times below come from the bot. Callback time is the mean elapsed time inside the animation callback, including any waits. GPU timestamps were unavailable. Load is navigation to the beginning of bot control.

| Medium run | Mean ms | p95 ms | p99 ms | Worst ms | Over 50 ms | Callback ms | Load s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Before 1 | 26.09 | 45.8 | 57.0 | 92.3 | 26 | 24.48 | 17.6 |
| Before 2 | 30.21 | 51.8 | 69.2 | 99.8 | 46 | 29.63 | 15.9 |
| Before 3 | 27.38 | 50.0 | 65.4 | 111.4 | 45 | 26.20 | 16.6 |
| After 1 | 19.86 | 33.2 | 42.1 | 58.5 | 4 | 10.56 | 54.5 |
| After 2 | 22.13 | 39.0 | 50.9 | 149.8 | 12 | 12.23 | 17.0 |
| After 3 | 34.83 | 48.9 | 62.4 | 5953.2 | 39 | 12.35 | 17.9 |

One visible-tab pause occurred between animation callbacks in `desk`, about 17.4 seconds in. The adjacent callbacks took 9.3 and 8.4 ms. The cause remains unknown. A separate follow-up pair under heavier load measured p95 of 98.5 ms before and 41.6 ms after, with worst frames of 326.9 and 76.3 ms. The long pause did not repeat. A Low check at 0.515 scale gave mean 17.07, p95 23.8, p99 33.1 and worst 48.8 ms. It also missed the frame budget.

### What changed

- A separate instrumented trace measured 11.16 ms on average in the WebGL scissor-state query. [The Web helper](tools/webgl-fast-swap.js) reads the same live flag with `isEnabled` on the game canvas. The export versions the helper independently so returning players get the change. Across the three runs each way, mean callback duration fell from 26.66 to 11.65 ms with all fixes combined.
- A hound sliding against the reception counter cost 229.6 ms across two physics ticks in one frame. The player also stalled against the lift. [Web movement](src/world/level.gd) now uses fitted boxes for those props, including [the damaged counter](src/world/breakable.gd). Fine movement contact can differ at trim and corners. Shots, sight and navigation retain the detailed meshes. The [audit](test/perf_audit.gd) checks the lift opening, damage stages, new spawns and shot target.
- [Archive shelves](src/levels/ch3.gd) batch by carriage and material on Compatibility. Spawn surfaces fell from 1,336 to 1,252 and visible surfaces from 682 to 598, with 1,428,460 triangles and two visible shadow lights unchanged. Local wear patterns may shift. Motion checks covered the gun, silhouettes, debris, HUD, prompts and captions at Medium and Low.
- [Common combat samples and chapter voices](src/core/sfx.gd) now prepare behind the Web loading screen. This moves CPU and memory work earlier. The first measured load was much slower, but the cost attributable to audio alone is unknown. Retest with controlled caches and measure peak browser memory.

The separate shipping export passed the Compatibility and pack audits (1,447 entries, six packs, 152.23 MiB startup and 195.99 MiB total) and rendered the title locally. It excludes the test harness. Full interactive browser play, other browsers, integrated graphics and sustained performance remain open.

### Gameplay and lifecycle checks

The script check, both scene audits, flow, interactions, Chapter III breakables and native Chapter III bot passed. The native bot logged one Jolt job-limit warning. The first full leak check met its growth limits but warned about live resources on exit. After allowing the mixer to stop **after** the retention measurement, three rounds finished cleanly with 0.0 MiB growth, five additional objects and zero orphan nodes in the final round.

In an additional headless desktop GodotPhysics3D check with the Web collision path enabled, both normal-speed chapter runs reached all five checkpoints. At 6× speed, two runs stalled with low or exhausted ammo against officers in the reading room. Both 6× controls using the original collision meshes completed. The modified props are in the opening rooms. The impact of early route differences on the later fight remains unresolved. These checks do not measure browser frame rate.

## Chapter III browser follow-up

**The Web build still misses 60 FPS.** Four alternating pairs averaged 51.9 FPS before and 49.9 FPS after. The median of the per-run p95 values went from 33.2 to 32.25 ms and the corresponding p99 from 41.05 to 39.1 ms. The runs differed in enemy activity and draw count. There is no consistent end-to-end gain.

The baseline includes the earlier WebGL and collision work in this working tree based on `cd67996`. Both builds used Godot 4.8 release exports, Windows, dual Xeon Gold 6148, RTX 3090, in-app Chromium 159, ANGLE D3D11 WebGL 2 and a 60 Hz browser cadence. Each ran the same 22-second Chapter III opening route described above at Medium, 0.666 scale and 60 Hz physics. The 1920 × 1080 canvas was displayed at 1280 × 720. Hold 60 was off. No tab reported being hidden.

Frame times and mean browser callback duration are in milliseconds. Load is navigation to control in seconds with no forced cache clear. Draw counts include shadows.

| Run | Mean | p95 | p99 | Worst | Over 50 ms | Callback | Draws | M triangles | Load |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Before 1 | 18.38 | 30.7 | 38.1 | 51.9 | 1 | 9.14 | 785 | 1.27 | 48.8 |
| After 1 | 19.19 | 30.3 | 38.4 | 306.6 | 3 | 8.19 | 792 | 1.27 | 15.1 |
| Before 2 | 19.47 | 33.2 | 43.0 | 54.4 | 2 | 9.56 | 747 | 1.30 | 16.3 |
| After 2 | 22.12 | 38.9 | 46.8 | 65.3 | 2 | 10.76 | 903 | 1.44 | 16.0 |
| Before 3 | 19.29 | 33.2 | 40.5 | 54.9 | 1 | 9.17 | 761 | 1.30 | 16.3 |
| After 3 | 20.14 | 33.1 | 39.8 | 46.2 | 0 | 9.80 | 819 | 1.31 | 16.7 |
| Before 4 | 20.08 | 34.0 | 41.6 | 60.0 | 3 | 10.64 | 884 | 1.40 | 17.2 |
| After 4 | 18.98 | 31.4 | 37.8 | 45.9 | 0 | 9.13 | 816 | 1.24 | 16.1 |

Across all four pairs, mean game frame time rose from 19.29 to 20.04 ms. Frames over 50 ms fell from 7/4,589 to 5/4,457. Browser animation intervals over 25 ms rose from 15.0% to 18.5%. Callback duration includes waits and averaged 9.61 ms before and 9.42 ms after. The WebGL trace recorded zero combat shader compiles or program links in these runs.

Three screenshots were taken during After 1. All three long gaps occurred between animation callbacks. The largest browser gap was 300.1 ms, with adjacent callbacks of 7.0 and 10.8 ms. Capture interference is possible. Pair 4 was added to give three pairs without screenshots. In pairs 2–4 alone, the pooled mean went from 19.61 to 20.34 ms and worst frame from 60.0 to 65.3 ms. All four pairs count above.

### Combat costs

- In a separate stress test, two hits advanced the reception counter through its damage stages and four more broke shelves at three-second intervals. The slowest [prop batch update](src/world/prop_instancer.gd) took 28.0 ms before and 0.9 ms after. Web now updates just the hidden object's index range. The rest of the batch stays on the GPU. Hidden triangles have zero area but still use index space until a rebuild. Restoring a prop rebuilds its batch. The whole stress run remained slow, with p95 of 57.7 ms before and 54.6 ms after.
- In two instrumented combat runs, the peak [shot cost](src/player/arsenal.gd) fell from 19.8 to 12.7 ms. Positional audio accounted for 16.5 and 11.4 ms respectively in those frames. On Web, pellets in one shot share an [impact sound](src/core/sfx.gd) when they hit within one metre of an earlier audible hit of the same sound type. This can make close impacts sound less dense. Every pellet still gets its own spread, hit test, damage and effects. The random stream and pitch rolls are preserved.
- [Enemy separation](src/world/level.gd) now checks nearby grid cells in spawn order. Spawning, removal, restoring and crossing a cell boundary invalidate the lists. A new movement path that teleports enemies must also invalidate the grid. [Animation](src/enemies/rig.gd) sends one transform per changed bone. The [HUD](src/ui/hud.gd) reuses caption measurements.

These are separate diagnostic samples. Fewer milliseconds on a single action do not guarantee smoother presentation throughout a fight.

### Remaining work and checks

- A sampled WebGL timer trace of the earlier build reported a mean of 17.8 ms and p95 of 27.7 ms across 377 samples. The slowest stretches were in reception. The trace includes waits and instrumentation overhead. Isolate animation, shadow and world drawing on a repeatable camera path before attributing this time to a particular GPU pass.
- Rendering the original moving parts individually raised draw counts to 1,455 and 1,494 per frame in two experimental runs. A shared bone texture with a dedicated character shader produced 12 and 15 compile or link calls during combat, with worst frames of 919.4 and 450.5 ms. Neither experiment ships. The shader set, Web resolution, lighting, animation rates, effects and physics frequency remain unchanged in this pass.
- The optional browser display (`?perf=1` or backquote) now divides frame count by elapsed time over the last 180 distinct animation intervals. It includes p99 and worst interval. A 16.7 ms median alone can hide many skipped refreshes. Run `node test/web_pacing.cjs` for synthetic checks of the calculation. Use the rendered bot for budget decisions.
- Motion checks at Medium and Low covered the weapon, enemies, debris, glass, prompts and captions. The Low run at 0.515 scale measured 17.15 ms mean, 23.9 ms p95, 31.0 ms p99 and 40.7 ms worst. Low also missed the budget.
- The script check, Forward+ and Compatibility audits, Chapter III breakables, interactions, flow and leak check passed. The three-round leak check measured 0.4 MiB and 11 objects of growth per further round with zero orphan nodes at the end. The native bot now drops the level and drains audio after the test. The final 6× run completed all five checkpoints without the earlier shutdown warnings. These are functional checks.
- The final audited Web export verified 1,447 entries across six packs, 152.23 MiB at startup and 196.00 MiB total. All 16 release files matched the local `dist/` copy. The title rendered in Chromium at 1280 × 720 and the backquote toggle reset and resumed the statistics. The combat runs above used separate test exports with the performance overlay off.
- Remaining targets include a human playthrough with live audio, the later browser fights, Firefox, integrated graphics and a sustained session. Test loading and gameplay separately, with no screenshot capture during timed runs.

## Chapter III Web animation and frame pacing

### Investigating the earlier drop

The earlier 51.9 to 49.9 FPS change coincided with more drawing and more missed refreshes. Average draw counts across the four runs went from 794 to 833 per frame. Mean time inside the browser callback actually fell by 0.19 ms. The capture gaps affected one run. Pairs without screenshots also slowed down. The evidence does not isolate one earlier code change as the cause.

As a diagnostic, the previous combat paths and the current baseline each ran twice with 1,320 fixed simulation steps in the same browser. Their mean intervals were 20.09 and 20.31 ms. The baseline alone varied between 847 and 1,108 draws and between 18.54 and 22.09 ms. The seed and step count do not fix the exact fight. These measurements are separate from normal-speed gameplay.

### Isolating animation

Two alternating pairs used a 15-second camera sweep in reception with six walking enemies. The test kept the poses moving and suspended gameplay decisions. The weapon remained fixed in its loading pose in this test only. Both versions used Medium at the same 0.666 scale on a 1920 × 1080 canvas, with the same lights, shadows and animation cadence.

| Renderer | Mean ms | p95 by run, ms | p99 by run, ms | Worst ms | Browser intervals over 25 ms |
|---|---:|---:|---:|---:|---:|
| Skeleton3D | 18.36 | 28.3, 24.1 | 35.5, 30.0 | 47.8 | 174 / 1,796 |
| Shared pose texture | 16.72 | 17.6, 18.9 | 18.8, 21.2 | 30.6 | 6 / 1,796 |

The new path averaged 59.8 FPS in this diagnostic. Draw counts increased from 826 to 864 and reported triangles from 1.58 to 1.65 million. The timing gain came with all six enemies present. The mean and p95 still exceeded 16.67 ms.

[Rig](src/enemies/rig.gd) keeps the original rigid parts for gameplay, hit effects and death debris. Instead of running a separate skinning pass for each animated mesh surface, Web packs the final bone transforms from all physics ticks into one 60 KiB upload on frames with pose changes. Each vertex reads one joint transform. The texture holds 64 rigs of up to 20 joints. Excess rigs and larger models use Skeleton3D. Native rendering keeps the existing skeleton path.

[Warm](src/fx/warm.gd) covers the additional lighting permutations behind the loading screen, including when arriving from an earlier chapter. The Web path uses the fifth allowed mesh shader in Chapter III. The [Compatibility audit](test/perf_audit.gd) checks the shader limit, joint IDs, mesh attributes, materials, transforms, dissolve transitions and pose row cleanup. A development build with invalid joint arrays was stopped before timing and rebuilt. All results in the table use the corrected mesh data.

### Normal-speed combat

Three alternating pairs ran the opening Chapter III fight in separate Godot 4.8 Web release test builds on Windows, in-app Chromium 159, ANGLE D3D11, RTX 3090, dual Xeon Gold 6148. The canvas was 1920 × 1080 at 1280 × 720 CSS pixels, Medium at 0.666 scale, Hold 60 off. The bot started at the desk and headed toward the stacks with seed 1 and difficulty 2. Each 22-second run used live simulation at 60 Hz with no screenshots or frame stepping. The overlay was off.

| Pair | Renderer | FPS | Mean ms | p95 ms | p99 ms | Worst ms | Frames over 50 ms | Draws/frame |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Skeleton3D | 40.2 | 24.89 | 52.6 | 61.7 | 79.4 | 57 | 887 |
| 1 | Shared pose texture | 52.5 | 19.06 | 31.0 | 39.6 | 48.6 | 0 | 993 |
| 2 | Skeleton3D | 51.6 | 19.36 | 32.4 | 44.4 | 57.1 | 5 | 752 |
| 2 | Shared pose texture | 42.1 | 23.77 | 43.0 | 51.5 | 96.6 | 15 | 722 |
| 3 | Skeleton3D | 33.2 | 30.11 | 48.8 | 58.9 | 81.9 | 32 | 806 |
| 3 | Shared pose texture | 50.9 | 19.67 | 33.7 | 43.3 | 59.6 | 5 | 868 |

Across all frames the mean fell from 24.19 to 20.67 ms (41.3 to 48.4 FPS). Browser animation frame intervals over 25 ms fell from 34.5% to 21.3%. There were 94 frames over 50 ms before and 20 after. Pair 2 regressed and included the worst single frame in either build. The runs differ in workload, so the size of the combat gain is uncertain. Compare the two renderers within this set, separately from the earlier 49.9 FPS sample.

**Combat still fails the 60 FPS budget.** No shader compiles or program links were observed during the six combat windows. In the updated build, the browser callback took 14.0 ms on average and exceeded 16.67 ms before 73% of intervals over 25 ms. Callback duration includes any waits inside the renderer. This points to profiling simulation, draw submission and GPU waits separately during the first seconds of the fight. The isolated sweep alone cannot establish full gameplay performance.

### Glass and release checks

The three pairs above preceded a correction to the coverage drone. The Compatibility audit caught a glass surface that still used its rest position. The drone's glass, solid body and dissolve passes now read the same [joint transform](src/shaders/web_pose.gdshaderinc) and use the same instance uniform slot. Ordinary glass uses row zero and skips the lookup. The audit checks the transparent and solid materials independently and tilts the drone body in its pose comparison.

A final pair repeated the normal-speed test against the original baseline, with the same scene, seed, difficulty, Medium settings and canvas dimensions. The corrected version averaged **52.8 FPS**. This single comparison includes all animation changes. It cannot isolate the cost of the glass correction.

| Build | FPS | Mean ms | p95 ms | p99 ms | Worst ms | Frames over 50 ms | Browser intervals over 25 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original Skeleton3D | 38.8 | 25.78 | 50.2 | 61.7 | 74.7 | 49 / 951 | 371 / 949 |
| Final shared pose texture | 52.8 | 18.95 | 31.0 | 40.3 | 58.3 | 3 / 1,170 | 151 / 1,168 |

All four frame-time thresholds still failed. The updated run averaged 773 draws and 1.28 million triangles against 793 and 1.26 million in the control. Mean callback time fell from 16.04 to 12.23 ms. Neither fight compiled or linked shaders. Navigation to control took 79.2 and 50.9 seconds respectively, much longer than the earlier six runs at 16.2 to 23.9 seconds. Cache and host load were uncontrolled. Loading is excluded from the frame budget.

A separate instrumented Medium capture counted about 761 indexed draws, 2,903 `uniform1ui` calls, 1,569 `uniform3fv` calls and 1,829 texture bindings per frame. These counts include shadow passes. The instrumentation timed individual calls and the browser viewport changed mid-capture. Exclude this run from frame-rate comparisons. Use the counts to investigate redundant state changes and batching before changing visual quality.

- Script check passed for 100 files. Both Forward+ and Compatibility scene audits passed. The HUD test, Chapter III breakables, interactions and flow checks passed. The native 6× bot reached all five checkpoints. The three-round leak check ended with zero orphans, 0.0 MiB reported growth and eight more objects per additional round.
- Some standalone Web test builds logged a worker pool allocator error at process exit after the capture, including the final build and an earlier baseline. No such error occurred during the measured fights. Native clean-up checks do not rule out Web shutdown issues.
- Low and Medium browser motion checks covered enemy movement, shattering glass, lighting, hit effects, debris and captions. The staged audited Web export checked 1,450 entries across six packs, 152.23 MiB startup and 196.00 MiB total. All 16 files in the local `dist/` matched the audited build. The production title and live statistics rendered in Chromium at 1280 × 720.
- The benchmark used dedicated test exports with the bot, the production renderer and fixed canvas sizing. Remaining coverage includes a full browser playthrough with live input and audio, a sustained session, Firefox and integrated graphics.

## Chapter III WebGL draws and bindings

### Changes and limits

- The [Web helper](tools/webgl-fast-swap.js) tracks the current 2D texture separately for each unit on the game's own WebGL 2 canvas. It forwards the first bind, changes, unbinds and other texture targets. Deletion invalidates matching slots. Leaving the chapter or losing the context removes the wrappers. The cache depends on Godot making texture calls through the game context. Run `node test/web_bindings.cjs` when changing this path.
- [Shadow batching](src/world/web_shadow.gd) combines opaque triangles into one indexed shadow draw for a rigid object. It retains vertex positions, winding, normals for bias and the joint IDs for a moving rig. Repeated enemies share the packed mesh. Independent debris uses its own caster, packed during loading. During a dissolve the original surfaces cast the fading shadow. Mixed glass and opaque enemy meshes stay on the original path.
- Each room shell, sliding door leaf and moving shelf carriage is a separate group. Only co-moving opaque surfaces in the same coordinate space with the same layer mask and no distance limit can share a caster. Leave breakable, conditionally visible and independently moving parts out. The game still draws the original colour surfaces. The new casters take additional mesh memory and can have larger bounds than the individual surfaces. Low skips these casters. Quality, lighting, shadow resolution, animations, effects and physics settings are unchanged.

### WebGL call counts

The starting point was the previous Web animation build, including the drone glass fix, in the working tree based on `cd67996`. The same Windows machine used two Xeon Gold 6148 CPUs, RTX 3090 and in-app Chromium 159 with ANGLE D3D11. The test used Godot 4.8 stable Web release exports, a 1920 × 1080 canvas displayed at 1280 × 720 CSS pixels, 60 Hz, Medium at 0.666 scale, Hold 60 off, seed 1 and difficulty 2. The bot ran for 22 seconds from reception toward the stacks.

Separate diagnostic runs counted WebGL draws across all passes and texture binds reaching WebGL. The tracer counted a repeat when the same object was already bound to that unit and target. The shadow column includes depth passes for the shadow maps. These runs used different live fights, so draw counts also reflect variations in camera position and enemy activity. Exclude the instrumented runs from frame-time comparisons.

| Diagnostic | Draws/frame | Shadow draws/frame | Texture binds/frame | Repeated binds/frame |
|---|---:|---:|---:|---:|
| Starting build | 980 | 399 | 1,982 | 1,251 |
| Texture reuse | 925 | 368 | 733 | 14 |
| Plus enemy and debris shadows | 771 | 216 | 657 | 16 |
| Plus room, door and carriage shadows | 715 | 155 | 548 | 27 |

To isolate the change, a separate Medium test export replayed the same camera pan in reception with the stacks door open, six animated enemies, a fixed weapon pose and gameplay disabled. A test-only switch toggled both optimizations. Each pass recorded 899 intervals over 900 fixed steps. This measures call counts only.

| WebGL calls per frame | Before | After | Reduction |
|---|---:|---:|---:|
| All draws | 867.1 | 709.0 | 18% |
| Animated shadow draws | 150 | 26 | 83% |
| Texture binds | 1,980.8 | 552.1 | 72% |
| Repeated binds | 1,362.0 | 41.1 | 97% |

The colour pass kept the same rounded counts of 387 world and 168 posed draws per frame. Animated shadows submitted about 305,000 triangles per frame in both runs. Fixed shadows went from about 419,000 to 420,000 triangles as the larger groups changed culling. Neither run compiled or linked a WebGL shader during the sweep.

### Gameplay timing

These normal-speed runs had the performance overlay off, no screenshots, no fixed stepping and no per-call trace. Browser intervals and the bot's frame times use different clocks. FPS is 1,000 divided by the frame-weighted mean in milliseconds. The budget applies to every individual run.

An initial baseline took 24.48 ms per frame with a 734.1 ms outlier. The corresponding browser interval was 733.7 ms with adjacent callbacks of 26.3 and 23.6 ms. Its cause is unknown. The texture-only run averaged 19.02 ms with p95 of 30.9 ms, p99 of 41.9 ms and worst of 62.3 ms. These exploratory runs preceded the alternating comparisons.

Three alternating pairs compared the starting build to texture reuse plus enemy and debris shadow batching. Each updated run went first. The pooled mean fell from 21.38 to 18.68 ms (46.8 to 53.5 FPS). Browser gaps over 25 ms fell from 24.6% to 11.3%. The third pair regressed. Excluding the slow first pair gives 19.07 and 19.20 ms, respectively. Keep all three pairs and avoid attributing the full difference to the code.

| Build | Mean ms | p95 ms | p99 ms | Worst ms | Frames over 50 ms | Draws/frame |
|---|---:|---:|---:|---:|---:|---:|
| Enemy batches 1 | 17.72 | 27.6 | 34.9 | 63.5 | 3 | 742 |
| Starting build 1 | 27.61 | 45.8 | 56.5 | 172.1 | 20 | 782 |
| Enemy batches 2 | 17.80 | 27.8 | 37.2 | 54.6 | 1 | 689 |
| Starting build 2 | 19.72 | 32.4 | 42.0 | 52.5 | 2 | 905 |
| Enemy batches 3 | 20.82 | 35.2 | 43.7 | 98.6 | 5 | 730 |
| Starting build 3 | 18.46 | 30.2 | 39.2 | 47.1 | 0 | 754 |

The final comparison added fixed shadow groups. In order, the five runs were the final build, the starting build, the final build, the enemy-only shadow change with texture reuse, and the final build. No WebGL shader compiles or links occurred in the timed windows. GPU time was unavailable.

| Build | FPS | Mean ms | p95 ms | p99 ms | Worst ms | Frames over 50 ms | Draws/frame | M triangles/frame | Load s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Final 1 | 58.0 | 17.25 | 23.0 | 32.9 | 54.0 | 1 | 673 | 1.28 | 19.4 |
| Starting build | 57.3 | 17.46 | 23.8 | 38.3 | 55.8 | 4 | 752 | 1.33 | 16.9 |
| Final 2 | 58.3 | 17.14 | 23.3 | 35.5 | 51.3 | 1 | 675 | 1.29 | 17.9 |
| Enemy batches | 56.9 | 17.58 | 24.7 | 32.3 | 55.0 | 1 | 766 | 1.51 | 18.0 |
| Final 3 | 48.7 | 20.53 | 32.7 | 40.4 | 57.6 | 2 | 657 | 1.30 | 20.1 |

**The final build averaged 55.0 FPS and missed all four frame limits.** Across 3,642 frames, mean time was 18.18 ms, with four frames over 50 ms. The median run p95 was 23.3 ms and median run p99 was 35.5 ms. The browser recorded 313 intervals over 25 ms out of 3,636 (8.6%). The final runs averaged 669 draws, versus 815 in the earlier three starting runs and 752 in the interleaved starting run. The interleaved starting run was faster than the final average. Host load and live fights varied. The lower draw count was more consistent than the FPS gain.

The worst frames in the first two final runs occurred in reception at 4.7 and 4.8 seconds. The third had the fewest draws and the slowest pacing. It recorded 238 of the 313 long browser intervals, with the worst frame at 1.1 seconds. Average browser callback time increased from 9.82 and 9.69 ms in the first two runs to 14.22 ms in the third. About 53% of long intervals with a preceding sample followed a callback over 16.67 ms. The callback includes render waits. The engine reported physics times between 13.2 and 24.2 ms near the four longest stalls. These sampled monitors do not identify the exact work that blocked a frame.

### Verification

- The 101-file script check, Forward+ and Compatibility scene audits, Web pacing and binding tests, breakables and flow passed. The native invincible 6× bot finished Chapter III with all five checkpoints and one would-be death. The three-round leak check passed with zero orphans, 0.0 MiB growth and ten additional objects per further round.
- The interaction test passed its assertions but intermittently retained audio playback objects on exit. After using the bot's audio shutdown helper, all three verbose reruns passed cleanly. Separately, some standalone Web benchmarks, including the starting build, reported a worker pool allocator error at shutdown after capture. This remains unresolved.
- Low and Medium browser motion checks covered attacks, enemy movement, lighting, door and shelf visibility, debris, effects and captions. The staged Web audit passed for 1,452 entries in six packs, 152.24 MiB startup and 196.01 MiB total. All 16 local `dist/` files matched the audited export. The production title and live statistics loaded in Chromium at 1280 × 720. No deployment was performed.
- Combat timings came from dedicated bot exports. A full browser playthrough with live input and audio, sustained play, Firefox and integrated graphics remain untested.

## Chapter III CPU spikes and browser waits

### Profiling the opening fight

An initial Chromium run of the preceding build averaged 53.1 FPS, with a 61.2 ms worst frame. The browser's audio context was suspended in the unattended bot. It still constructed Web Audio nodes, but the audio clock stayed at zero. Treat that run and the earlier unattended results separately from the live-audio comparison below.

In a separate instrumented test build, timestamps at physics, idle, pre-draw and post-draw separated simulation from rendering. Timers around gameplay functions included their callees. Summing those timers would double-count work. Two slow shots spent 15.6 and 18.8 ms in positional and player sound calls combined. A first-use glass break took 5.3 ms. The HUD occasionally took over 20 ms to draw. First-use models also cost time during launcher fire, execution rewards and breakage. No monitored individual WebGL call crossed 0.75 ms in the two targeted slow-call traces. This leaves cumulative submission work, GPU execution, scheduling and presentation as possible sources of delay.

### Changes

- [Sound](src/core/sfx.gd) registers additional Chapter III effects in the existing sliced load step. Positional impact sounds use Godot's stream mixer and Effects bus. The next non-impact sound on that pooled player restores default playback. This keeps the same source, pitch, position and trigger, but the mixer can change latency and filtering. Other sounds retain browser sample playback. Settled fades no longer resend identical volumes.
- [Warm-up](src/fx/warm.gd) prepares the canister, possible ammunition drops and loose tabletop props. [Model storage](src/world/mats.gd) retains at most 64 off-tree instances, one per model and material variant, including copies previously discarded after inspecting breakable geometry. The tested chapter held 36. The first request takes the instance. Level exit frees unused ones. The [HUD](src/ui/hud.gd) draws changing digits and prompts offscreen during the existing loading frame.
- The [Web helper](tools/webgl-fast-swap.js) suppresses redundant texture-unit selections and repeated unsigned scalar writes for specific Godot model and lighting uniforms. Aliases share a slot within a program. Relinking, vector writes, context loss and chapter changes invalidate state. No change to shaders, lighting, resolution, pose cadence, physics or frame limits.
- A different crowd index and a temporary change to the exported engine's Web Audio mixers did not show a dependable speedup and were discarded.

### Diagnostic evidence

With a user gesture to activate the audio context before combat, the original instrumented run spent 34.4 ms in impact starts across 33 frames with impacts. A prototype using stream playback spent 1.4 ms across 43 such frames. The final instrumented build spent 1.2 ms across 53 frames with impacts and logged no cold model or effect starts. A level meter on the Godot audio worklet showed nonzero output in 1,030 of 1,200 samples. This verifies mixer output, without measuring speaker latency or perceived quality. The last diagnostic included a screenshot and was excluded from the timed comparison. The peak shot cost in those three traces was 10.1, 5.1 and 10.7 ms. The lower impact cost did not eliminate all shot spikes.

Separate WebGL traces of the preceding and updated code recorded 2,354 and 853 tracked scalar writes per frame respectively, or 3.29 and 1.02 per draw. Repeated writes for the tracked set went from 1,631 per frame to zero. Consecutive duplicate texture-unit selections fell from 177 per frame to zero. The two fights averaged 715 and 839 draws, so these counts describe submission overhead, not an FPS comparison.

### Live browser timing

Godot 4.8 stable Web release templates on Windows, two Xeon Gold 6148 CPUs, RTX 3090, in-app Chromium 159 via ANGLE D3D11, 60 Hz. The original build included the preceding Web shadow and texture changes. The bot ran Chapter III at normal speed for 22 seconds from reception toward the stacks, seed 1, difficulty 2, 1920 × 1080 canvas at 1280 × 720 CSS, Medium, 0.666 scale and Hold 60 off. Both exports used the same bot setup. No fixed stepping, screenshots, overlay, per-function timers or GPU queries during these captures. The browser logged frame intervals, callback durations, audio context state and shader compilation. The audio clock must advance throughout each measured run.

| Build | FPS | Mean ms | p95 ms | p99 ms | Worst ms | Over 50 ms | Draws/frame | Mean callback ms | Browser gaps over 25 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original 1 | 57.1 | 17.521 | 25.9 | 33.4 | 77.8 | 2 | 698 | 10.74 | 57 / 1,260 |
| Updated 1 | 55.7 | 17.953 | 28.4 | 36.0 | 70.3 | 2 | 678 | 10.39 | 90 / 1,232 |
| Original 2 | 58.5 | 17.098 | 23.0 | 29.3 | 46.0 | 0 | 650 | 8.91 | 31 / 1,286 |
| Updated 2 | 59.2 | 16.901 | 22.7 | 28.7 | 39.4 | 0 | 727 | 9.96 | 17 / 1,301 |
| Original 3 | 54.1 | 18.487 | 31.5 | 39.7 | 56.3 | 1 | 672 | 11.58 | 121 / 1,197 |
| Updated 3 | 54.3 | 18.428 | 30.0 | 40.6 | 61.7 | 2 | 686 | 11.93 | 114 / 1,204 |

**The updated build missed the 60 FPS budget.** The frame-weighted mean rose from 17.685 ms across 3,749 frames (56.55 FPS) to 17.740 ms across 3,743 (56.37 FPS). The median of the three p95 results rose from 25.9 to 28.4 ms and the median p99 from 33.4 to 36.0 ms. The worst frame fell from 77.8 to 70.3 ms, with three frames over 50 ms before and four after. All runs missed the mean, p95 and p99 limits. All six had advancing audio clocks, visible tabs and zero WebGL shader compiles or links during combat. Runs include the first launch and subsequent reloads without a forced cache clear. Fights differed even with the same seed, averaging 673 and 698 draws respectively.

Browser intervals over 25 ms rose from 5.58% to 5.91% and mean callback time from 10.38 to 10.74 ms. Of 219 such updated intervals with a recorded preceding callback, 145 followed more than 16.67 ms of callback work. The longest browser interval was 66.8 ms after a 13.2 ms callback. Browser refresh timestamps and bot frame times are separate measurements. Callback time includes any waits inside the engine.

In the separate instrumented updated run, 1,077 callbacks with one physics tick averaged 10.47 ms. The 120 with two ticks averaged 20.94 ms, including 12.32 ms from the first physics marker to idle and 6.05 ms from pre-draw to post-draw. Enemy physics accounted for 7.13 ms within the physics time. Of 130 callbacks over 16.67 ms, 95 ran two ticks. A delayed refresh can itself cause the extra tick. Preserve 60 Hz simulation and include those frames in the budget.

### Queued WebGL work

A separate diagnostic put one WebGL fence after each frame and polled the previous fences at the next callback with a zero timeout. Of 42 browser intervals over 25 ms after callbacks within 16.67 ms, 33 began the new callback with at least two outstanding fences. For intervals up to 25 ms the corresponding count was 259 of 1,145. The browser can delay reporting completion. This measures outstanding signals and cannot isolate GPU execution from scheduling or presentation.

Two more diagnostic runs alternated 16-frame blocks with and without a `gl.flush()` when the viewport expanded after shadow rendering. The second run reversed the order. Excluding transitions, long intervals went from 50 to 41 in the first and 51 to 60 in the second. Combined mean intervals were 18.202 ms without the flush and 18.210 ms with it. Neither the flush nor fence instrumentation ships.

### Verification and limits

- The 101-file script check, Compatibility and Forward+ scene audits, breakables, interactions, flow, audio mix, Web pacing and Web binding tests passed. The invincible native 6× Chapter III bot reached all five checkpoints with 67 of 68 kills and one would-be death. The native three-round leak test reported zero orphans, 0.4 MiB growth and 12 more objects per additional round.
- The bot, interaction and mix tests now allow 200 ms of real time for audio shutdown. Their native reruns ended cleanly. Both browser builds still logged a Godot `WorkerThreadPool` group allocator error on automated exit after all six timed captures.
- Checked Low and default Medium in motion in the browser during reception combat. Enemy movement, gunfire, lighting, glass transparency, breakage, debris, HUD text and captions remained visible. The staged production audit covered 1,452 entries in six packs, 152.24 MiB at startup and 196.01 MiB total. The local release loaded the title and live performance display in Chromium. The timed fights used test-enabled exports.
- Firefox, integrated graphics, sustained play, a full manual browser playthrough, speaker latency and subjective audio quality remain untested.

## Chapter III enemy movement and collision

### Where the time went

An instrumented 22-second Chromium run recorded 5,650 enemy calls to `move_and_slide()`. Of the 738.5 ms spent inside them, 611.3 ms went to calls reporting three contacts with the first on the stone geometry of reception or the stacks. The AI applied downward velocity every tick even when an enemy was already walking on a flat floor.

- [Enemy movement](src/enemies/enemy.gd) uses the existing 0.4 m floor snap on the Web in Chapter III for active, grounded walkers with a level floor normal and no upward velocity. It still runs the full capsule sweep each active tick. Sleeping, airborne, flying, leaping and sloped movement keep the previous vertical handling. Contact order can differ where a floor meets an obstacle. The capsule, masks, shot rays, steering, animation cadence and physics rate are unchanged.
- [Crowd separation](src/world/level.gd) maintains the existing grid incrementally across chapters. A normal crossing removes the actor from three lists and inserts it in three others in spawn order. Unchanged lists stay intact. Spawns and deaths update their nine lists. A different cell width, a change across the 12-enemy threshold, checkpoint restoration or an out-of-band roster edit can rebuild the index. [Falling props](src/world/crash.gd) notify the grid when they displace a survivor.

In a floor-snap-only prototype the average slide cost fell from 130.7 to 50.1 microseconds. In a separate profile with floor snap and incremental separation it was 45.1 microseconds across 5,564 calls. Per browser callback, p95 slide time fell from 2.5 to 0.6 ms, p95 separation from 0.8 to 0.5 ms and p95 total enemy movement from 4.5 to 1.7 ms. Movement includes the other two measures. These traces had different fights and additional timers. They preceded the final roster checks and are excluded from the frame budget results.

### Browser comparison

The setup matches the preceding live-audio test. Godot 4.8 Web release templates, Windows, dual Xeon Gold 6148, RTX 3090, Chromium 159 with ANGLE D3D11 at 60 Hz. Test-enabled exports used the same Chapter III opening route at normal speed for 22 seconds, seed 1, difficulty 2, 1920 × 1080 canvas at 1280 × 720 CSS, Web Medium, scale 0.666, Hold 60 off. Each capture started with a gesture to enable sound. No fixed stepping, performance overlay, per-function timers or screenshots during timing. No forced cache clear.

| Build | FPS | Mean ms | p95 ms | p99 ms | Worst ms | Over 50 ms | Draws/frame | Mean callback ms | Browser gaps over 25 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original 1 | 55.4 | 18.036 | 29.7 | 37.5 | 66.6 | 3 | 709 | 11.14 | 92 / 1,226 |
| Original 2 | 54.4 | 18.397 | 29.3 | 38.5 | 92.7 | 1 | 722 | 11.96 | 117 / 1,200 |
| Updated 1 | 58.3 | 17.153 | 23.0 | 29.4 | 34.0 | 0 | 678 | 8.71 | 37 / 1,280 |
| Original 3 | 59.4 | 16.830 | 21.3 | 27.3 | 81.1 | 2 | 586 | 8.82 | 8 / 1,311 |
| Updated 2 | 58.0 | 17.243 | 21.7 | 28.8 | 260.9 | 1 | 676 | 9.49 | 31 / 1,287 |
| Updated 3 | 57.3 | 17.437 | 24.4 | 33.6 | 40.0 | 0 | 761 | 10.42 | 58 / 1,259 |

**The 60 FPS budget still fails.** The frame-weighted mean fell from 17.729 ms over 3,743 frames (56.41 FPS) to 17.277 ms over 3,832 frames (57.88 FPS). The median run p95 fell from 29.3 to 23.0 ms and median p99 from 37.5 to 29.4 ms. All six runs missed the mean, p95 and p99 limits. Frames over 50 ms fell from six to one, but the worst frame was much longer. The fastest run was a control with fewer draws. The original averaged 670 draws versus 705 after. Host load and fight composition varied.

Browser intervals over 25 ms fell from 5.81% to 3.29%. The p95 callback fell from 19.0 ms to 15.2 ms. Among long intervals with a preceding callback, 139 of 214 originally followed callbacks over 16.67 ms, versus 37 of 123 after. The 260.9 ms frame came 13.5 seconds into reception with one enemy awake. Browser animation timestamps jumped by 250.1 ms after an 8.0 ms callback. The tab stayed visible, audio advanced and WebGL logged no shader compiles or links in any timed run. The capture cannot distinguish browser scheduling from a presentation or GPU delay.

For a closer look at crowded ticks, the separate profiles above had 98 original and 269 updated callbacks with exactly one physics tick and five or six non-sleeping enemies running a slide. Their mean slide times were 1.29 and 0.40 ms respectively. Mean enemy movement time fell from 2.15 to 1.24 ms. Draw counts in that subset averaged 922 and 715, so the subset cannot establish an end-to-end frame rate gain.

### Coverage

- The [scene audit](test/perf_audit.gd) compares every populated cell against a full scan after diagonal and axial crossings, a teleport and a return. It tests late spawns, negative coordinates, direct removals and deaths. A walking enemy takes one point of bullet damage, a ray just outside its radius misses, the counter blocks it, and it can jump. The Web test export ran these archive checks in Chromium with other actors held still and the actual Web movement setting enabled. It reported 904 checks and zero failures.
- The 101-file script check, Forward+ and Compatibility audits, breakables, flow, interaction, audio, JavaScript bindings and pacing tests passed. The native invincible 6× bot completed the chapter with all five checkpoints, 67 of 68 kills and no would-be deaths on the rerun. Initial native breakables and bot runs reported resources at exit. The breakables test now uses the existing audio shutdown helper. Both reruns exited cleanly. The three-round native leak test recorded zero orphans and growth of 0.0 MiB and five objects after round two.
- Separate visual runs in Chromium covered Low and Medium, including enemy silhouettes, smoke, glass breakage, debris, captions, weapon feedback and interaction cues. The first Low screenshot timed out and the repeat succeeded. No changes to resolution, materials, lighting, effects or the frame limits.
- The staged production audit verified 1,452 entries across six packs, 152.25 MiB at startup and 196.01 MiB total. The audited release opened at the title in Chromium. The timed bot and collision harness were excluded from the production export. The browser bot still logged the existing Godot `WorkerThreadPool` allocator error on automated exit after timing. Firefox, integrated GPUs, the later waves under human control and extended sessions remain untested.

## Chapter III browser scheduling and presentation

### Changes and safeguards

- With the performance overlay off, the [Web helper](tools/webgl-fast-swap.js) passes the original callback straight to the browser. With `?perf=1` or the backquote key, it also shows p95 start and finish offsets from the browser animation timestamp and counts refresh gaps over 25 ms. The first callback start and last finish count once per distinct timestamp. The offsets include any scheduling delay relative to that timestamp. They cannot tell when pixels reached the display.
- The game's WebGL 2 canvas now requests a color buffer without a separate default depth attachment. This applies across chapters. Godot 4.8 renders the scene into its own framebuffers with depth. In Chapter III only, skip the nearest depth-only upscale from a smaller proportional image into a full-size target, with two distinct non-default framebuffers bound. Preserve scene depth for effects, mixed and same-size copies, the color upscale and the final presentation. Framebuffer deletion, chapter exit and context loss invalidate tracking.
- Recheck this path on renderer upgrades, direct canvas drawing, new full-size viewports or any post-upscale depth consumer. The size and binding checks assume the existing render order. Do not skip the depth copy if a later pass needs it. Run `node test/web_bindings.cjs` and `node test/web_pacing.cjs` and confirm the actual render passes on Web. No changes to shaders, quality presets, resolution, effects, input, simulation, enemy updates, hit detection or frame limits.

### Live browser measurements

Working tree based on `cd67996` with the preceding optimizations. Godot 4.8 release Web templates, Windows, dual Xeon Gold 6148, RTX 3090, Chromium 159 in-app browser, ANGLE D3D11, 60 Hz. Test-enabled exports ran the same normal-speed opening fight from reception toward the stacks for 22 seconds with seed 1 and difficulty 2. Medium at 0.666 scale, 1920 × 1080 canvas, 1280 × 720 CSS, Hold 60 off. A gesture resumed audio each run. No fixed stepping, screenshots, overlay, GPU timing queries, parallel builds or forced cache clear during the comparison. All tabs stayed visible. Audio advanced throughout. Zero combat shader compiles or program links.

| Run in capture order | FPS | Mean ms | p95 ms | p99 ms | Worst ms | Over 50 ms | Draws/frame | Million triangles/frame | Browser gaps over 25 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original 1 | 57.57 | 17.369 | 27.0 | 33.5 | 44.8 | 0 | 674 | 1.31 | 52 / 1,265 |
| Original 2 | 51.03 | 19.596 | 32.6 | 39.9 | 43.9 | 0 | 773 | 1.37 | 187 / 1,126 |
| Original 3 | 59.72 | 16.744 | 18.9 | 25.0 | 36.6 | 0 | 640 | 1.38 | 6 / 1,311 |
| Updated 1 | 59.18 | 16.897 | 21.1 | 27.7 | 60.2 | 2 | 635 | 1.25 | 14 / 1,304 |
| Updated 2 | 57.10 | 17.514 | 25.5 | 33.4 | 88.4 | 1 | 654 | 1.29 | 59 / 1,260 |
| Updated 3 | 57.97 | 17.251 | 23.6 | 29.2 | 43.8 | 0 | 679 | 1.36 | 43 / 1,273 |
| Original 4 | 56.85 | 17.589 | 24.1 | 31.6 | 59.9 | 1 | 777 | 1.58 | 67 / 1,252 |
| Updated 4 | 56.54 | 17.687 | 27.2 | 35.5 | 48.6 | 0 | 709 | 1.40 | 72 / 1,245 |

**The 60 FPS budget still fails.** Frame-weighted mean improved from 17.765 ms over 4,962 frames (56.29 FPS) to 17.332 ms over 5,090 (57.70 FPS). Median run p95 went from 25.55 to 24.55 ms and median p99 from 32.55 to 31.30 ms. All updated runs missed the mean, p95 and p99 limits. Frames over 50 ms rose from one to three. The original had the fastest run and won the last pair. Average draws varied from 714 before to 669 after. Different combat loads and host variability limit how much of the improvement can be attributed to the changes. Updated runs 3 and 4 include the framebuffer deletion guard added after run 2.

### Accounting for the delays

Browser animation intervals over 25 ms fell from 312/4,954 (6.30%) to 188/5,082 (3.70%). Callback p95 went from 15.9 to 14.7 ms and mean from 9.30 to 9.26 ms, including any waits inside the callback. The browser sample excludes the start and teardown boundaries. For the subset with a recorded preceding callback, 82/308 gaps before and 47/184 after followed more than 16.67 ms inside that callback. Including time from the animation timestamp to callback entry, 297/308 before and 175/184 after finished beyond 16.67 ms. The offset includes browser dispatch and other work before the game gets control.

The worst updated frame hit 88.4 ms at the reception desk at 13.9 seconds with no awake enemies or new pipelines. The preceding callback took 6.6 ms and ended 7.0 ms after its timestamp. The browser then took 79.8 ms to enter the next callback. The other two stalls were 54.3 ms at the lift and 60.2 ms at reception. A compositor trace with GPU queue and display events would be needed to separate scheduling, queued GPU work and actual presentation.

Separate diagnostics, excluded from the table, sampled 198 GPU intervals around the scaled depth transfer. The mean was 1.35 ms, p95 3.47 ms and maximum 11.83 ms, including adjacent setup and possible queue delays. The final color copy averaged 0.02 ms. Those timings cannot establish savings. Alternating the depth copy on and off in 32-frame blocks, reversing order in a second run and excluding the first four frames per block gave 127/1,023 long intervals with the copy and 120/1,027 without. The direction reversed between runs. A desynchronized canvas trial averaged 46.04 FPS with 73 frames over 50 ms. It remains opt-in only.

### Verification

- Separate render captures traced draw targets and depth state on the original Medium build and the updated Medium and Low presets. The original issued 1,088 upscales in 1,088 frames. All 54,095 subsequent draws into that target had depth testing disabled. Updated Medium omitted 1,178 upscales in 1,178 frames while retaining 858 scene depth copies. Updated Low omitted 1,196 in 1,196 frames while retaining 1,165 scene depth copies. Each frame presented one 1920 × 1080 color copy with no direct draws to the canvas or depth-tested draws on the target after the upscale point. The first Low screenshot timed out. The repeat succeeded. Visual checks covered combat silhouettes, impacts, projectiles, broken glass, smoke, captions, the weapon and the reception phone prompt.
- Both JavaScript tests, the 101-file script check, Forward+ and Compatibility audits and Chapter III breakables passed. The native invincible bot finished at 6× with all five checkpoints, 67/68 kills and one would-be death. A separate test-enabled Chromium run completed all 904 archive checks, including bullet hits, near misses, cover and moving enemy collision updates.
- The audited release verified 1,452 entries across six packs, 152.25 MiB at startup and 196.02 MiB total. The production title scene and rolling performance overlay ran in Chromium. The combat harness and per-draw diagnostics are excluded from the release. Firefox, integrated graphics, full-length browser play and later waves under human control remain untested.
- The first collision harness quit immediately and reported two objects and one resource still in use. The same 904 checks passed again with the test suite's audio shutdown helper and those warnings did not recur. The existing Godot `WorkerThreadPool` allocator error still appeared on automated Web quit after both the original and updated runs. The native three-round Chapter III leak test ended with zero orphan nodes and growth of 0.0 MiB and one object after round two.

## Chapter III compositor and GPU queue

### Windows trace

On 28 December 2026, the test-enabled Godot 4.8 Web release ran in Chromium 159 on Windows at 60 Hz with ANGLE D3D11, an RTX 3090 and dual Xeon Gold 6148 CPUs. The bot played 22 seconds from reception toward the stacks at normal speed, seed 1 and difficulty 2. Medium used a 1920 × 1080 canvas displayed at 1280 × 720 CSS pixels, 0.666 render scale and Hold 60 off.

Windows Event Tracing recorded DxgKrnl Base events, DXGI Events and Dwm-Core frame information during combat. The test page added a WebGL fence at the end of each callback, polled outstanding signals at callback entry with zero timeout and capped outstanding probes at 16. Trace runs, screenshots and command counting are separate from budget results.

Match queue submit, DMA start and completion by context and sequence (events 178, 175 and 180). Compare the active browser GPU process's busiest DXGI swap chain (Present start, event 42) with desktop composition (Dwm-Core event 15). Align the page's performance time origin plus callback times with Windows event timestamps. For each pair of callback entries within the trace, take packets submitted between those entries and presentation intervals overlapping them. Exclude unpaired packets and the start boundary. A presentation interval can overlap multiple callbacks. The process is shared. These events measure submissions, scheduled work and presentation requests, with no direct observation of physical scanout or Chromium's internal task queues.

| Diagnostic | Original | Updated |
|---|---:|---:|
| Browser Present intervals over 25 ms | 47 | 41 |
| Desktop scheduling intervals over 25 ms | 1 | 4 |
| Matched packets | 39,560 | 42,720 |
| Submit to DMA start p95 | 2.60 ms | 2.90 ms |
| Submit to packet completion p95 | 2.92 ms | 3.24 ms |
| Browser animation gaps over 25 ms in the aligned sample | 53 / 1,216 | 21 / 1,255 |
| Of those gaps, prior callback finished over 16.67 ms from its animation timestamp | 52 | 19 |
| Of those gaps, at least one matched packet waited over 5 ms for DMA start | 6 | 0 |

The worst updated engine frame in this diagnostic took 60.9 ms. At about 9 seconds the prior callback lasted 8.9 ms and the next began 49.1 ms after it finished. The browser Present interval reached 60.6 ms. The longest overlapping desktop interval was 18.3 ms. There was a 38.5 ms gap in matched submissions, with at most 1.95 ms to completion for packets submitted in the interval. Two WebGL signals were still outstanding on the next callback. This points to a delay in browser delivery or submission. The data do not establish which browser task delayed that frame. The updated trace also had a 29.1 ms wait for an individual packet elsewhere, so the GPU queue can still back up.

### Submission changes

The [Web helper](tools/webgl-fast-swap.js) skips repeated Godot mesh bounds, UV scale and four more scalar fields used by decals and canvas batches during Chapter III. The same WASM memory may hold different data on the next draw. Compare individual components, including signed zero, within the same program, uniform and chapter session. Direct setters and unrecognized vector forms invalidate the snapshot. Keep world transforms, pose textures, light arrays, materials, shaders, scene depth and the simulation unchanged. No fences, GPU waits or frame skipping added to the game.

Ten separate sampled frames counted 22,589 requests and 10,853 forwarded calls for those seven fields, saving 1,173.6 calls per frame. A diagnostic switched a WebGL flush immediately after the final color copy on and off every 32 frames and reversed the order for a second run. Excluding the first four frames per block, 102/1,057 following intervals exceeded 25 ms normally and 105/1,036 with the flush (means 18.394 and 18.413 ms). Keep normal browser submission.

### Combat budget

Three runs each at normal speed with live audio, in capture order below. No ETW, fence polling, profiler overlay, per-call counters, screenshots or simultaneous builds during timing. No forced cache clears. The tab stayed visible and there were no combat shader compiles or links.

| Run | FPS | Mean ms | p95 ms | p99 ms | Worst ms | Over 50 ms | Draws/frame | Million triangles/frame | Browser gaps over 25 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original 1 | 59.13 | 16.911 | 21.3 | 27.3 | 41.1 | 0 | 821 | 1.48 | 19 / 1,299 |
| Original 2 | 55.17 | 18.127 | 27.8 | 35.5 | 54.3 | 2 | 828 | 1.65 | 101 / 1,216 |
| Updated 1 | 56.62 | 17.663 | 25.7 | 32.3 | 38.4 | 0 | 656 | 1.27 | 74 / 1,244 |
| Updated 2 | 57.82 | 17.296 | 24.0 | 31.0 | 51.5 | 1 | 696 | 1.35 | 46 / 1,272 |
| Original 3 | 49.80 | 20.082 | 36.8 | 46.1 | 83.4 | 6 | 740 | 1.41 | 199 / 1,121 |
| Updated 3 | 51.80 | 19.305 | 31.7 | 38.6 | 45.8 | 0 | 659 | 1.24 | 177 / 1,143 |

**Still below the 60 FPS target.** The frame-weighted mean changed from 18.295 ms (54.66 FPS over 3,642 frames) to 18.048 ms (55.41 FPS over 3,665). Median run p95 changed from 27.8 to 25.7 ms and p99 from 35.5 to 32.3 ms. Every run missed the mean, p95 and p99 limits. Frames over 50 ms fell from eight to one. The original peaked at 83.4 ms in reception with three awake enemies. The single updated stall took 51.5 ms at the lift at 0.1 seconds with zero awake enemies. No new pipelines accompanied either.

Browser intervals over 25 ms went from 8.77% to 8.12%. With a recorded prior callback, 165/316 such gaps originally and 50/295 after followed callbacks lasting over 16.67 ms. Including the offset from the browser timestamp, 285/295 updated gaps followed finishes beyond 16.67 ms. Late starts still matter. The first two runs each way averaged 57.15 and 57.22 FPS, with 4.77% long intervals in each. Most of the difference came from the last pair. Average draws also differed (798 versus 671) as the fights diverged. The measured drop in redundant writes is repeatable in the sampled frames. The six runs cannot establish a reliable FPS gain under varying desktop and combat loads.

### Checks

- `node test/web_bindings.cjs` covers reused and mutated heap data, offset changes, direct setters, program isolation, aliases, relinking, session changes and context loss. It and `node test/web_pacing.cjs` passed. The first temporary call counter tried to stringify a full matrix heap. The corrected counter sampled only bounded vectors. No instrumented runs enter the budget table.
- Compared the original fight with updated Medium and Low in motion, including weapon surfaces, enemy silhouettes, impacts, glass, smoke, debris, lighting, decals and captions. The first Low screenshot timed out. The replay succeeded. No quality changes, frame cap changes, simulation changes or collision changes.
- The Web collision harness passed 904 checks with live audio, including hits, misses and cover. The existing Godot `WorkerThreadPool` allocator message recurred at automated Web shutdown. The script check (101 files), both scene audits and breakables passed. The invincible native 6× bot completed all five checkpoints with 67/68 kills and two would-be deaths.
- Staged release audit verified 1,452 entries across six packs. Startup was 152.25 MiB and total size was 196.02 MiB. Production startup and the optional overlay were checked in Chromium. Firefox, integrated graphics, human play in later waves and long sessions remain untested.
