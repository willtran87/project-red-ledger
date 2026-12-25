"""Chapters III and IV, and the Regional Director."""
from band import *
from tracks import track

up = lambda q: q.replace('d', 'O').replace('j', 'O').replace('n', 'O').replace('t', 'O').replace('o', 'O').replace('x', 'm').replace('q', 'O')


def pump(*roots):
    """Straight sixteenths on a list of roots, one bar each (or 'a/b' for half bars)."""
    out = []
    for r in roots:
        a, b = (str(r).split('/') * 2)[:2]
        out.append(' '.join(f"{a if i < 8 else b}{'M' if i % 4 == 0 else 'm'}" for i in range(16)))
    return '|'.join(out)


# ---------------------------------------------------------- chapter III
# C, 128. The archive. Adding machines on every sixteenth and no rest for anyone.

C3_A = """0m . 0m 0m 0m . 0m 0m 0m . 0m 0m 3o - 1o -
| 0m . 0m 0m 0m . 0m 0m 0m . 0m 0m 6o - 5o -
| 0m . 0m 0m 0m . 0m 0m 0m . 0m 0m 3o - 1o -
| 0m 0m 8o - - 0m 7o - - 0m 3o - 1o - 0m 0m"""
C3_B = """0m 0m 0m . 0m 0m 0m . 0m 0m 8o - 7o - 3o -
| 0m 0m 0m . 0m 0m 0m . 0m 0m 6d - - - 5o -
| 0m 0m 0m . 0m 0m 0m . 0m 0m 8o - 7o - 10o -
| 11o - - 8o - - 7o - - 3o - - 1o - 0m 0m"""
C3_C = """0o - . . . . . . . . 0x . 0x . 1o -
| . . . . 3o - . . . . 0x . 0x . 0x 0x
| 0o - . . . . . . . . 0x . 0x . 1o -
| 6o - - - 5o - - - 3o - 1o - 0m 0m 0m 0m"""
C3_D = """0t - - - - - - - - - - - - - - -
| 0t - - - - - - - 3t - - - - - - -
| 8t - - - - - - - - - - - - - - -
| 8t - - - - - - - 7t - - - - - - -
| 5t - - - - - - - - - - - - - - -
| 3t - - - - - - - - - - - - - - -
| 1t - - - - - - - - - - - - - - -
| 7t - - - - - - - 8m 7m 6m 5m 4m 3m 2m 1m"""
C3_E = """0o - - - - - - - 0m . 0m 0m . 0m . 0m
| 1o - - - - - - - 1m . 1m 1m . 1m . 1m
| 0o - - - - - - - 0m . 0m 0m . 0m . 0m
| 6d - - - - - 5o - - - 3o - 1o - 0m 0m"""
C3_F = """0m 0m 1o - 0m 0m 3o - 0m 0m 5o - 0m 0m 6o -
| 0m 0m 3o - 0m 0m 5o - 0m 0m 6o - 0m 0m 8o -
| 0m 0m 5o - 0m 0m 6o - 0m 0m 8o - 0m 0m 10o -
| 11o - 11m 11m 11o - 11m 11m 12o - - - . . . ."""


def ch3_fight():
    s = Band(128, 52, seedname='ch3f')
    s.root = 36
    A, B, X, D, A2, E, F = 0, 8, 16, 24, 32, 40, 48
    s.gtr(A, C3_A, 2)
    s.low(A, up(C3_A), 2)
    s.gtr(B, C3_B, 2)
    s.low(B, up(C3_B), 2)
    s.gtr(X, C3_C, 2)
    s.low(X, pump(0, 0, 0, '6/3') + '|' + pump(0, 0, 0, '6/3'))
    s.gtr(D, C3_D)
    s.low(D, pump(0, '0/3', 8, '8/7', 5, 3, 1, '7/5'))
    s.gtr(A2, C3_A + '|' + C3_B)
    s.low(A2, up(C3_A + '|' + C3_B))
    s.gtr(E, C3_E, 2)
    s.low(E, up(C3_E), 2)
    s.gtr(F, C3_F)
    s.low(F, up(C3_F))
    for b in (A, A2):
        s.drums(b, 2, k='X..xX..xX..xX.x.|X..xX..xX..xX.x.|X..xX..xX..xX.x.|X.x.X.x.X.x.X.xx', s='....X.......X...|....X.......X..o|....X.......X...|....X..o....X.XX')
        s.drums(b, 8, o='..x...x...x...x.', h='x...x...x...x...')
    s.drums(B, 4, k='XXX.XXX.XX..X.X.|XXX.XXX.XX..X.x.', s='....X.......X...')
    s.drums(B, 2, s='................|................|................|..............XX', h='x.x.x.x.x.x.x.x.|x.x.x.x.x.x.x.x.|x.x.x.x.x.x.x.x.|x.x.x.x.x.x.x...')
    s.drums(X, 8, k='X...X...X...X...', o='..X...X...X...X.')
    s.drums(X + 4, 4, s='....x.......x...')
    s.drums(X, 4, h='xoxxxoxxxoxxxoxx')
    s.drums(D, 8, k='X.x.x.x.X.x.x.x.', r='x...x...x...x...')
    s.drums(D, 2, s='....X.......X...|....X.......X...|....X.......X...|....X.......x.xx')
    s.drums(E, 4, k='XxxxXxxxXxXXxXxX|XxxxXxxxXxXXxXxX', s='........X.......', st='trash')
    s.drums(E, 8, c='x...x...x...x...')
    s.drums(F, k='X.X.X.X.X.X.X.X.|X.X.X.X.X.X.X.X.|XXXXXXXXXXXXXXXX|X.xxX.xxX.......', s='..X...X...X...X.|..X...X...X...X.|..X...X...X...X.|X.xxX.xxX...oxxX')
    for b, t in ((A + 7, '........1.1.2.34'), (B + 7, '..........3.34..'), (X + 7, '....1.1.2.2.3344'), (E + 3, '........2.2.3.44'), (E + 7, '........1.2.3.4.')):
        s.drums(b, t=t)
    # the machines never stop; the accents move
    s.perc('type', 0, 'key', 'xooxooxooxooxoxo|xooxooxoxooxooxo', 26, 1.0)
    s.perc('type', X, 'type', 'x..x..x..x..x.x.', 8, 0.9)
    s.perc('desk', X, 'lever', '............X...|................', 4, 0.8)
    s.perc('desk', X, 'drawer', 'X...............|........X.......', 4, 0.8)
    s.perc('desk', B, 'stamp', '....X.......X...', 8, 0.7)
    s.perc('desk', E, 'stamp', '........X.......', 8, 1.0)
    s.perc('metal', E, 'rivet', '..x..x....x..x..', 8, 0.7)
    s.perc('metal', A2, 'stapler', '..x...x...x...x.', 8, 0.8)
    for b in (3, 11, 35, 43):
        s.put(s['desk'], office('ding'), b, 12, 0.35)
    for b in (A, B, X, A2):
        s.seq(b, '12M 24m 12m 12m 15m 12M 12m 24m 12m 12m 13M 12m 11m 12m 15m 13m', 8)
    s.sing(D, 'c6:4 bb5:2 g5:6 eb5:4 f5:16 c6:4 bb5:2 g5:6 eb5:4 g5:16', g=1.0)
    s.sing(D + 4, 'c6:4 bb5:2 g5:6 eb5:4 f5:8 ab5:8 g5:16 ab5:8 g5:8', g=1.0)
    s.sing(D, 'eb5:16 d5:8 c5:8 eb5:16 d5:8 b4:8 c5:16 c5:16 db5:16 b4:16', g=0.5)
    s.sing(B, 'c6:1 r:3 c6:1 r:3 db6:1 r:7 c6:1 r:3 c6:1 r:3 f#5:1 r:7 c6:1 r:3 c6:1 r:3 db6:1 r:7 eb6:8 db6:4 b5:4', 'square', 0.5)
    s.sing(E, 'g5:12 ab5:4 g5:12 f#5:4 g5:12 ab5:4 f#5:8 f5:4 eb5:4 c6:12 db6:4 c6:12 b5:4 c6:12 db6:4 c6:8 b5:4 ab5:4', g=0.7)
    s.crash(0, 4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 51.5)
    s.chords([(0, 8, ['c3', 'g3', 'db4']), (8, 8, ['c3', 'g3', 'ab3']), (16, 8, ['c3', 'eb3', 'g3', 'db4']), (24, 2, ['c3', 'g3', 'eb4']), (26, 2, ['ab2', 'eb3', 'c4']), (28, 1, ['f3', 'c4', 'ab4']), (29, 1, ['eb3', 'bb3', 'g4']), (30, 1, ['db3', 'ab3', 'f4']), (31, 1, ['g3', 'b3', 'f4']),
              (32, 8, ['c3', 'g3', 'db4']), (40, 8, ['c3', 'gb3', 'db4']), (48, 4, ['c3', 'f#3', 'b3'])], cut=1700)
    return s.mixdown(duck=(0.75, 0.065), seq=0.24, type=0.6, hat=0.75)


def ch3_calm():
    s = Calm(128, 52, seedname='ch3c')
    s.root = 36
    s.chords([(0, 8, ['c2', 'g2', 'c3']), (8, 8, ['c2', 'ab2', 'db3']), (16, 8, ['c2', 'g2', 'eb3']), (24, 2, ['c2', 'g2', 'eb3']), (26, 2, ['ab1', 'eb2', 'c3']), (28, 1, ['f2', 'c3', 'ab3']), (29, 1, ['eb2', 'bb2', 'g3']), (30, 1, ['db2', 'ab2', 'f3']), (31, 1, ['g2', 'b2', 'f3']), (32, 8, ['c2', 'g2', 'db3']), (40, 8, ['c2', 'gb2', 'c3']), (48, 4, ['c2', 'f#2', 'b2'])], cut=700, att=2.5)
    s.chords([(2, 5, ['g5']), (12, 4, ['ab5', 'db6']), (34, 5, ['g5', 'db6']), (44, 5, ['f#5'])], 'sine', 4000, att=4.0, det=16, g=0.12)
    s.heart(0, 'X.......X.......', 52)
    for b in (0, 8, 16, 32, 40):
        for k in range(4):
            s.drone(b + 2 * k, '0M . 0m . . . 0m . . . 0m . . . . .|0M . 0m . . . 0m . . . . . 1m . . .')
    for b, r in ((24, 0), (25, 0), (26, 8), (27, 8), (28, 5), (29, 3), (30, 1), (31, 7), (48, 0), (49, 0), (50, 1), (51, 1)):
        s.drone(b, f'{r}M . {r}m . . . {r}m . . . {r}m . . . {r}m .')
    s.perc('type', 0, 'key', 'x..x..x.....x...|................|x..x..x..x..x.x.|................', 13, 0.8, 0.003)
    s.perc('type', 16, 'key', 'o.oxo.oxo.oxo.ox', 36, 0.55, 0.003)
    s.perc('tick', 0, 'tick', 'x...o...x...o...', 52)
    s.perc('desk', 0, 'drawer', 'X...............|................|................|................', 13, 0.8)
    s.perc('desk', 2, 'lever', '........x.......|................|................|................', 12, 0.5)
    s.perc('desk', 7, 'ding', '........x.......|................|................|................|................|................|................|................', 5, 0.4)
    s.perc('metal', 16, 'pipe', '................|........o.......', 18, 0.5)
    s.seq(8, '12m . 12m . 15m . 12m . 12m . 13m . 11m . 12m .', 8, 0.7)
    s.seq(16, '12M 24m 12m 12m 15m 12M 12m 24m 12m 12m 13M 12m 11m 12m 15m 13m', 8, 0.6)
    s.seq(32, '12M . 12m 12m 15m . 12m 24m 12m . 13M 12m 11m . 15m 13m', 16, 0.75)
    s.ep(4, 'c5:4 bb4:2 g4:6 eb4:4 f4:16', 0.5, 0.7)
    s.ep(24, 'c6:4 bb5:2 g5:6 eb5:4 f5:16 c6:4 bb5:2 g5:6 eb5:4 g5:16')
    s.ep(28, 'c6:4 bb5:2 g5:6 eb5:4 f5:8 ab5:8 g5:16 r:16')
    s.ep(44, 'c6:4 bb5:2 g5:6 r:20', 0.4, 0.6)
    for b in (0, 12, 32, 40):
        s.pl(b, 'c3:3 g3:3 c4:2 db4:8 c3:3 g3:3 c4:2 eb4:8 c3:3 g3:3 c4:2 db4:8 b3:16', 1.2)
    return s.mixdown()


track('ch3_calm')(ch3_calm)
track('ch3_fight')(ch3_fight)


# ----------------------------------------------------------- chapter IV
# D, 122. The boardroom. A march that owns the building: brass in fourths and
# tritones, harmonic minor, a snare that has been to a military school.

C4_A = """0o - . 0m . 0m 3o - . 0m 6o - 5o - 3o -
| 0o - . 0m . 0m 3o - . 0m 1o - - - 0m 0m
| 0o - . 0m . 0m 3o - . 0m 6o - 5o - 3o -
| 7o - - - 8o - - - 7o - - 6o - - 3o -"""
C4_B = """0m . 0m 0m . 0m . 0m 0m . 3m . 1m . 0m 0m
| 0m . 0m 0m . 0m . 0m 6d - - - 5o - 3o -
| 0m . 0m 0m . 0m . 0m 0m . 3m . 1m . 0m 0m
| 8o - - 7o - - 5o - - 3o - - 1o - 0m 0m"""
C4_C = """0o - - - - - - - 0m . 0m . 0m 0m . 0m
| 8o - - - - - - - 8m . 8m . 8m 8m . 8m
| 5o - - - - - - - 5m . 5m . 5m 5m . 5m
| 7j - - - - - - - 7j - - - 6d - 7o -"""
C4_E = """0m 0m . . 0m . 0m . . 0m . . 6d - - -
| 0m 0m . . 0m . 0m . . 0m . . 5o - 1o -
| 0m 0m . . 0m . 0m . . 0m . . 6d - - -
| 7o - . 7o - . 8o - . 8o - . 7o - 1o -"""


def ch4_fight():
    s = Band(122, 48, seedname='ch4f')
    s.root = 38
    A, B, X, D, A2, E = 0, 8, 16, 24, 32, 40
    for b in (A, A2):
        s.gtr(b, C4_A, 2)
        s.low(b, up(C4_A), 2)
        s.drums(b, 2, k='X..x.x..X..x..x.|X..x.x..X..x..xx|X..x.x..X..x..x.|X...X...X..X..X.', s='....X..o.o..X...|....X..o.o..X.oo|....X..o.o..X...|....X...X..X..XX')
        s.drums(b, 8, h='X.xxX.xxX.xxX.xx')
        # section stabs answer the guitars
        s.horns(b, 'r:6 d4:2 r:2 g#4:2 g4:2 f4:2 r:6 d4:2 r:2 eb4:4 r:2 r:6 d4:2 r:2 g#4:2 g4:2 f4:2 a4:4 bb4:4 a4:3 g#4:3 f4:2 '
                   'r:6 f4:2 r:2 g#4:2 g4:2 f4:2 r:6 f4:2 r:2 eb4:4 r:2 r:6 d4:2 r:2 g#4:2 g4:2 f4:2 c#5:4 d5:4 c#5:3 a4:3 f4:2', (0, -5, -12, 7))
    s.gtr(B, C4_B, 2)
    s.low(B, up(C4_B), 2)
    s.drums(B, 4, k='X.xx.x.xX.x.x.xx|X.xx.x.xX...X.X.', s='....X.......X..o|....X.......X.o.')
    s.drums(B, 8, r='x.x.x.x.x.x.x.x.')
    # the tune: pompous, in octaves, very pleased with itself
    s.horns(B, 'd4:6 d4:2 f4:4 g#4:4 a4:8 g#4:4 f4:4 d4:6 d4:2 f4:4 a4:4 bb4:6 a4:4 f4:6 d4:6 d4:2 f4:4 g#4:4 a4:8 c#5:4 a4:4 d5:6 c#5:2 bb4:4 a4:4 g#4:6 g4:4 f4:4 e4:2', (0, -12), 0.95, 1.1)
    s.gtr(X, C4_C, 2)
    s.low(X, up(C4_C), 2)
    s.drums(X, 4, k='X.....x.x.x.xx.x|X.....x.x.x.xx.x', s='........X.......|........X.....oo')
    s.drums(X, 8, o='x...x...x...x...')
    s.horns(X, 'd4:16 d4:16 d4:16 c#4:16 d4:16 f4:16 g4:16 a4:8 g#4:4 a4:4', (0, 3, 7), 0.8, 0.8)
    s.horns(X, 'a4:12 f4:4 bb4:12 d5:4 bb4:8 g4:8 a4:8 c#5:4 e5:4 f5:12 d5:4 d5:12 bb4:4 g4:4 bb4:4 d5:4 g5:4 e5:8 d5:4 c#5:4', (0, -12), 0.95, 1.0, 0.6)
    # the meeting: snare, bass, a stamp; everything else is minuted
    s.low(D, '0M . 0m . 3m . 0m . 6M . 5m . 3m . 1m .|0M . 0m . 3m . 0m . 7M . 6m . 3m . 1m .', 4)
    s.drums(D, 2, k='X.......X.......|X.......X.....x.|X.......X.......|X...X...X..X..X.', s='x.oox.oox.ooxoxo|x.oox.oox.ooxxxx|x.oox.oox.ooxoxo|x.oxx.oxx.oxXXXX')
    s.drums(D, 8, h='..x...x...x...x.')
    s.perc('desk', D, 'stamp', '....X.......X...', 8, 1.0)
    s.perc('type', D, 'type', 'x.xxx.x.x.xxx.xx', 8, 1.0)
    s.gtr(D + 4, '0x . . . 0x . . . 0x . . . 0x . 0x .|0x . . . 0x . . . 6d - - - - - - -|0x . . . 0x . . . 0x . . . 0x . 0x .|7j - - - 8o - - - 10o - - - 11d - - -')
    s.horns(D, 'r:32 r:8 a3:2 bb3:2 c#4:2 e4:2 f4:8 e4:4 c#4:4 r:32 d4:2 e4:2 f4:2 g4:2 g#4:4 a4:4 bb4:4 c#5:4 d5:4 e5:4', (0, 6), 0.7, 0.6)
    s.gtr(E, C4_E, 2)
    s.low(E, up(C4_E), 2)
    s.drums(E, 2, k='XX..X.X..X..X...|XX..X.X..X..X.X.|XX..X.X..X..X...|X..X..X..X..X.X.', s='........X.......|........X.......|........X.......|........X...X.XX', st='trash')
    s.drums(E, 8, c='x...x...x...x...')
    s.perc('desk', E, 'stamp', '........X.......', 8, 1.0)
    s.perc('metal', E, 'anvil', '............x...', 8, 0.8)
    # Iris's tune, in the mouth of the wrong man
    s.horns(E, 'd5:4 c5:2 a4:6 f4:4 g4:16 d5:4 c5:2 a4:6 f4:4 a4:6 bb4:6 a4:4 d5:4 c5:2 a4:6 f4:4 g4:8 bb4:8 d5:4 c5:2 a4:6 g#4:4 a4:3 a4:3 bb4:3 bb4:3 a4:2 eb4:2', (0, -12, -5), 0.95, 1.0)
    for b, t in ((A + 7, '..........1.2.34'), (B + 7, '........1.12.234'), (X + 7, '....1.2.2.3.3.44'), (D + 7, '1.1.2.2.3.3.4444'), (A2 + 7, '..........1.2.34'), (E + 3, '..........2.3.44')):
        s.drums(b, t=t)
    s.perc('desk', A, 'drawer', 'X...............|................', 4, 0.7)
    s.perc('desk', A2, 'drawer', 'X...............|................', 4, 0.7)
    s.crash(0, 4, 8, 12, 16, 18, 20, 22, 24, 32, 36, 40, 44)
    s.chords([(0, 8, ['d3', 'a3', 'f4']), (8, 8, ['d3', 'a3', 'g#4']), (16, 1, ['d3', 'a3', 'f4']), (17, 1, ['bb2', 'f3', 'd4']), (18, 1, ['g2', 'd3', 'bb3']), (19, 1, ['a2', 'e3', 'c#4']), (20, 1, ['d3', 'a3', 'f4']), (21, 1, ['bb2', 'f3', 'd4']), (22, 1, ['g2', 'd3', 'bb3']), (23, 1, ['a2', 'e3', 'c#4']),
              (24, 8, ['d3', 'g#3', 'c#4']), (32, 8, ['d3', 'a3', 'f4']), (40, 8, ['d3', 'g#3', 'eb4'])], cut=1500)
    return s.mixdown(brass=0.42, gtr=0.27, snare=0.95)


def ch4_calm():
    s = Calm(122, 48, seedname='ch4c')
    s.root = 38
    s.chords([(0, 8, ['d2', 'a2', 'f3']), (8, 8, ['d2', 'a2', 'c#3', 'e3']), (16, 1, ['d2', 'a2', 'f3']), (17, 1, ['bb1', 'f2', 'd3']), (18, 1, ['g2', 'd3', 'bb3']), (19, 1, ['a1', 'e2', 'c#3']), (20, 1, ['d2', 'a2', 'f3']), (21, 1, ['bb1', 'f2', 'd3']), (22, 1, ['g2', 'd3', 'bb3']), (23, 1, ['a1', 'e2', 'c#3']),
              (24, 8, ['d2', 'g#2', 'c#3']), (32, 8, ['d2', 'a2', 'f3']), (40, 8, ['d2', 'g#2', 'eb3'])], cut=800, att=1.6)
    # a lounge bass that walks as if it had a corner office
    for b in (0, 4, 8, 12, 32, 36):
        s.pl(b, 'd3:4 f3:4 g#3:2 a3:2 g3:2 f3:2 d3:6 a2:2 c#3:4 a2:4 d3:4 f3:4 g#3:2 a3:2 g3:2 f3:2 a3:4 bb3:4 a3:4 g#3:4', 0.7, 1.0, 0.35)
    for b in (16, 20):
        s.pl(b, 'd3:6 f3:2 a3:4 f3:4 bb2:6 d3:2 f3:4 d3:4 g2:6 bb2:2 d3:4 bb2:4 a2:6 c#3:2 e3:4 g3:4', 0.7, 1.0, 0.35)
    for b in (24, 28, 40, 44):
        s.pl(b, 'd3:8 g#3:8 r:16 d3:6 c#3:2 g#2:8 r:16', 1.0, 0.9, 0.35)
    for b in range(0, 48, 2):
        s.drone(b, '0M . . . . . . . . . . . . . . .|. . . . . . . . 0m . . . . . . .')
    s.heart(0, 'X.......x.......', 48)
    s.drums(0, 24, h='o..oo..oo..oo.oo')
    s.drums(32, 16, h='o..oo..oo..oo.oo')
    s.perc('tick', 0, 'tick', 'x...x...x...x...', 48)
    s.perc('type', 24, 'type', 'x.xxx.x...xx..x.|................', 4, 0.8, 0.005)
    s.perc('desk', 24, 'stamp', '............x...|................', 4, 0.5)
    s.perc('desk', 0, 'drawer', 'X...............|................|................|................', 12, 0.6)
    s.perc('metal', 7, 'pipe', '........o.......|................|................|................|................|................|................|................', 5, 0.5)
    # comped chords with the ninth and the major seventh rubbing
    for b in (0, 4, 8, 12, 32, 36):
        for ch in (('f4', 'a4', 'c#5', 'e5'),):
            for m in ch:
                s.ep(b, f'r:6 {m}:3 r:7 r:6 {m}:2 r:2 {m}:4 r:2', 0.45, 0.4)
        for m in ('g#4', 'b4', 'd5', 'f5'):
            s.ep(b + 3, f'r:4 {m}:8', 0.45, 0.35)
    s.ep(16, 'd5:4 c5:2 a4:6 f4:4 g4:16 d5:4 c5:2 a4:6 bb4:4 a4:16', 0.6, 0.8)
    s.ep(20, 'd5:4 c5:2 a4:6 f4:4 g4:8 f4:8 bb4:8 g4:8 e4:8 c#4:8', 0.6, 0.8)
    # brass behind a closed door
    s.horns(10, 'd4:6 d4:2 f4:4 g#4:4 a4:12 r:4', (0, -5), 0.4, 0.15, 0.8)
    s.horns(26, 'd4:6 d4:2 f4:4 g#4:4 a4:8 g#4:4 f4:4', (0, 6), 0.4, 0.15, 0.8)
    s.horns(40, 'd4:16 eb4:16 d4:16 c#4:16 d4:16 eb4:16 f4:16 e4:16', (0, 6, -12), 0.4, 0.12, 0.8)
    return s.mixdown(brass=0.3, seq=0.2, hat=0.12, pluck=0.42)


track('ch4_calm')(ch4_calm)
track('ch4_fight')(ch4_fight)


# ------------------------------------------------------- Regional Director
# C sharp, 140. The march again, thrown down the stairs.

BD_A = """0m 0m 0m 0m 3o - 0m 0m 0m 0m 6o - 5o - 1o -
| 0m 0m 0m 0m 3o - 0m 0m 8o - - 7o - - 3o -
| 0m 0m 0m 0m 3o - 0m 0m 0m 0m 6o - 5o - 1o -
| 11d - - 8o - - 7o - - 6o - - 3o - 1o -"""
BD_B = """0t - - - - - - - 1t - - - 3t - - -
| 6t - - - - - - - 5t - - - 3t - 1t -
| 0t - - - - - - - 1t - - - 3t - - -
| 8t - - - 7t - - - 6t - - - 1t - - -"""
BD_C = """0o - - - - - - - - - - - 0m 0m 0m 0m
| 6d - - - - - - - 5o - - - 3o - - -
| 0o - - - - - - - - - - - 0m 0m 0m 0m
| 1o - - - - - - - 8o - - - 7o - - -"""
BD_D = """0o - - 0m 0m - 0m 0m 0o - - 0m 0m 0m 0m 0m
| 8o - - 8m 8m - 8m 8m 8o - - 8m 8m 8m 8m 8m
| 5o - - 5m 5m - 5m 5m 5o - - 5m 5m 5m 5m 5m
| 7j - - 7m 7m - 7m 7m 7j - - 8o - - 11o -"""
BD_E = """0m . . 0m . . 0m . 0m 0m . . 6d - - -
| 0m . . 0m . . 0m . 0m 0m . . 1o - 3o -
| 0m . . 0m . . 0m . 0m 0m . . 6d - - -
| 0m 0m 0m 1o - - 0m 0m 0m 3o - - 6d - 5q -"""


def boss_director():
    s = Band(140, 56, seedname='bossd')
    s.root = 37
    I, A, B, X, D, A2, E, O = 0, 4, 12, 20, 28, 36, 44, 52
    s.gtr(I, '0o - - - - - - - - - - - - - - -|0o - - - - - - - 1o - - - - - - -|0o - - - - - - - 3o - - - - - - -|6o - - - 5o - - - 3o - 3m 3m 1o - 1m 1m')
    s.low(I, '0O - - - - - - - 0m 0m 0m 0m 0m 0m 0m 0m|0O - - - - - - - 1O - - - 1m 1m 1m 1m|0O - - - - - - - 3O - - - 3m 3m 3m 3m|6O - - - 5O - - - 3O - 3m 3m 1O - 1m 1m')
    s.drums(I, k='X.......X.......|X.......X.......|X...X...X...X...|XxXxXxXxXxXxXxXx', s='................|................|x...x...x...x...|x.x.x.x.xxxxXXXX', t='....3.3.4.4.....|....3.3.4.4.....')
    for b in (A, A2):
        s.gtr(b, BD_A, 2)
        s.low(b, up(BD_A), 2)
        s.drums(b, 2, k='XxxxX.xxXxxxX.x.|XxxxX.xxX..X..X.|XxxxX.xxXxxxX.x.|X..X..X..X..X.X.', s='....X.......X...|....X.......X.o.|....X.......X...|....X.......X.XX')
        s.drums(b, 8, o='x...x...x...x...', h='..x...x...x...x.')
    s.gtr(B, BD_B, 2)
    s.low(B, '|'.join([pump('0/1'), pump('6/5'), pump('0/1'), pump('8/6')] * 2))
    s.drums(B, 8, k='XXXXXXXXXXXXXXXX', s='..X...X...X...X.')
    s.drums(B, 8, r='x.x.x.x.x.x.x.x.')
    s.gtr(X, BD_C, 2)
    s.low(X, up(BD_C), 2)
    s.drums(X, 4, k='X.......x...XXXX|X.....x.X...x.x.', s='........X.......', st='trash')
    s.drums(X, 8, c='x...x...x...x...')
    s.gtr(D, BD_D, 2)
    s.low(D, up(BD_D), 2)
    s.drums(D, 2, k='X..xx.xxX..xxxxx|X..xx.xxX..xxxxx|X..xx.xxX..xxxxx|X..xx.xxX..X..X.', s='....X.......X...|....X.......X...|....X.......X...|....X.......X.XX')
    s.drums(D, 8, o='x...x...x...x...')
    s.gtr(E, BD_E, 2)
    s.low(E, up(BD_E), 2)
    s.drums(E, 2, k='X..X..X.XX..X...|X..X..X.XX..X.X.|X..X..X.XX..X...|XXXX..XXXX..X.X.', s='........X.......|........X.......|........X.......|........X...XXXX', st='trash')
    s.drums(E, 8, c='x...x...x...x...')
    s.gtr(O, '0m 0m 0m 0m 1o - 1m 1m 3o - 3m 3m 6o - 6m 6m|0m 0m 0m 0m 1o - 1m 1m 3o - 3m 3m 8o - 8m 8m|0m 0m 0m 0m 1o - 1m 1m 3o - 3m 3m 11o - 11m 11m|12o - - - 11o - - - 8o - - - 6d - 6m 6m')
    s.low(O, '0M 0m 0m 0m 1O - 1m 1m 3O - 3m 3m 6O - 6m 6m|0M 0m 0m 0m 1O - 1m 1m 3O - 3m 3m 8O - 8m 8m|0M 0m 0m 0m 1O - 1m 1m 3O - 3m 3m 11O - 11m 11m|12O - - - 11O - - - 8O - - - 6O - 6m 6m')
    s.drums(O, k='XxXxXxXxXxXxXxXx|XxXxXxXxXxXxXxXx|XxXxXxXxXxXxXxXx|XxXxXxXxXxXxXxXx', s='....X.......X...|....X.......X...|..X...X...X...X.|X...X...X.X.XXXX')
    # brass: the chapter's tune, a semitone down and losing its temper
    s.horns(I, 'c#4:16 c#4:8 d4:8 c#4:8 e4:8 g4:4 g#4:4 e4:4 d4:4', (0, -12, 6), 0.95, 1.2)
    s.horns(D, 'c#4:6 c#4:2 e4:4 g4:4 g#4:8 a4:4 c#5:4 a4:6 f#4:2 a4:4 c#5:4 c5:8 g#4:4 eb4:4 c#5:6 c#5:2 e5:4 g5:4 e5:8 c#5:4 a4:4 f#5:6 e5:2 c#5:4 a4:4 g#4:3 g#4:3 c5:4 eb5:3 e5:3', (0, -12, -5), 1.0, 1.2)
    s.horns(A2, 'r:4 e4:2 r:4 g4:2 f#4:2 d4:2 r:4 e4:2 r:2 a4:3 g#4:3 e4:2 r:4 e4:2 r:4 g4:2 f#4:2 d4:2 c5:3 a4:3 g#4:3 g4:3 e4:2 d4:2 ' * 2, (0, 7, -12), 0.95, 1.2)
    # megaphone: whoops
    for b in (A + 3, A + 7, B + 3, B + 7, E + 3, E + 7):
        s.sing(b, 'c#5:8 g5:8', 'square', 0.6)
    s.sing(B, 'c#6:8 d6:4 e6:4 g6:8 f#6:4 e6:2 d6:2 c#6:8 d6:4 e6:4 a6:4 g#6:4 g6:4 d6:4', g=0.8)
    s.sing(B + 4, 'g#6:8 g6:4 e6:4 c#6:8 d6:4 e6:2 d6:2 c#6:8 d6:4 e6:4 a6:4 g#6:4 g6:4 g#6:4', g=0.8)
    s.sing(X, 'g#5:16 g5:16 g#5:16 d5:8 c5:8 c#6:16 g5:16 c#6:16 d6:8 c6:8', g=0.8)
    s.perc('desk', X, 'stamp', '........X.......', 8, 1.0)
    s.perc('desk', E, 'stamp', '........X.......', 8, 1.0)
    s.perc('metal', X, 'anvil', '................|............x...', 4, 0.9)
    s.perc('metal', E, 'rivet', '...x..x...x.....', 8, 0.8)
    s.perc('type', A, 'type', 'xxxxx.xxxxxxx.x.', 8, 0.8)
    s.perc('type', A2, 'type', 'xxxxx.xxxxxxx.x.', 8, 0.8)
    s.perc('type', D, 'key', 'x..xx.xxx..xxxxx', 8, 0.8)
    for b in (A, A2, D, O):
        s.seq(b, '12M 12m 15m 12m 24M 12m 13m 12m 12M 18m 12m 17m 12M 13m 12m 11m', 4 if b == O else 8)
    for b, t in ((A + 7, '........1.12.234'), (X + 3, '....1.1.2.2.3344'), (X + 7, '1.1.2.2.3.3.4444'), (D + 7, '..........1.2.34'), (E + 7, '..........4.4...')):
        s.drums(b, t=t)
    s.crash(0, 1, 2, 3, 4, 8, 12, 16, 20, 22, 24, 26, 28, 30, 32, 34, 36, 40, 44, 48, 52, 54)
    s.chords([(0, 4, ['c#3', 'g#3', 'd4']), (4, 8, ['c#3', 'g#3', 'g4']), (12, 8, ['c#3', 'g3', 'e4']), (20, 8, ['c#3', 'g#3', 'g4']), (28, 1, ['c#3', 'g#3', 'e4']), (29, 1, ['a2', 'e3', 'c#4']), (30, 1, ['f#3', 'c#4', 'a4']), (31, 1, ['g#3', 'c4', 'eb4']), (32, 1, ['c#3', 'g#3', 'e4']), (33, 1, ['a2', 'e3', 'c#4']), (34, 1, ['f#3', 'c#4', 'a4']), (35, 1, ['g#3', 'c4', 'eb4']),
              (36, 8, ['c#3', 'g#3', 'g4']), (44, 8, ['c#3', 'g3', 'd4']), (52, 4, ['c#3', 'g3', 'c4'])], cut=1700)
    return s.mixdown(target=-15.5, duck=(0.72, 0.055), brass=0.42, gtr=0.28)


track('boss_director')(boss_director)
