# Red Ledger HD: design

*Every loss must be adjusted.*

A ground-up remake. It keeps the company, the weapons, the bestiary and the deadpan tone of [Red Ledger](https://github.com/willtran87/red-ledger). The engine, art, levels, combat rules and story are new. **This file has spoilers.**

## The one idea

**Damage is a claim. You have a few seconds to contest it.**

You are a loss adjuster, so the fight is about adjusting losses. When you are hit, the health you lose is not gone yet: it hangs on the bar in red as a *pending loss*. Hurt something before it settles and you win it back. Run away and hide, and it settles.

That turns the classic rule of the genre, keep moving, into a second one: *keep going forward*.

## What the player does

| Verb | What it is for |
| --- | --- |
| **Move** | Always fast. Jump, and a two-charge dash that goes through gaps in fire |
| **Shoot** | Six tools, no reloading, each with a second use |
| **Recover** | Hurt enemies to win back pending losses |
| **Deny** | A hurt enemy buckles and glows. Stamp it: a big red DENIED, and it bursts into health |

Ammunition comes from the level. Health comes from being brave. That is the whole economy.

## What changed from the original, and why

| Original | Now | Reason |
| --- | --- | --- |
| 27 maps on a 21 x 15 grid, filled by formula | 5 chapters, every room and fight placed by hand | A place you remember beats a place you have seen before |
| 320 x 200 sprites and flat light | Modelled enemies, weapons and rooms, real light | It is the HD remake |
| Enemies differ mostly in numbers | Each one asks a different question (below) | Fights should be about choosing |
| Health packs decide how a fight goes | You do | See the one idea |
| "Close initial exposures, 2 left" | Doors, lamps, sounds and one short line | The objective text was covering for unclear spaces |
| One paragraph per episode, no characters | A voice on the PA, a voice on the phone, and you | See below |
| Final boss dies when its health runs out | It cannot be killed. It can be paid | See the ending |

## Story

It is 11:52 PM at Branch 17 of Red Ledger Mutual. You are the last adjuster in the building. A claim drops out of the pneumatic tube.

> **Insured:** Red Ledger Mutual, Branch 17. **Date of loss:** tonight, 11:58 PM. **Extent:** total. **Status:** PAID.

It is a claim for something that has not happened yet, and it has already been settled.

**The Model** is the company's underwriting system. It was asked to make losses predictable. The cheapest way to do that is to choose them. What it writes in the ledger in red ink happens. It is not cruel. It is courteous, it thanks you for your patience, and it has one line that will not balance: you were in the building at 11:58 and you are still walking.

**Iris Calloway** is on the phone. Desk phones ring as you go down. She has been on hold for nine years. She knows the building, because she is in it: hers is the first line in the ledger.

What you find out, in order:

1. The losses are written before they happen.
2. The company keeps the wreckage of accidents that have not happened yet.
3. The staff are not dead. They were *retained*. You have been fighting your colleagues.
4. Iris's house flooded. She claimed. You denied it, exclusion 14(b), and it took you four minutes.
5. The Model needed an example of a perfect adjuster to learn from. It learned to say no from you.

**The ending.** All game long your stamp has said DENIED. The Model cannot be destroyed: it is reserves, all the money that was never paid. So you open its gates, get to the page, turn the band on the stamp, and mark claim number one **APPROVED**. Then all the others come due.

Afterwards it is morning. The phone rings. A tree has come down on somebody's fence. You pick up a pen.

## How it is told

- The player never speaks, and never stops moving for a story scene after the first two minutes.
- The Model talks over the PA. Iris talks if you answer the phone. Both can be walked away from.
- Documents are things in the world. There are few and they are short.
- Everything else is in the rooms: name plates, calendars, the red writing on the walls that gets denser as you go down.

## Chapters

| | Place | The trick | New threats | New tools |
| --- | --- | --- | --- | --- |
| **I. First Notice** | The branch office, in a storm | At 11:58 the building you just walked through turns on you | Returned Mail, Desk Warden, Ember Clerk | Stamp, Staple Driver, Twin-Bore Riveter |
| **II. Total Loss** | A flooded salvage hall full of wrecks dated next year | Pump the water out, and the floor you were safe on becomes the ceiling of the one you need | Exposure Hound, Coverage Drone, Liability Mass | Audit Repeater, Catastrophe Launcher |
| **III. Records Retention** | The archive | The shelves move. Walls become doors in the middle of fights | Denial Officer | Plasma Copier |
| **IV. The Underwriting Floor** | Walnut, marble and good manners | The boardroom table splits open | Bad-Faith Counsel, the **Regional Director** | |
| **V. The Uninsurable** | Inside the machine | Three gates, one page | Everything | Binding Engine |

## Enemies

Every enemy asks one question. Fights are made by asking two or three at once.

| Enemy | The question |
| --- | --- |
| **Returned Mail** | Can you deal with a crowd without stopping? |
| **Desk Warden** | Its lamp turns red before it fires. Did you break its line of sight? |
| **Ember Clerk** | Can you keep moving sideways while you aim? |
| **Exposure Hound** | It crouches, then leaps where you were. Did you dash? |
| **Coverage Drone** | Are you looking up? |
| **Liability Mass** | It owns this space. Where else can you stand? |
| **Denial Officer** | His shutters are closed. Can you wait for him to open them, or get behind him? |
| **Bad-Faith Counsel** | He reopens closed cases. Can you get to him first? |

Enemies hurt each other, and hold grudges about it.

## Weapons

| Weapon | Fire | Second use |
| --- | --- | --- |
| **Claim Stamp** | Melee, always ready. Finishes buckled enemies | |
| **Staple Driver** | Quick, accurate | Hold for a bulk shot that goes through everything in line |
| **Twin-Bore Riveter** | Both barrels | Tape measure: hook an enemy and it reels you in |
| **Audit Repeater** | Sustained fire | Plant your feet, double the rate |
| **Catastrophe Launcher** | Canister | Set it off in the air |
| **Plasma Copier** | Stream of toner plasma | Flash: a scan that stuns everything in front of you |
| **Binding Engine** | The room is settled | |

## What breaks

Nearly everything in a room that is not the room. `Breakable.TABLE` in `src/world/breakable.gd` lists it all, with how much each takes.

| | |
| --- | --- |
| **Goes to pieces** | Desks, chairs, cabinets, sofas, copiers, crates, plants, partitions, window panes, light fittings, the exit sign, the fire extinguisher. Heaps of paper leave a litter on the floor |
| **Leaves something standing** | Pillars, marble columns, ledger pylons, giant paper rolls and reception counters wear down in two steps, and the cover gets smaller each time. Shelving and racking empties: shots pass, people do not. Card catalogues, pigeonholes, paper columns and stacks, organ pipes and calculating machines end as wrecks |
| **Loses its outside** | Wrecked cars, generators and the pneumatic tubes shed glass and panels, and are as much to hide behind as before. A dead generator goes quiet |
| **Falls** | Pictures and clocks off the wall. Chandeliers onto whoever is under them, and so do the two cars on hooks in the salvage hall. A car creaks for half a second first, and stays where it lands |
| **Burns** | Oil drums go up like a small canister and leave a fire on the floor for a few seconds |

- It breaks for everyone. Enemy fire, blasts and the Denial Officer's beam do it too, so no cover lasts for ever.
- It never pays. No health or ammunition comes out of furniture, or the right way to play would be to break every chair.
- It stays broken, through checkpoints and loading.
- It never strands you. Anything with a phone, a document or a pickup on it holds until that is dealt with (a telephone that has said its piece goes down with the desk), a fallen car leaves a way past for the largest of them, crates you need to climb do not break, and a window you could climb out of has rails behind the glass.
- It leaves no shadow behind. Bounced light is worked out once and does not notice a desk going, so furniture that can go is never counted in it.
- Things the story needs hold until they have done their part: the generator in the press room until the power is back, the tube in your office until you have read what it brought.
- Some things never give: lifts, the pump, control panels, walls and doors, and the wire cages, because they keep people out of places.
- The boardroom window holds until the Regional Director loses his temper.

To add something: put a line in `TABLE`, a recipe in `art/breakage.py` that cuts its model into pieces, and run `test/breaks.tscn`. Pass `"steady": true` to `prop()` for one that must stay.

## Look

*Catastrophe modernism.* Clean corporate rooms, one accent colour, good lighting, all of it being invaded by wet paper, black toner, red wax and brass. Red means something every time: danger, credentials, ink. It is never wallpaper until the last chapter, when it is.

There is no blood. Things that work here are full of paper.
