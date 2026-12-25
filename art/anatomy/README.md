# Anatomical source data

`base.obj` is the body mesh from [MakeHuman](https://github.com/makehumancommunity/makehuman), pinned to commit `a8bc2d54ff0ac92e78ff71431b1023eda42bf482`. `provenance.json` records the upstream paths and SHA-256 values. The accompanying `LICENSE.ASSETS.md` dedicates the core graphical assets to CC0 1.0. No upstream application code was copied into this project.

`art/hands.py` takes only the right hand and wrist from it, rigs and poses the fingers in numpy, and turns the result into the player's work gloves (the left is a mirror image). The game loads only the exported `assets/models/weapons/*.glb`. Nothing here is needed at runtime.
