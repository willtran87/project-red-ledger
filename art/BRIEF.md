# Making things for Red Ledger HD

Read `DESIGN.md` for the world. This page is the working agreement for anyone making assets.

## The look

Catastrophe modernism. Late-century corporate and industrial equipment, solid and over-engineered, invaded by paper, black toner, red wax and brass. Chunky proportions, strong silhouettes, real construction: panels have seams, panels are held on with bolts, moving things have hinges, cables go somewhere. Colours: charcoal, paper white, steel. Red is the accent and always means something. Brass appears the closer you get to the machine. No real brands, no umbrella shapes. The company mark is three stacked roof chevrons over a square (see `icon.svg`).

Quality bar: it has to hold up at arm's length on a 4K screen. That means layered forms (big shape, secondary panels, small hardware), bevels on everything, and variety of material on every object. A plain box with a texture is not finished. Nor is noise for its own sake: leave calm areas next to busy ones.

The original game's sprites are the design reference for enemies, weapons and props:
`/Users/wtran/Projects/project-red-ledger/assets/public_runtime/{enemies,bosses,weapons,props,pickups}` (read only, never write there).

## Tools

- `art/kit.py`: the modelling kit. Read all of it first. `art/props_office.py` shows how a file of models is laid out.
- Run: `/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P art/YOURFILE.py -- --shots DIR [name ...]`
- There is no system numpy, PIL or ffmpeg. Blender's own Python has numpy. Do not download or install anything.
- Look at every render you make with the Read tool, judge it hard against the bar above, and iterate. Two or three rounds per model is normal.
- Put preview images in the scratch folder you were given, not in the project.
- If the kit is missing something, write a helper in your own file. Do not edit `kit.py`, `mats.gd` or files you did not create. If you find a bug in the kit, say so in your report.

## Rules for models

- Metres, z up, standing on z = 0 unless it says otherwise. Fronts face **-Y**. A character's own left is **+X**.
- Use only material names from `src/world/mats.gd`. Emissive ones are `glow_*` and `lamp_*`.
- A moving part is `with m.part('name', pivot=..., parent='...')`. The pivot is where it turns. Part names in your brief are exact: the game's code looks them up.
- A part with no geometry is a marker (a muzzle, an eye position).
- Triangle budgets are in your brief. They are ceilings, not targets.
- Keep the same material to as few surfaces as makes sense: each material on each part is a draw call. Aim for 3 to 5 materials per part.

Slow commands: build models in parallel (several Blender processes, a few names each) and keep each command under about a minute.
