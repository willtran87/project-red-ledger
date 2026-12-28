# The polish goal

**Bring Red Ledger HD to the standard of a commercial release.** Each line below passes or fails. A line only gets a tick when something was run or looked at to prove it, and the proof is named. The tests are described in `README.md`.

The Mac results below are from 24 December 2026 on an M1 Max. The Chapter III Web results are from 28 December 2026 on Windows.

## 1. Nothing is broken

- [x] Every chapter finishes on all five difficulties, and after a checkpoint reload. *`bot`, 5 chapters by 5 difficulties; reloads on the default difficulty. On the hardest, the bot died to the boss of Chapters IV and V in some runs and won in others.*
- [x] Every one of the 13 secrets can be found and entered. *`bot secrets=1`: 3, 3, 3, 3 and 1*
- [x] Everything that can be read or used can be reached and used. *`bot reach=1`. The two things it still lists in Chapter IV are inside a secret room, and the two in Chapter II are guards posted on top of containers.*
- [x] Both answers on the last page work, and the wrong one can be put right. *`bot ch=4`, which answers wrongly first*
- [x] Title to epilogue runs with no script errors. *`flow`*
- [x] Creatures of every size can find their way in every chapter load. *On about one load in twenty, Godot's background updates never put a walking map into use, so everything of that size stood still or got stuck. Those updates are off now: 52 loads in a row were fine. The game also checks, and replaces a map that does not answer.*
- [x] Anything you can plainly see within reach can be used. *Each usable thing tried from twelve directions: all work from at least two thirds of them. The first document of the game used to refuse when you stood right over it.*
- [x] A save written to disk loads back the same, and a damaged save does not stop the game. *`save`*
- [x] Loading and dropping chapters does not pile up memory. *`leak`: about 0.2 MB a chapter, down from 6.5. A full hour in one sitting has not been tried.*

## 2. It runs properly

Use the [performance budgets and repeatable checks](PERFORMANCE.md) for new measurements. Record the hardware, build, resolution and frame percentiles alongside the results.

- [ ] Chapter III sustains 60 FPS in the browser at 1080p on Medium with Hold 60 off. Three 22-second combat runs in Chromium 159 on an RTX 3090 averaged 55.41 FPS. The median run p95 was 25.7 ms and the worst frame took 51.5 ms. [Combat measurements and remaining limits](PERFORMANCE.md#combat-budget)
- [ ] 60 frames a second at 4K on this Mac in the heaviest views, with Hold 60 on. ***Nearly.** Typical frame in a fight, Chapters I to V: 10.6, 15.5, 13.6, 15.2 and 13.9 ms (60 a second needs 16.7). The slowest one in twenty takes 16 to 23 ms. Measured with other heavy programs running, so it should be measured again on a quiet machine.*
- [ ] No stall over 50 ms during play. ***Not settled.** The last run, in the packaged app on a badly overloaded Mac, had one frame of 56 ms (Chapter III; typical frame 14.5). Measure again on a quiet machine. Before that:* *`bot frames=11`, worst frame in each chapter: 42, 40, 32, 43 and 44 ms. With nothing cached, as on a first start: 28.5 ms (Chapter III). Longer stalls did appear in some runs while other programs were drawing; they did not come back in repeats of the same fight.*
- [x] Full screen, windowed and resized all draw correctly. *`screen`*
- [x] There is a standalone app that opens with a double-click. *`build/Red Ledger HD.app`, 409 MB. Opened and quit twice; in a copy that carries the tests, every chapter, secret, menu, save and controller test passed. The first opening took about 50 seconds on a very busy Mac, the second took one. For this Mac only: other Macs will block it until it is notarized with an Apple Developer account.*

## 3. It controls properly

- [x] Every action works on a controller, menus included. *`pad`, with a simulated controller. Its rare failure to open a document turned out to be a bug in the game, below.*
- [x] Every menu can be used with keyboard only, mouse only or controller only. *`pages`, `pad`*
- [x] Prompts show the right button for whatever is in your hands. *`pad`*

## 4. It looks finished

- [x] Every room inspected: no holes, floating props, flicker, or unreadable darkness. *`tour`, looked through by Claude. Still pictures, so flicker in motion needs a person.*
- [x] Every enemy inspected up close, moving and attacking. *`parade`, looked through by Claude*
- [x] No model has surfaces that face the wrong way. *`inside_out.py`: 131 models*
- [x] The interface is readable at 1080p and 4K, and nothing overlaps. *`pages` at five screen sizes, `menus` looked at*

## 5. It sounds finished

- [x] Loudness balanced between voices, effects and music, by measurement. *`mix`, `audio.py`*
- [x] Voices can be made out over the music, by measurement. *`audio.py`: at least 13.6 dB above it*
- [x] No clicks at loop points. *`audio.py`*

## 6. People have to judge these

These cannot be ticked by a test or by Claude.

- [ ] Someone has listened to all of it
- [ ] Someone has played it through, and the difficulty has been tuned on what they say
- [ ] It has been played with a real controller
