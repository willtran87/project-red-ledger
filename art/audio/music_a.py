"""Chapters I and II.

The Iris motif is five notes, 6 5 3 1 2 of a major key: in the relative minor the
same notes are root, flat seven, five, flat three, four. So it can lie over any of
the riffs without the harmony having to move for it, and it never resolves until
the epilogue lets it.
"""
from band import *
from tracks import track

# ------------------------------------------------------------ chapter I
# B, 116. A branch office at night. Typewriters for hats, the stamp on the backbeat.

C1_A = '''0m 0m . 0m . 0m 0m . 3o - - 1o - - 0m 0m
| 0m 0m . 0m . 0m 0m . 6d - - 5o - - 3s 1s
| 0m 0m . 0m . 0m 0m . 3o - - 1o - - 0m 0m
| 0m . 0m 0m . 0m 8o - - - 7o - 6o - 5o -'''
C1_A2 = '''0m 0m . 0m . 0m 0m . 3o - - 1o - - 0m 0m
| 0m 0m . 0m . 0m 10o - - - 8o - - 7o - -
| 0m 0m . 0m . 0m 0m . 3o - - 1o - - 0x 0x
| 0o - - - 1o - - - 3o - - 6o - - 5q -'''
C1_C = '''0o - - - - - 0m 0m . 0m . . 1o - - -
| 0o - - - - - 0m 0m . 0m 3o - - - 1o -
| 0o - - - - - 0m 0m . 0m . . 6o - - -
| 5o - - - 3o - - - 1o - - - 0m 0m 0m 0m'''
C1_D = '''0t - - - - - - - - - - - - - - -
| 0t - - - - - - - 1t - - - - - - -
| 3t - - - - - - - - - - - - - - -
| 3t - - - - - - - 1t - - - - - - -
| 8t - - - - - - - - - - - - - - -
| 7t - - - - - - - - - - - - - - -
| 6t - - - - - - - - - - - - - - -
| 5t - - - - - - - 5m 5m 3m 3m 1m 1m 1m 1m'''
C1_E = '''0m 0m . 0m . . 0m 0m . 0m . . 0m . 6d -
| 0m 0m . 0m . . 0m 0m . 0m . . 5o - 3o -
| 0m 0m . 0m . . 0m 0m . 0m . . 0m . 6d -
| 0m 0m . 0m 0m . 0m 0m . 0m 0m . 1o - 1o -'''
C1_E2 = '''0m 0m . 0m . . 0m 0m . 0m . . 0m . 8o -
| 0m 0m . 0m . . 0m 0m . 0m . . 7o - 6o -
| 0m 0m . 0m . . 0m 0m . 0m . . 0m . 6d -
| 0o - - - - - - - 0m . 0m . 0m 0m 0m 0m'''


MOTIF = 'b5:2 a5:1 f#5:3 d5:2 e5:8'


def ch1_fight():
    s = Band(116, 48, seedname='ch1f')
    s.root = 35
    A, B, D1, D, A2, E = 0, 8, 16, 24, 32, 40
    for b in (A, B, A2):
        s.gtr(b, C1_A + '|' + C1_A2)
        s.low(b, """0M 0m 0m 0m 0m 0m 0m 0m 3O - - 1O - - 0m 0m|0M 0m 0m 0m 0m 0m 0m 0m 6O - - 5O - - 3m 1m
|0M 0m 0m 0m 0m 0m 0m 0m 3O - - 1O - - 0m 0m|0M . 0m 0m . 0m 8O - - - 7O - 6O - 5O -
|0M 0m 0m 0m 0m 0m 0m 0m 3O - - 1O - - 0m 0m|0M 0m . 0m . 0m 10O - - - 8O - - 7O - -
|0M 0m 0m 0m 0m 0m 0m 0m 3O - - 1O - - 0m 0m|0O - - - 1O - - - 3O - - 6O - - 5O -""")
        s.drums(b, 2, s='....X.......X...|....X.......X..o|....X.......X...|....X..o....X.xX')
        s.drums(b, 8, h='X.x.X.x.X.x.X.x.')
        s.perc('desk', b, 'stamp', '................|............X...', 4, 0.9)
        s.put(s['desk'], office('carriage'), b + 3, 10, 0.55)
        s.put(s['desk'], office('ding'), b + 3, 15, 0.35)
    for b in (A, A2):
        s.drums(b, 2, k='X.x..x..X..x..xx|X.x..x..X..x..x.|X.x..x..X..x..xx|X.xx.xX...x.x.x.')
        s.perc('type', b, 'type', 'x.xxx.xxx.xxx.xx', 8, 0.8)
    s.drums(B, 2, k='XXxX.xX.X..x..xx|XXxX.xX.X..x..x.|XXxX.xX.X..x..xx|X.xx.xX...xxx.xx')
    s.drums(B, 8, o='..x...x...x...x.')
    s.perc('type', B, 'type', 'xxx.xxx.xxx.xxxx', 8, 0.8)
    s.drums(A + 7, t='........1.2.3.4.')
    s.drums(A2 + 7, t='..........2.3.44')
    # half time
    s.gtr(D1, C1_C, 2)
    s.low(D1, C1_C.replace('o', 'O'), 2)
    s.drums(D1, 4, k='X.....xx.x..x...|X.....xx.xX...x.', s='........X.......|........X.....o.')
    s.drums(D1, 8, o='x...x...x...x...')
    s.drums(D1 + 3, t='..........2.3.44')
    s.drums(D1 + 7, t='......1.2.2.3.44')
    s.perc('desk', D1, 'stamp', '........X.......', 8)
    # climb
    s.gtr(D, C1_D)
    s.low(D, '|'.join(' '.join(f"{r}{'M' if i % 8 == 0 else 'm'}" for i in range(8)) + ' ' + ' '.join(f"{q}{'M' if i % 8 == 0 else 'm'}" for i in range(8)) for r, q in ((0, 0), (0, 1), (3, 3), (3, 1), (8, 8), (7, 7), (6, 6), (5, 3))))
    s.drums(D, 4, k='X...x...x...x...', s='............X...')
    s.drums(D + 4, k='X.x.x.x.x.x.x.x.|X.x.x.x.x.x.x.x.|xxxxxxxxxxxxxxxx|X...X...X.X.xxxx', s='....X.......X...|....X.......X...|x...x...x...x...|x.x.x.x.xxxxXXXX')
    s.drums(D, 8, h='x.x.x.x.x.x.x.x.')
    s.drums(D + 4, 3, r='x...x...x...x...')
    s.perc('type', D, 'key', 'x..x..x.x..x..x.', 8)
    s.sing(D, 'b5:4 a5:2 f#5:6 d5:4 e5:16 b5:4 a5:2 f#5:6 d5:4 e5:16')
    s.sing(D + 4, 'b5:4 a5:2 f#5:6 d5:4 e5:12 g5:4 f#5:16 e5:8 r:8')
    # breakdown
    s.gtr(E, C1_E + '|' + C1_E2)
    s.low(E, (C1_E + '|' + C1_E2).replace('d', 'O').replace('o', 'O'))
    s.drums(E, k='XX.X..XX.X..X.X.|XX.X..XX.X..X.X.|XX.X..XX.X..X.X.|XX.XX.XX.XX.X.X.|XX.X..XX.X..X.X.|XX.X..XX.X..X.X.|XX.X..XX.X..X.X.|X.......X.x.xxxx')
    s.drums(E, 2, s='....X.......X...|....X.......X...|....X.......X...|....X.......X.X.', st='trash')
    s.drums(E, 8, c='x...x...x...x...')
    s.perc('desk', E, 'stamp', '....X.......X...', 8, 0.9)
    s.perc('metal', E, 'stapler', '..x...x...x...x.', 8)
    for b in (D1 + 1, D1 + 5, E + 1, E + 5):
        s.put(s['desk'], office('lever', 1), b, 12, 0.7)
    for b in (B, A2, E):
        s.seq(b, '12M 12m 24m 12m 12m 13M 12m 12m 15M 12m 12m 13m 12M 12m 11m 12m', 8)
    s.sing(B, 'f#5:12 g5:4 f#5:12 d5:4 f#5:12 g5:4 b5:8 a5:4 g5:4', g=0.7)
    s.sing(B + 4, 'f#5:12 g5:4 f#5:6 a5:6 g5:4 f#5:12 g5:4 b5:8 c6:8', g=0.7)
    s.crash(A, A + 4, B, B + 4, D1, D1 + 4, D, D + 4, A2, A2 + 4, E, E + 4)
    s.chords([(0, 8, ['b2', 'f#3', 'c4']), (8, 8, ['b2', 'f#3', 'g3']), (16, 8, ['b2', 'd3', 'f#3', 'c4']), (24, 2, ['b2', 'f#3', 'd4']), (26, 2, ['d3', 'a3', 'f#4']), (28, 1, ['g3', 'd4', 'b4']), (29, 1, ['f#3', 'c#4', 'a#4']),
              (30, 1, ['f3', 'c4', 'a4']), (31, 1, ['e3', 'b3', 'g4']), (32, 8, ['b2', 'f#3', 'c4']), (40, 8, ['b2', 'f3', 'c4'])], cut=1500)
    return s.mixdown()


def ch1_calm():
    s = Calm(116, 48, seedname='ch1c')
    s.root = 35
    s.chords([(0, 8, ['b1', 'f#2', 'b2']), (8, 8, ['b1', 'g2', 'c3']), (16, 8, ['b1', 'f#2', 'd3']), (24, 4, ['d2', 'a2', 'f#3']), (28, 2, ['g2', 'd3', 'b3']), (30, 2, ['e2', 'b2', 'g3']), (32, 8, ['b1', 'f#2', 'c3']), (40, 8, ['b1', 'f2', 'c3'])], cut=700, att=2.5)
    s.chords([(4, 4, ['f#5']), (12, 4, ['g5']), (20, 4, ['f#5', 'c6']), (36, 4, ['f#5']), (44, 4, ['f5', 'c6'])], 'sine', 4000, att=5.0, det=14, g=0.12)
    for b in range(0, 24, 2):
        s.drone(b, '0M . . 0m . . 0m . . . . . . . . .|0M . . 0m . . 0m . . . . . 1m . . .')
    for b, r in ((24, 0), (25, 0), (26, 3), (27, 3), (28, 8), (29, 7), (30, 6), (31, 5)):
        s.drone(b, f'{r}M . . {r}m . . {r}m . . . {r}m . . . {r}m .')
    for b in range(32, 48, 2):
        s.drone(b, '0M . . 0m . . 0m . . . 0m . . . . .|0M . . 0m . . 0m . . . . . 1m . 0m .')
    s.heart(0, 'X..x............', 48)
    for b, g in ((8, 0.6), (16, 0.8), (32, 0.9), (40, 1.0)):
        s.seq(b, '12m . 12M . 12m 13m . 12m 15M . 12m . 12m . 11m .', 8, g)
    s.perc('tick', 0, 'tick', 'X...o...x...o...', 48)
    s.perc('type', 4, 'type', '..x.xx....x.x...|x.xx......xxx.x.|................|..xx.x..xx......', 5, hum=0.006)
    s.perc('type', 32, 'type', 'x.x.x.xx..x.x.xx|x.xx..x.x.xx.x..', 8, hum=0.004)
    d = s['desk']
    for b in (7, 15, 23, 39):
        s.put(d, office('carriage'), b, 8, 0.6)
        s.put(d, office('ding'), b, 14, 0.4)
    for b in (0, 8, 16, 32, 40):
        s.put(d, office('drawer'), b, 0, 0.9)
    for b in range(3, 48, 8):
        s.put(d, office('lever', b % 3), b, 8, 0.5)
    for b in range(2, 48, 4):
        s.put(d, office('steam'), b, 12, 0.15)
    for b in (16, 20, 40, 44):
        s.put(d, office('stamp', 1), b, 8, 0.5)
    s.ep(8, MOTIF)
    s.ep(24, 'b5:2 a5:1 f#5:3 d5:2 e5:12 r:12 b5:2 a5:1 f#5:3 d5:2 e5:8 r:4 d5:2 f#5:10')
    s.ep(40, 'b5:2 a5:1 f#5:3 d5:2 e5:4', 0.5, 0.6)
    s.pl(0, 'b2:3 f#3:3 c4:10 b2:3 f#3:3 b3:10')
    s.pl(16, 'b2:3 f#3:3 c4:10 b2:3 f#3:3 d4:10 b2:3 f#3:3 f4:10 e4:8 c4:8')
    s.pl(32, 'b2:3 f#3:3 c4:10 b2:3 f#3:3 b3:10 b2:3 f#3:3 f4:10 e4:8 c4:8')
    return s.mixdown()


track('ch1_calm')(ch1_calm)
track('ch1_fight')(ch1_fight)


# ----------------------------------------------------------- chapter II
# A, 104, in twelve. Sludge: a pump that limps, pipes hit with other pipes.

C2_A = """0o - - - - 0m 0m . 0m 3o - 1o
| 0o - - - - 0m 0m . 0m 6o - 5o
| 0o - - - - 0m 0m . 0m 3o - 1o
| 7o - - 6o - - 3o - - 1o - 0m"""
C2_B = """0m . 0m 0m . 0m 3o - 3m 1o - 0m
| 0m . 0m 0m . 0m 6d - - 5o - -
| 0m . 0m 0m . 0m 3o - 3m 1o - 0m
| 0m 0m 0m . 0m 0m 8o - 7o 6d - -"""
C2_C = """0o - - - - - - - - - 0m 0m
| 1o - - - - - - - - 0m 0m 0m
| 0o - - - - - - - - - 0m 0m
| 6o - - - - - 5o - - 3o - -"""
C2_D = """0o - - - - - - - 0m 0m . 0m
| 8o - - - - - - - 8m 8m . 8m
| 3o - - - - - - - 3m 3m . 3m
| 10o - - - - - 7o - - - - -"""
C2_E = """0m . . 0m . 0m . . 0m 0m . .
| 0m . . 0m . 0m . . 6d - - -
| 0m . . 0m . 0m . . 0m 0m . .
| 1o - - - - - 0m 0m 0m 0m 0m 0m"""


def ch2_fight():
    s = Band(104, 44, seedname='ch2f')
    s.root = 33
    A, B, X, D, A2, E = 0, 8, 16, 24, 32, 40
    up = lambda q: q.replace('d', 'O').replace('o', 'O')
    s.gtr(A, C2_A, 2)
    s.low(A, up(C2_A), 2)
    s.gtr(B, C2_B, 2)
    s.low(B, up(C2_B), 2)
    s.gtr(X, C2_C, 2)
    s.low(X, up(C2_C), 2)
    s.gtr(D, C2_D, 2)
    s.low(D, up(C2_D), 2)
    s.gtr(A2, C2_A + '|' + C2_B)
    s.low(A2, up(C2_A + '|' + C2_B))
    s.gtr(E, C2_E)
    s.low(E, up(C2_E))
    for b in (A, A2):
        s.drums(b, 4, k='X....xX..x..|X....xX.x..x', s='...X.....X..|...X.....X.o')
        s.drums(b, 8, o='x..x..x..x..')
    s.drums(B, 4, k='X.xx.x..xX.x|X.xx.xX..X..', s='...X.....X..|...X.....X..')
    s.drums(B, 8, h='x.xx.xx.xx.x', r='X..x..x..x..')
    s.drums(X, 4, k='X.........xx|X.....x..xxx', s='......X.....|......X.....', st='trash')
    s.drums(X, 8, c='x..x..x..x..')
    s.drums(D, 4, k='X....x..x.x.|X....xx.x.x.', s='...X.....X..|...X.....X..')
    s.drums(D, 8, r='x..x..x..x..')
    s.drums(E, 2, k='X..x.x..xx..|X..x.x..X...', s='......X.....|......X.....', st='trash')
    s.drums(E, 4, c='x.....x.....')
    for b, t in ((A + 7, '......1.12.3'), (B + 7, '...1.12.23.4'), (X + 3, '......2.23.4'), (X + 7, '1..2..3..444'), (D + 7, '......1.23.4'), (A2 + 7, '...1.12.23.4'), (E + 3, '1.12.23.3444')):
        s.drums(b, t=t)
    # iron
    s.perc('metal', A, 'anvil', '......X.....|............|......X..x..|............', 2, 0.8)
    s.perc('metal', B, 'pipe', 'x..x.x..x...|..x..x..x.x.', 4, 0.7)
    s.perc('metal', X, 'anvil', '......X.....', 8, 1.0)
    s.perc('metal', A2, 'pipe', 'x..x.x..x...|..x..x..x.x.', 4, 0.7)
    s.perc('metal', E, 'pipe', 'x..x.x..xx..', 4, 1.0)
    s.perc('desk', X, 'stamp', '......X.....', 8, 0.9)
    s.perc('desk', D, 'drawer', 'X...........', 8, 0.8)
    s.perc('desk', B, 'steam', '..........x.|............', 4, 0.6)
    s.perc('desk', E, 'stamp', '......X.....', 4, 1.0)
    s.perc('type', D, 'key', 'x.xx.xx.xx.x', 8, 0.8)
    s.seq(B, '12M 12m 12m 15m 12m 12m 13M 12m 12m 11m 12m 12m', 8)
    s.seq(A2 + 4, '12M 12m 12m 15m 12m 12m 13M 12m 12m 11m 12m 12m', 4)
    # the motif in A, long and drowned
    s.sing(D, 'a5:5.333 g5:2.667 e5:5.333 c5:2.667 d5:16 e5:5.333 g5:2.667 e5:5.333 c5:2.667 d5:10.667 b4:5.333')
    s.sing(D + 4, 'a5:5.333 g5:2.667 e5:5.333 c5:2.667 f5:16 e5:5.333 d5:2.667 c5:5.333 e5:2.667 d5:10.667 b4:5.333')
    s.sing(X, 'e5:16 f5:16 e5:16 d#5:8 d5:8 e5:16 f5:16 a5:16 g#5:8 g5:8', 'square', 0.35)
    s.crash(0, 4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 42)
    s.chords([(0, 8, ['a2', 'e3', 'bb3']), (8, 8, ['a2', 'e3', 'c4']), (16, 1, ['a2', 'e3', 'c4']), (17, 1, ['bb2', 'f3', 'd4']), (18, 1, ['a2', 'e3', 'c4']), (19, 1, ['eb3', 'bb3', 'g4']), (20, 1, ['a2', 'e3', 'c4']), (21, 1, ['bb2', 'f3', 'd4']), (22, 1, ['a2', 'e3', 'c4']), (23, 1, ['eb3', 'bb3', 'g4']),
              (24, 1, ['a2', 'e3', 'c4']), (25, 1, ['f2', 'c4', 'a4']), (26, 1, ['c3', 'g3', 'e4']), (27, 1, ['g2', 'd4', 'b4']), (28, 1, ['a2', 'e3', 'c4']), (29, 1, ['f2', 'c4', 'a4']), (30, 1, ['c3', 'g3', 'e4']), (31, 1, ['g2', 'd4', 'b4']), (32, 8, ['a2', 'e3', 'bb3']), (40, 4, ['a2', 'eb3', 'bb3'])], cut=1300)
    return s.mixdown(duck=(0.65, 0.1), bass=0.33, metal=0.42, lead=0.17, room=(1.2, 0.35), hall=(3.2, 0.35))


def ch2_calm():
    s = Calm(104, 44, seedname='ch2c')
    s.root = 33
    s.chords([(0, 8, ['a1', 'e2', 'a2']), (8, 8, ['a1', 'e2', 'c3']), (16, 4, ['a1', 'f2', 'bb2']), (20, 4, ['a1', 'e2', 'c3']), (24, 2, ['a1', 'e2', 'c3']), (26, 2, ['c2', 'g2', 'e3']), (28, 2, ['f2', 'c3', 'a3']), (30, 2, ['g2', 'd3', 'b3']), (32, 8, ['a1', 'e2', 'bb2']), (40, 4, ['a1', 'eb2', 'bb2'])], cut=600, att=3.0)
    s.chords([(6, 3, ['e5', 'bb5']), (14, 3, ['e5']), (22, 2, ['c5', 'b5']), (36, 4, ['e5', 'bb5'])], 'sine', 3000, att=4.0, det=18, g=0.12)
    for b in range(0, 24, 2):
        s.drone(b, '0M . . . . 0m 0m . . . . .|0M . . . . 0m 0m . . 1m . .')
    for b, r in ((24, 0), (25, 0), (26, 3), (27, 3), (28, 8), (29, 8), (30, 10), (31, 7)):
        s.drone(b, f'{r}M . . . . {r}m {r}m . . . . {r}m')
    for b in range(32, 44, 2):
        s.drone(b, '0M . . . . 0m 0m . . . . 0m|0M . . . . 0m 0m . . 6m . 5m')
    s.heart(0, 'X....x......', 44)
    s.perc('metal', 0, 'pipe', '............|......x.....|............|......x..o..', 11, 0.9, 0.004)
    s.perc('metal', 8, 'anvil', '............|............|............|.........o..', 9, 0.6)
    s.perc('desk', 0, 'steam', '.........x..|............', 22, 0.35)
    s.perc('desk', 0, 'drawer', 'X...........|............|............|............', 11, 0.8)
    s.perc('tick', 0, 'relay', 'x.....o.....', 44, 0.5)
    s.seq(16, '12m . . 12m . 13m . . 12m . 11m .', 8, 0.8)
    s.seq(32, '12m . 12m 15m . 12m 13m . 12m 11m . 12m', 12, 0.9)
    # drips: high plucks, falling at random over the same scale as the riff
    d = s['pluck']
    seed('drips')
    for k in range(70):
        add(d, unit(bubble(float(mtof(R.choice([81, 84, 88, 91, 93, 94]))), 0.05, 0.5, 0.35)), R.integers(0, s.n), rnd(0.05, 0.4), circ=True)
    s.pl(4, 'a2:5.333 e3:2.667 bb3:8 a2:5.333 e3:2.667 a3:8')
    s.pl(12, 'a2:5.333 e3:2.667 c4:8 a2:5.333 e3:2.667 b3:8')
    s.pl(36, 'a2:5.333 e3:2.667 bb3:8 a2:5.333 e3:2.667 a3:8')
    s.ep(24, 'a5:5.333 g5:2.667 e5:5.333 c5:2.667 d5:16 r:8 e5:2.667 g5:5.333 e5:16')
    s.ep(28, 'a5:5.333 g5:2.667 e5:5.333 c5:2.667 d5:24')
    return s.mixdown(room=(1.6, 0.25), hall=(4.5, 0.3))


track('ch2_calm')(ch2_calm)
track('ch2_fight')(ch2_fight)
