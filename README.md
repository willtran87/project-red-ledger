# Red Ledger HD

A first-person shooter about an insurance company that never pays. You are an adjuster on the night shift. The claims have started adjusting back.

Five chapters, six weapons, nine kinds of staff, and one claim you closed in four minutes.

A ground-up remake of [Red Ledger](https://github.com/willtran87/red-ledger). None of the original's code or art is used.

## Screenshots

![Red Ledger HD title screen](docs/screenshots/title.jpg)

| Recoveries — Stagger & Deny | Executive Hall — Toner Cannon |
| :---: | :---: |
| ![First-person combat in Recoveries](docs/screenshots/recoveries_combat.jpg) | ![Executive Hall firefight with the Toner Cannon](docs/screenshots/executive_hall.jpg) |

## Play

Play in the browser at **[willtran87.github.io/project-red-ledger](https://willtran87.github.io/project-red-ledger/)**. Use a desktop browser with hardware-accelerated WebGL 2 and a mouse and keyboard. The Web version starts on Medium with **Hold 60 frames** off.

To build locally, install Godot 4.8 and its matching Web export templates. Run these commands from the project root, then open [the local build](http://127.0.0.1:8000/).

```bash
python3 tools/export_web.py --godot /path/to/godot --audit --out dist
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

For the native Mac app, open `build/Red Ledger HD.app`. It needs nothing else installed. `build/` is not in git, so after a fresh clone, make it first (below).

To run from source instead, install [Godot 4.8](https://godotengine.org/download):

```bash
/Applications/Godot.app/Contents/MacOS/Godot --path .
```

The first start takes longer while shaders compile.

### Building the Mac app

Needs Godot 4.8 and its [export templates](https://godotengine.org/download/archive/4.8-stable/) (only `macos.zip` and `version.txt` are used, in `~/Library/Application Support/Godot/export_templates/4.8.stable/`).

```bash
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --export-release macOS
```

The app is for Apple silicon and macOS 13 or later. It is signed for local use only: on someone else's Mac, macOS will block it until it is signed and notarized with an Apple Developer account. The first import on a new checkout takes several minutes, because each texture is made in two formats.

| | Keyboard and mouse | Controller |
|---|---|---|
| Move, look | W A S D, mouse | Sticks |
| Fire, second use | Left, right click | RT, LT |
| **Stamp** | F or middle click | R3 |
| Dash | Shift | B |
| Jump | Space | A |
| Use, answer, read | E | X |
| Weapons | 1 to 6, wheel, Q for last | RB, LB, Y |
| Map | Tab | Back |

Every control can be changed, for keyboard, mouse and controller, under **Controls** on the title page or in the pause menu.

**Three things worth knowing**

- When you are hit, the loss is *pending* for a few seconds. Hurt something and you win it back.
- A badly hurt enemy buckles. Stamp it DENIED for health. If you are short of ammunition, it gives that up too.
- You have two dashes. A dash through an attack takes most of the sting out of it.

## Settings worth knowing

**Hold 60 frames** looks into every room while a chapter loads, times the heaviest, and draws the picture at a lower resolution if that would really help. It only changes while the game is paused or loading, because changing it stalls for a moment. Turn it off for a fixed resolution. Captions are on by default.

## For developers

`DESIGN.md` explains the story, rules and art direction. It spoils everything.

Follow the [project rules](AGENTS.md) and [performance budgets](PERFORMANCE.md) when changing the game. Pushes to `main` run the [Pages workflow](.github/workflows/pages.yml), which checks scripts, Compatibility scenes, pack integrity and download sizes before deployment.

**Chapter III still misses the 60 FPS browser target.** See the [combat results and GPU trace](PERFORMANCE.md#chapter-iii-compositor-and-gpu-queue) for the measured frame times and remaining stalls. To inspect a fight, press the backquote key or load the page with `?perf=1`. The [timing guide](PERFORMANCE.md#reading-the-browser-overlay) explains the counters.

| | |
|---|---|
| `src/levels` | One script per chapter: rooms, props, fights, story |
| `src/world` | What chapters are built from: rooms, doors, lamps, moving things, navigation |
| `src/enemies`, `src/player`, `src/combat` | Who fights, and how |
| `src/shaders` | Surfaces, ink, water, skyline, effects |
| `src/story` | Every line and every document, as JSON |
| `art` | Python and Blender scripts that generate all the models, textures and sound |

### Tests

```bash
godot --headless --path . res://test/check.tscn
node test/web_bindings.cjs
node test/web_pacing.cjs
```

```bash
# A bot plays a chapter (0 to 4) at eight times speed, reloading at its second checkpoint
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . res://test/bot.tscn -- ch=2 speed=8 reload=2 limit=1500 patience=420
```

```bash
# Can everything be walked to?
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . res://test/bot.tscn -- ch=2 reach
```

```bash
# Can every secret be found and entered?
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . res://test/bot.tscn -- ch=2 speed=8 secrets=1 limit=1500
```

The rest are run the same way, as `res://test/NAME.tscn`. Each prints what is wrong and ends in `ok` if nothing is.

| | |
|---|---|
| `flow` | Title to epilogue, pressing the game's own buttons |
| `pages` | Every menu page with the keyboard alone, the mouse alone, and at five screen sizes |
| `pad` | Menus, rebinding and every action with a controller alone |
| `save` | Saving, loading, and five kinds of damaged file |
| `leak` | Loads and drops every chapter three times and looks for anything piling up |
| `perf_audit` | With `-- assert`, checks scene budgets, lighting, shaders, culling and caches in the title and all five chapters |
| `breaks` | Breaks everything in chapter `ch=N`, walks round what is left, saves and loads it |
| `meeting` | The boardroom doors in chapter 4, from every place you could be standing when they shut |
| `interactions` | Checks the washroom sign, claim delivery, checkpoint restoration and documents on reading tables |
| `wreck` | Photographs places in `ch=N` before, during and after, into `shots=DIR`, and times it (window needed) |
| `mix` | Loudness of voices, effects and music in the running game |
| `screen` | Window shapes and full screen (needs a window, so leave out `--headless`) |
| `tour`, `parade`, `menus` | Photograph every room, enemy and menu page into `shots=DIR` (window needed) |

```bash
# Measure Chapter III in a rendered window. The chapter index starts at zero.
/Applications/Godot.app/Contents/MacOS/Godot --path . --resolution 3840x2160 res://test/bot.tscn -- ch=2 budget
```

```bash
# Surfaces that face the wrong way, which show up in the game as holes
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P test/inside_out.py -- weapons enemies props pickups
```

`POLISH.md` lists what "finished" means here, what has been proved, and what only a person can judge.

The bot tops itself up when it is nearly dead and counts how often that happened, so a finished run shows that a chapter can be completed, not that it is easy.

## Credits

Models, textures, music, sound and voices are generated by the scripts in `art`. Hands and figures start from the [MakeHuman](http://www.makehumancommunity.org) base mesh (CC0). Type is set in Inter and DejaVu Sans Mono, copied from Blender; their licences are in `assets/fonts`.
