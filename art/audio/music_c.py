"""Chapter V, the Uninsurable, and everything quiet."""
from band import *
from music_b import up, pump
from tracks import track

# ------------------------------------------------------------ chapter V
# G sharp, 100, half time. The inside of the machine: an organ, a kit the size of
# a loading bay, and gears that count in threes against the four.

C5_A = """0o - - - - - - - - - - - 0m 0m . 0m
| 0o - - - - - - - 1o - - - 0m . 0m .
| 0o - - - - - - - - - - - 0m 0m . 0m
| 6d - - - 5o - - - 3o - - - 1o - - -"""
C5_B = """0m . . 0m . . 0m . . 0m . . 0m . . 0m
| . . 0m . . 0m . . 0m . . 0m . . 6d -
| 0m . . 0m . . 0m . . 0m . . 0m . . 0m
| . . 3o - - 3o - - 5o - - 5o - - 6d -"""
C5_C = """0o - - - - - - - - - - - - - 0m 0m
| 3o - - - - - - - - - - - - - 3m 3m
| 5o - - - - - - - - - - - - - 5m 5m
| 6d - - - - - - - - - - - 6m 6m 6m 6m
| 8o - - - - - - - - - - - - - 8m 8m
| 7o - - - - - - - - - - - - - 7m 7m
| 5o - - - - - - - 3o - - - - - - -
| 1o - - - - - - - 7j - - - 7m 7m 7m 7m"""
C5_D = """0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 3o - 1o -
| 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 6o - 5o -
| 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 3o - 1o -
| 8o - 8m 8m 7o - 7m 7m 5o - 5m 5m 3o - 1o -"""
CH5C = [(0, ['g#2', 'd#3', 'b3']), (1, ['b2', 'f#3', 'd#4']), (2, ['c#3', 'g#3', 'e4']), (3, ['d3', 'g#3', 'f4']), (4, ['e3', 'b3', 'g#4']), (5, ['d#3', 'a#3', 'f#4']), (6, ['c#3', 'g#3', 'e4']), (7, ['a2', 'e3', 'c#4'])]


def ch5_fight():
    s = Band(100, 40, seedname='ch5f')
    s.root = 32
    A, B, X, D, E = 0, 8, 16, 24, 32
    s.gtr(A, C5_A, 2)
    s.low(A, up(C5_A), 2)
    s.gtr(B, C5_B, 2)
    s.low(B, up(C5_B), 2)
    s.gtr(X, C5_C)
    s.low(X, up(C5_C))
    s.gtr(D, C5_D, 2)
    s.low(D, up(C5_D), 2)
    s.gtr(E, C5_A + '|' + C5_C.split('|', 4)[4])
    s.low(E, up(C5_A + '|' + C5_C.split('|', 4)[4]))
    for b in (A, E):
        s.drums(b, 4, k='X.....x.....X.XX|X.....x.X...x.x.', s='........X.......', st='trash')
        s.drums(b, 8, c='x...x...x...x...')
    s.drums(B, 2, k='X..x..x..x..x..x|..x..x..x..x..x.|X..x..x..x..x..x|..X..X..X..X..X.', s='........X.......|........X.......|........X.......|........X...X.XX', st='trash')
    s.drums(B, 8, r='x...x...x...x...')
    s.drums(X, 4, k='X.....x.x.....xx|X.....x.x...x.xx', s='........X.......')
    s.drums(X, 8, o='x...x...x...x...')
    s.drums(D, 2, k='XXXXXXXXXXXXXXXX|XXXXXXXXXXXXXXXX|XXXXXXXXXXXXXXXX|XxxxXxxxXxxxX.X.', s='....X.......X...|....X.......X...|....X.......X...|....X.......X.XX')
    s.drums(D, 8, r='x.x.x.x.x.x.x.x.')
    for b, t in ((A + 3, '........1.2.3.44'), (A + 7, '1.1.2.2.3.3.4444'), (B + 7, '........1.12.234'), (X + 3, '........2.2.3.44'), (X + 7, '....1.1.2.2.3344'), (D + 7, '........1.2.3.44'), (E + 3, '........1.2.3.44'), (E + 7, '1.1.2.2.3.3.4444')):
        s.drums(b, t=t)
    # gears: a wheel of three and a wheel of five turning inside the bar
    for k in range(s.bars * 16 // 3 + 1):
        s.put(s['metal'], office('key', k % 3), 0, 3 * k, 0.7)
    for k in range(s.bars * 16 // 5):
        s.put(s['type'], office('relay', k % 3), 0, 5 * k, 0.8)
    s.perc('metal', A, 'anvil', '........X.......', 8, 0.9)
    s.perc('metal', E, 'anvil', '........X.......', 8, 0.9)
    s.perc('desk', X, 'stamp', '........X.......', 8, 1.0)
    s.perc('desk', E, 'stamp', '........X.......', 8, 1.1)
    s.perc('desk', B, 'lever', '........x.......', 8, 0.8)
    s.perc('type', D, 'type', 'xxxxxxxxxxxxxxxx', 8, 0.8)
    # organ: chorale over the climb, clusters under the riff
    for b in (A, E):
        s.organ(b, 'g#2:28 a2:4 g#2:16 d3:8 b2:8 ', (0, 7, 12, 15), 0.5)
    s.organ(A + 4, 'g#2:28 a2:4 g#2:16 d3:8 b2:8 ', (0, 7, 12, 15, 24), 0.5)
    for b0 in (X,):
        for q, ms in CH5C:
            for m in ms:
                s.organ(b0 + q, f'{m}:16', (0, 12), 0.38)
    for q, ms in CH5C[4:]:
        for m in ms:
            s.organ(E + q, f'{m}:16', (0, 12), 0.4)
    s.organ(D, 'g#4:4 a4:4 g#4:4 b4:4 g#4:4 a4:4 d5:4 c#5:4 g#4:4 a4:4 g#4:4 b4:4 e5:4 d#5:4 c#5:4 b4:4 ' * 2, (0, -12), 0.5, 1.0)
    s.sing(X, 'g#5:4 f#5:2 d#5:6 b4:4 d#5:4 f#5:8 d#5:4 e5:4 g#5:8 e5:4 f5:8 g#5:8 b5:4 g#5:2 e5:6 g#5:4 a#5:8 f#5:8 g#5:4 e5:4 c#5:4 e5:4 a5:8 g#5:4 g5:4')
    s.sing(E + 4, 'g#5:4 f#5:2 d#5:6 b4:4 c#5:16 g#5:4 f#5:2 d#5:6 b4:4 a4:8 g#4:8')
    s.sing(B, 'd#5:15 r:1 e5:14 d5:2 d#5:15 r:1 f#5:6 g#5:6 a5:4 d#5:15 r:1 e5:14 d5:2 b5:15 r:1 a5:6 g#5:6 g5:4', 'square', 0.4)
    s.choir([(16 + q, 1, [m for m in ms[1:]] + [ms[0][:-1] + '4']) for q, ms in CH5C] + [(36 + q - 4, 1, [m for m in ms[1:]] + [ms[0][:-1] + '4']) for q, ms in CH5C[4:]] + [(0, 8, ['g#3', 'd#4', 'a4']), (32, 4, ['g#3', 'd#4', 'a4'])], 0.7)
    s.crash(0, 2, 4, 6, 8, 12, 16, 17, 18, 19, 20, 21, 22, 23, 24, 28, 32, 34, 36, 37, 38, 39)
    s.chords([(0, 8, ['g#2', 'd#3', 'a3']), (8, 8, ['g#2', 'd3', 'a3']), (24, 8, ['g#2', 'd#3', 'a3'])], cut=1300)
    return s.mixdown(duck=(0.65, 0.11), organ=0.36, metal=0.3, room=(1.6, 0.3), hall=(4.0, 0.3), bass=0.3, snare=1.05)


def ch5_calm():
    s = Calm(100, 40, seedname='ch5c')
    s.root = 32
    s.drone(0, '|'.join(['0M . . . . . . . . . . . 0m . . 0m|0M . . . . . . . 1m . . . 0m . . .'] * 8))
    s.heart(0, 'X...........x...', 40)
    for k in range(s.bars * 16 // 3 + 1):
        s.put(s['metal'], office('key', k % 3), 0, 3 * k, 0.35 + 0.25 * (k % 4 == 0))
    for k in range(s.bars * 16 // 5):
        s.put(s['type'], office('relay', k % 3), 0, 5 * k, 0.35)
    for k in range(s.bars * 16 // 7):
        s.put(s['tick'], office('tick', k % 3), 0, 7 * k, 0.8)
    s.perc('desk', 0, 'lever', '................|........x.......', 20, 0.5)
    s.perc('metal', 0, 'pipe', '................|................|................|........x.......', 10, 0.8)
    s.perc('desk', 16, 'drawer', 'X...............', 8, 0.7)
    s.organ(0, 'g#2:64 g#2:32 a2:16 g#2:16', (0, 7), 0.4, 0.2)
    s.organ(8, 'g#2:32 d3:32 g#2:32 c#3:16 b2:16', (0, 7), 0.4, 0.2)
    for q, ms in CH5C:
        for m in ms:
            s.organ(16 + q, f'{m}:16', (0,), 0.4, 0.15)
    s.organ(24, 'g#2:64 a2:32 g#2:32 g#2:64 a2:32 g#2:32', (0, 6), 0.35, 0.3)
    s.chords([(0, 16, ['g#1', 'd#2', 'a2'])] + [(16 + q, 1, ms) for q, ms in CH5C] + [(24, 16, ['g#1', 'd2', 'a2'])], cut=650, att=1.5)
    s.choir([(4, 4, ['g#3', 'd#4', 'a4']), (12, 4, ['g#3', 'd4', 'a4'])] + [(16 + q, 1, ms[1:]) for q, ms in CH5C] + [(28, 4, ['g#3', 'd#4', 'a4']), (36, 4, ['a3', 'd#4', 'g#4'])], 0.4, 1.2)
    s.ep(16, 'g#5:4 f#5:2 d#5:6 b4:4 d#5:16 r:32 b5:4 g#5:2 e5:6 g#5:4 a#5:16 r:32')
    s.ep(2, 'g#5:4 f#5:2 d#5:6 b4:4 c#5:16', 0.5, 0.7)
    s.ep(34, 'g#5:4 f#5:2 d#5:6 r:20', 0.45, 0.7)
    s.pl(8, 'g#2:6 d#3:6 a3:20 g#2:6 d#3:6 b3:20 g#2:6 d3:6 a3:20 g#2:16 a2:16', 2.0)
    s.pl(24, 'g#2:6 d#3:6 a3:20 g#2:6 d#3:6 b3:20 g#2:6 d3:6 a3:20 g#2:16 a2:16', 2.0)
    s.seq(24, '12M . . 12m . . 13m . . 12m . . 15M . . 12m|. . 12m . . 11m . . 12M . . 13m . . 12m .', 8, 0.8)
    for b in range(16, 40):
        r = {16: 0, 17: 3, 18: 5, 19: 6, 20: 8, 21: 7, 22: 5, 23: 1}.get(b, 0)
        s.drone(b, f'{r}M . . . . . {r}m . . . . . {r}m . . {r}m')
    return s.mixdown(room=(2.0, 0.25), hall=(5.0, 0.3), organ=0.22)


track('ch5_calm')(ch5_calm)
track('ch5_fight')(ch5_fight)


# ------------------------------------------------------ the Uninsurable, 1
# F sharp, 132. Three gates. Riffs of seven laid across bars of four, so the
# downbeat is never where it was.

def across(cell, bars):
    """Repeat a cell over whole bars, cutting it off at the end."""
    c = cell.split()
    n = bars * 16
    q = (c * (n // len(c) + 1))[:n]
    return '|'.join(' '.join(q[i:i + 16]) for i in range(0, n, 16))


def glue_bars(text):
    """riff() reads bar by bar; a '-' at the start of a bar would be lost, so turn it
    into a short restrike of nothing."""
    return '|'.join(' '.join('.' if (i == 0 and t == '-') else t for i, t in enumerate(b.split())) for b in text.split('|'))


F1_A = glue_bars(across('0m 0m . 0m 3o - - 0m 0m . 1o - - -', 3)) + '|0m 0m 0m 0m 6d - - 0m 5o - - 0m 3o - 1o -'
F1_B = glue_bars(across('0m 0m 0m 6d - 5o -', 3)) + '|8o - - 7o - - 6o - - 5o - - 3o - 1o -'
F1_C = """0t - - - - - - - - - - - - - - -
| 1t - - - - - - - - - - - - - - -
| 3t - - - - - - - - - - - - - - -
| 6t - - - - - - - 5t - - - - - - -
| 8t - - - - - - - - - - - - - - -
| 7t - - - - - - - - - - - - - - -
| 6t - - - - - - - 3t - - - - - - -
| 1t - - - - - - - 1m 1m 3m 3m 5m 5m 6m 6m"""
F1_D = """0o - - - - . 0m 0m . . 0m . 6d - - -
| 0o - - - - . 0m 0m . . 0m . 1o - - -
| 0o - - - - . 0m 0m . . 0m . 6d - - -
| 8o - - - 7o - - - 11o - - - 10o - - -"""
F1CH = [(0, ['f#2', 'c#3', 'a3']), (1, ['g2', 'd3', 'b3']), (2, ['a2', 'e3', 'c#4']), (3, ['c3', 'f#3', 'eb4']), (4, ['d3', 'a3', 'f#4']), (5, ['c#3', 'g#3', 'e4']), (6, ['c3', 'f#3', 'eb4']), (7, ['g2', 'd3', 'b3'])]


def boss_final_1():
    s = Band(132, 52, seedname='bf1')
    s.root = 30
    A, B, X, D, A2, B2, O = 0, 8, 16, 24, 32, 40, 48
    for b in (A, A2):
        s.gtr(b, F1_A, 2)
        s.low(b, up(F1_A), 2)
        s.drums(b, 2, k=across('X x . x X . . x x . X . . .', 3).replace(' ', '') + '|X.xxX..xX..xX.X.', s='....X.......X...|....X.......X...|....X.......X...|....X.......X.XX')
        s.drums(b, 8, o='x...x...x...x...', h='..x...x...x...x.')
    for b in (B, B2):
        s.gtr(b, F1_B, 2)
        s.low(b, up(F1_B), 2)
        s.drums(b, 2, k='XXXXXXXXXXXXXXXX|XXXXXXXXXXXXXXXX|XXXXXXXXXXXXXXXX|X..X..X..X..X.X.', s='....X.......X...|....X.......X...|....X.......X...|X..X..X..X..X.X.')
        s.drums(b, 8, r='x.x.x.x.x.x.x.x.')
    s.gtr(X, F1_C)
    s.low(X, pump(0, 1, 3, '6/5', 8, 7, '6/3', '1/5'))
    s.drums(X, 7, k='X.xxX.xxX.xxX.xx', s='........X.......')
    s.drums(X + 7, k='X.x.X.x.XXXXXXXX', s='x...x...x.x.xxXX')
    s.drums(X, 8, o='x...x...x...x...')
    s.gtr(D, F1_D, 2)
    s.low(D, up(F1_D), 2)
    s.drums(D, 2, k='X.....xx..x.X...|X.....xx..x.X.xx|X.....xx..x.X...|X...X...X...X.X.', s='........X.......|........X.......|........X.......|........X.....XX', st='trash')
    s.drums(D, 8, c='x...x...x...x...')
    s.gtr(O, '0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m 0m|1m 1m 1m 1m 1m 1m 1m 1m 3m 3m 3m 3m 3m 3m 3m 3m|5m 5m 5m 5m 6m 6m 6m 6m 7m 7m 7m 7m 8m 8m 8m 8m|11d - - - - - - - - - - - . . . .')
    s.low(O, '0M 0m 0m 0m 0M 0m 0m 0m 0M 0m 0m 0m 0M 0m 0m 0m|1M 1m 1m 1m 1M 1m 1m 1m 3M 3m 3m 3m 3M 3m 3m 3m|5M 5m 5m 5m 6M 6m 6m 6m 7M 7m 7m 7m 8M 8m 8m 8m|11O - - - - - - - - - - - . . . .')
    s.drums(O, k='X...X...X...X...|X.X.X.X.X.X.X.X.|XXXXXXXXXXXXXXXX|X...............', s='x...x...x...x...|x.x.x.x.x.x.x.x.|xxxxxxxxXXXXXXXX|X.......XX..XXXX', t='................|................|................|....1.2.3.4.....')
    for b, t in ((A + 7, '........1.1.2.34'), (B + 7, '..........3.4.4.'), (D + 3, '........1.12.234'), (D + 7, '....1.12.23.3444'), (A2 + 7, '........1.1.2.34')):
        s.drums(b, t=t)
    s.perc('desk', D, 'stamp', '........X.......', 8, 1.0)
    s.perc('metal', D, 'anvil', '................|............X...', 4, 1.0)
    s.perc('metal', A2, 'rivet', '..x...x...x...x.', 8, 0.7)
    s.perc('type', 0, 'relay', across('x o o x o o x', 48).replace(' ', '').replace('||', '|'), 1, 0.9)
    s.perc('desk', X, 'drawer', 'X...............', 8, 0.8)
    s.organ(A, 'f#3:28 g3:4 f#3:16 c4:8 a3:8 ' * 2, (0, 7), 0.45, 1.0)
    s.organ(A2, 'f#3:28 g3:4 f#3:16 c4:8 a3:8 ' * 2, (0, 7, 12), 0.45, 1.0)
    for q, ms in F1CH:
        for m in ms:
            s.organ(X + q, f'{m}:16', (0, 12), 0.36)
    s.organ(D, 'f#4:12 c4:4 f#4:12 g4:4 f#4:12 c4:4 d5:4 c#5:4 f5:4 e5:4 ' * 2, (0, -12, -5), 0.5, 1.0)
    s.choir([(X + q, 1, ms[1:] + [ms[0][:-1] + '4']) for q, ms in F1CH] + [(D, 8, ['f#3', 'c#4', 'g4']), (O, 4, ['f#3', 'c4', 'f4'])], 0.75)
    for b in (B, B2):
        s.sing(b, 'f#5:7 c6:7 b5:7 f#5:7 c6:7 b5:7 a5:6 d6:3 c#6:3 c6:3 b5:3 a5:2 g5:2 f#5:7 c6:7 b5:7 f#5:7 e6:7 d6:7 c6:6 d6:3 c#6:3 c6:3 b5:3 a5:2 g5:2', g=0.8)
    s.sing(X, 'c#5:16 d5:16 e5:16 f#5:8 eb5:8 f#5:16 g#5:16 a5:8 f#5:8 b5:8 g5:8', g=0.9)
    # it knows the tune. It has had her on file for nine years
    s.sing(A2 + 4, 'f#5:4 e5:2 c#5:6 a4:4 b4:16 f#5:4 e5:2 c#5:6 a4:4 c5:8 a4:8', 'square', 0.6)
    for b in (A, A2, B2):
        s.seq(b, '12M 12m 24m 12m 13m 12m 15m 12M 12m 18m 12m 13m 12m 11m 12m 17m', 8)
    s.crash(0, 4, 8, 12, 16, 18, 20, 22, 24, 26, 28, 30, 32, 36, 40, 44, 48, 51)
    s.chords([(0, 8, ['f#2', 'c#3', 'g3']), (8, 8, ['f#2', 'c3', 'g3']), (24, 8, ['f#2', 'c#3', 'g3']), (32, 8, ['f#2', 'c#3', 'g3']), (40, 12, ['f#2', 'c3', 'f3'])], cut=1500)
    return s.mixdown(target=-15.5, duck=(0.7, 0.06), organ=0.3, room=(1.3, 0.32), hall=(3.4, 0.35), bass=0.31)


track('boss_final_1')(boss_final_1)


# ------------------------------------------------------ the Uninsurable, 2
# E, 112. The band has not changed its mind, but the tune has arrived, and now the
# chords belong to it: C, D, E minor, G. In the last eight bars it lands on G.

F2_A = """0o - - 0m 0m . 0m 0m . 0m 3o - 5o - 0m 0m
| 0o - - 0m 0m . 0m 0m . 0m 7o - 6o - 5o -
| 0o - - 0m 0m . 0m 0m . 0m 3o - 5o - 0m 0m
| 8o - - 8m 8m . 8m 8m 10o - - 10m 10m . 10m 10m"""
F2_CH = """8o - - - 8m 8m 8m 8m 10o - - - 10m 10m 10m 10m
| 0o - - - 0m 0m 0m 0m 7o - - - 7m 7m 7m 7m
| 8o - - - 8m 8m 8m 8m 10o - - - 10m 10m 10m 10m
| 3o - - - 3m 3m 3m 3m 3o - - - 7o - 7m 7m
| 8o - - - 8m 8m 8m 8m 5o - - - 5m 5m 5m 5m
| 8n - - - 8m 8m 8m 8m 8n - - - 8m 8m 8m 8m
| 10o - - - 10m 10m 10m 10m 10o - - - 10m 10m 10m 10m"""
F2_END1 = '|3o - - - 3m 3m 3m 3m 7j - - - 11o - 7m 7m'
F2_END2 = '|3o - - - 3m 3m 3m 3m 3o - - - - - - -'
TUNE = 'e5:2 d5:1 b4:3 g4:2 a4:8 r:4 b4:2 c5:2 d5:4 b4:4 e5:2 d5:1 b4:3 g4:2 a4:8 r:4 g4:2 a4:2 b4:8 e5:2 d5:1 b4:3 g4:2 c5:8 r:4 c5:2 b4:2 a4:4 g4:4 a4:6 b4:2 c5:4 f#4:4 '
T1, T2 = TUNE + 'g4:8 b4:4 d#5:4', TUNE + 'g4:16'
CHORDS2 = [(0, .5, ['c3', 'g3', 'e4', 'b4']), (.5, .5, ['d3', 'a3', 'f#4']), (1, .5, ['e3', 'b3', 'g4']), (1.5, .5, ['b2', 'f#3', 'd4']), (2, .5, ['c3', 'g3', 'e4']), (2.5, .5, ['d3', 'a3', 'f#4']), (3, 1, ['g2', 'd3', 'b3', 'g4']), (4, .5, ['c3', 'g3', 'e4']), (4.5, .5, ['a2', 'e3', 'c4', 'g4']), (5, 1, ['c3', 'g3', 'eb4', 'a4']), (6, 1, ['d3', 'a3', 'c4', 'f#4'])]
E1 = [(7, .5, ['g2', 'd3', 'b3']), (7.5, .5, ['b2', 'f#3', 'd#4'])]
E2 = [(7, 1, ['g2', 'd3', 'b3', 'g4'])]


def shift(ch, b):
    return [(b + q, L, ms) for q, L, ms in ch]


def octave(t, k=12):
    """Move a melody line by k semitones."""
    out = []
    for w in t.split():
        a, L = w.split(':')
        out.append(w if a == 'r' else f'{note(a) + k}:{L}')
    return ' '.join(out)


def boss_final_2():
    s = Band(112, 48, seedname='bf2')
    s.root = 28
    A, B, X, D, E, F = 0, 8, 16, 24, 32, 40
    for b in (A, D):
        s.gtr(b, F2_A, 2)
        s.low(b, up(F2_A), 2)
        s.drums(b, 2, k='X..xx.xx.x..X.xx|X..xx.xx.xX.X.X.|X..xx.xx.x..X.xx|X..xx.xxX..xx.xx', s='....X.......X...|....X.......X..o|....X.......X...|....X.......X.XX')
        s.drums(b, 8, o='x...x...x...x...', h='..x...x...x...x.')
        s.seq(b, '12M 12m 24m 12m 15m 12m 12m 24M 12m 12m 15m 12m 17M 12m 15m 14m', 8)
    # B: the machine stops to listen. Piano alone over one held chord a bar
    lp = lambda b, t, v, g: s.melody(s['keys'], b, t, lambda m, d, p: epiano(m, d, v), g)
    lp(B, octave(T1), 0.75, 1.3)
    s.gtr(B, '0o - - - - - - - - - - - - - - -|. . . . . . . . . . . . . . . .|8o - - - - - - - 10o - - - - - - -|3o - - - - - - - - - - - - - - -|8o - - - - - - - 5o - - - - - - -|8n - - - - - - - - - - - - - - -|10t - - - - - - - - - - - - - - -|10t - - - - - - - 7t - - - 7t - 7t -')
    s.low(B, '8O - - - - - - - 10O - - - - - - -|0O - - - - - - - 7O - - - - - - -|8O - - - - - - - 10O - - - - - - -|3O - - - - - - - - - - - - - - -|8O - - - - - - - 5O - - - - - - -|8O - - - - - - - - - - - - - - -|' + pump(10, '3/7'))
    s.drums(B, k='X...............|................|X...............|........x.x.....|X.......x.......|X.......x.......|X...X...X...X...|X.X.X.X.XXXXXXXX', s='................|................|................|................|........x.......|........x.......|x...x...x...x...|x.x.x.x.xxxxXXXX')
    s.perc('type', B, 'tick', 'x...x...x...x...', 6, 1.0)
    # choruses
    for b, end, tune in ((X, F2_END1, T1), (E, F2_END1, T1), (F, F2_END2, T2)):
        s.gtr(b, F2_CH + end)
        s.low(b, up((F2_CH + end)))
        s.sing(b, octave(tune), g=1.0)
        s.organ(b, tune, (0,), 0.35, 0.8)
        s.chords(shift(CHORDS2, b) + shift(E2 if end is F2_END2 else E1, b), cut=2600, att=0.08)
        s.choir(shift([(q, L, ms[1:]) for q, L, ms in CHORDS2], b) + shift(E2 if end is F2_END2 else E1, b), 0.6, 0.1)
        s.drums(b, 8, r='x.x.x.x.x.x.x.x.')
    s.drums(X, 4, k='X..xx...X..xx.xx|X..xx...X.xxx.x.', s='....X.......X...')
    s.drums(E, 4, k='XxxxXxxxXxxxXxxx', s='....X.......X...|....X.......X.oo')
    s.drums(F, 7, k='XxxxXxxxXxxxXxxx', s='..X...X...X...X.')
    s.drums(F + 7, k='X.......X.......', s='X.......X..X..XX', t='....1.2.3.4.....')
    # harmony a third under and the bells of a thousand desk phones on top
    s.sing(E, 'c6:2 b5:1 g5:3 e5:2 f#5:8 r:4 g5:2 a5:2 b5:4 f#5:4 c6:2 b5:1 g5:3 e5:2 f#5:8 r:4 d5:2 f#5:2 g5:8 c6:2 b5:1 g5:3 e5:2 a5:8 r:4 a5:2 g5:2 eb5:4 eb5:4 f#5:6 g5:2 a5:4 d5:4 d5:8 f#5:4 a5:4', g=0.7)
    s.sing(F, 'c6:2 b5:1 g5:3 e5:2 f#5:8 r:4 g5:2 a5:2 b5:4 f#5:4 c6:2 b5:1 g5:3 e5:2 f#5:8 r:4 d5:2 f#5:2 g5:8 c6:2 b5:1 g5:3 e5:2 a5:8 r:4 a5:2 g5:2 eb5:4 eb5:4 f#5:6 g5:2 a5:4 d5:4 d5:16', g=0.7)
    for b, t in ((X, T1), (E, T1), (F, T2)):
        s.melody(s['keys'], b, octave(t, 24), lambda m, d, p: musicbox(m, 1.4, 0.6), 0.6)
    # over the riff, only the head of it, asking
    s.sing(A + 3, octave('e5:2 d5:1 b4:3 g4:2 a4:8'), g=0.9)
    s.sing(A + 7, octave('e5:2 d5:1 b4:3 g4:2 a4:8'), g=0.9)
    s.sing(D + 1, octave('e5:2 d5:1 b4:3 g4:2 a4:8'), g=0.9)
    s.sing(D + 3, octave('e5:2 d5:1 b4:3 g4:2 c5:4 d5:4'), g=0.9)
    s.sing(D + 5, octave('e5:2 d5:1 b4:3 g4:2 a4:8'), g=0.9)
    s.sing(D + 7, octave('g5:8 f#5:4 d5:4'), g=0.9)
    s.organ(A, 'e3:32 e3:16 c3:8 d3:8 ' * 2, (0, 7, 12), 0.35)
    s.organ(D, 'e3:32 e3:16 c3:8 d3:8 ' * 2, (0, 7, 12), 0.35)
    s.perc('desk', X, 'stamp', '....X.......X...', 8, 0.9)
    s.perc('desk', E, 'stamp', '....X.......X...', 8, 0.9)
    s.perc('desk', F, 'stamp', '....X.......X...', 7, 1.0)
    s.perc('type', A, 'type', 'x.xxx.xxx.xxx.xx', 8, 0.8)
    s.perc('type', D, 'type', 'xxxxx.xxxxxxx.xx', 8, 0.8)
    for b in (X + 3, E + 3, F + 3, F + 7):
        s.put(s['desk'], office('ding'), b, 8, 0.5)
    for b, t in ((A + 7, '........1.1.2.34'), (X + 7, '........1.12.234'), (D + 7, '....1.1.2.2.3344'), (E + 7, '........1.12.234')):
        s.drums(b, t=t)
    s.crash(0, 4, 8, 16, 17, 18, 19, 20, 21, 22, 23, 24, 28, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47)
    s.chords([(0, 3, ['e3', 'b3', 'g4']), (3, .5, ['c3', 'g3', 'e4']), (3.5, .5, ['d3', 'a3', 'f#4']), (4, 3, ['e3', 'b3', 'g4']), (7, .5, ['c3', 'g3', 'e4']), (7.5, .5, ['d3', 'a3', 'f#4']), (24, 3, ['e3', 'b3', 'g4']), (27, .5, ['c3', 'g3', 'e4']), (27.5, .5, ['d3', 'a3', 'f#4']), (28, 3, ['e3', 'b3', 'g4']), (31, .5, ['c3', 'g3', 'e4']), (31.5, .5, ['d3', 'a3', 'f#4'])] + shift(CHORDS2, B) + shift(E1, B), cut=1800, att=0.2)
    return s.mixdown(target=-15.5, duck=(0.6, 0.075), lead=0.2, keys=0.36, organ=0.24, pad=0.42, gtr=0.28, room=(1.3, 0.35), hall=(3.4, 0.4), snare=0.9)


track('boss_final_2')(boss_final_2)


# ----------------------------------------------------------------- title

def title():
    # B, 72. Rain-coloured pad, a clock two minutes before the hour, something very
    # heavy being stamped a long way below, and a piano that has lost some notes.
    s = Calm(72, 24, seedname='title')
    s.root = 35
    s.chords([(0, 4, ['b1', 'f#2', 'd3']), (4, 4, ['b1', 'g2', 'c3']), (8, 2, ['g1', 'd2', 'b2']), (10, 2, ['e2', 'b2', 'g3']), (12, 2, ['f#1', 'c#2', 'a#2']), (14, 2, ['f#1', 'd2', 'a2']), (16, 4, ['b1', 'f#2', 'd3']), (20, 2, ['c2', 'g2', 'e3']), (22, 2, ['f#1', 'c#2', 'e3'])], cut=750, att=2.0)
    s.choir([(4, 4, ['g3', 'c4', 'f#4']), (12, 4, ['f#3', 'c#4', 'e4']), (18, 2, ['f#3', 'b3', 'd4']), (20, 4, ['g3', 'c4', 'e4'])], 0.4, 1.8)
    for b, r in ((0, 0), (2, 0), (4, 0), (6, 0), (8, 8), (10, 5), (12, 7), (14, 7), (16, 0), (18, 0), (20, 1), (22, 7)):
        s.drone(b, f'{r}O - - - - - . . . . . . . . {r}m .|{r}m . . . . . . . . . . . . . . .', 1.0)
    s.heart(0, 'X...............|X.x.............', 12)
    s.perc('tick', 0, 'tick', 'X...o...x...o...', 24, 1.0)
    s.perc('desk', 0, 'stamp', '........X.......|................', 12, 0.9)
    s.perc('metal', 0, 'pipe', '................|................|........x.......|................', 6, 0.8)
    s.perc('type', 8, 'type', '....x.xx...x....|................|..x.x.xx.xx.....|................', 4, 0.5, 0.01)
    s.put(s['desk'], office('carriage'), 15, 8, 0.4)
    s.put(s['desk'], office('ding'), 15, 13, 0.3)
    s.ep(1, 'b4:2 a4:1 f#4:3 r:2 e4:8', 0.5, 0.8)
    s.ep(5, 'b4:2 a4:1 f#4:3 d4:2 r:8', 0.5, 0.8)
    s.ep(9, 'b5:2 a5:1 f#5:3 d5:2 e5:8 r:4 d5:2 e5:2 f#5:8', 0.6, 0.9)
    s.ep(13, 'c#5:4 e5:4 r:8 a4:4 f#4:12', 0.5, 0.8)
    s.ep(17, 'b5:2 a5:1 f#5:3 d5:2 e5:8 r:16 b5:2 r:1 f#5:3 r:2 e5:8', 0.6, 0.9)
    s.ep(22, 'c#5:4 e5:4 f#5:20', 0.4, 0.8)
    s.horns(6, 'f#3:16 g3:16', (0, -12), 0.6, 0.25, 0.9)
    s.horns(14, 'f#3:16 a3:8 e3:8', (0, -12), 0.6, 0.3, 0.9)
    s.horns(20, 'e3:16 g3:16 f#3:24 r:8', (0, -12, 6), 0.7, 0.35, 0.9)
    s.sing(16, 'f#5:32 r:32 e5:16 g5:16 f#5:24 r:8', 'sine', 0.9)
    return s.mixdown(target=-20, brass=0.24, desk=0.5, room=(2.0, 0.2), hall=(5.0, 0.3), type=0.3, lead=0.03)


track('title')(title)


# ----------------------------------------------------------- hold music
# G, 96. A rhythm box, an electric piano and a bass, in a telephone.

HOLD_B = 'b4:6 c5:2 d5:4 g5:4 f#5:6 e5:2 d5:8 c5:6 d5:2 e5:4 c5:4 b4:4 a4:4 r:8 b4:6 c5:2 d5:4 g5:4 e5:4 d5:4 c#5:4 e5:4 d5:12 r:4 d5:2 c5:2 a4:2 f#4:2 r:8'
HCH_A = [['g3', 'b3', 'd4', 'f#4'], ['e3', 'g3', 'b3', 'd4'], ['a3', 'c4', 'e4', 'g4'], ['d3', 'f#3', 'c4', 'e4'], ['c3', 'e3', 'g3', 'b3'], ['c3', 'eb3', 'g3', 'a3'], ['a3', 'c4', 'd4', 'f#4'], ['g3', 'b3', 'd4', 'e4']]
HCH_B = [['e3', 'g3', 'b3', 'd4'], ['b3', 'd4', 'f#4', 'a4'], ['a3', 'c4', 'e4', 'g4'], ['d3', 'f#3', 'c4', 'e4'], ['e3', 'g3', 'b3', 'd4'], ['a3', 'c#4', 'e4', 'g4'], ['d3', 'g3', 'c4', 'e4'], ['d3', 'f#3', 'c4', 'e4']]
HB_A = ['g2', 'e2', 'a2', 'd2', 'c2', 'c2', 'd2', 'g2']
HB_B = ['e2', 'b1', 'a2', 'd2', 'e2', 'a1', 'd2', 'd2']


def bossa(s, bar, chords, basses, v=0.45, g=0.35):
    for i, (ch, b) in enumerate(zip(chords, basses)):
        for m in ch:
            s.melody(s['comp'], bar + i, f'{m}:3 r:3 {m}:4 r:2 {m}:2 r:2', lambda q, d, p: epiano(q, d, v, 0.6), g)
        r = note(b)
        s.melody(s['ebass'], bar + i, f'{r}:6 {r + 7}:2 {r + 7}:4 r:2 {r}:2', lambda q, d, p: bass_note(q + 12, round(d * 0.9, 3), 'sub', 0, 0), 0.5)


def hold():
    s = Song(96, 24, seedname='hold')
    s.t = {}
    T = {}
    s.__class__ = type('HoldSong', (Song,), {'__getitem__': lambda self, k: T.setdefault(k, self.mono()) if k in T else T.setdefault(k, np.zeros(self.n, F32))})
    bossa(s, 0, HCH_A, HB_A)
    bossa(s, 8, HCH_B, HB_B)
    bossa(s, 16, HCH_A, HB_A)
    mel = lambda b, t, v=0.8: s.melody(s['mel'], b, octave(t), lambda q, d, p: epiano(q, d, v, 1.2), 0.7, 0.004)
    mel(0, T2)
    mel(8, HOLD_B)
    mel(16, T2, 0.85)
    # the rhythm box: three sounds and no opinions
    rb = s['box']
    for b in range(24):
        for st in (0, 6, 8, 14):
            s.put(rb, unit(thump(0.15, 120, 62, 0.02, 0.05, 0.001)), b, st, 0.55)
        for st in ((3, 6, 10, 12) if b % 2 else (0, 3, 6, 10, 13)):
            s.put(rb, modes(0.05, [1720, 2480], 0.009, [1, 0.5], 0.0002), b, st, 0.35)
        for st in range(16):
            s.put(rb, burst(0.04, 0.012 if st % 4 else 0.02, 5000, 9000), b, st, 0.05 if st % 2 else 0.09)
    x = 0.9 * T['mel'] + 0.75 * T['comp'] + 0.7 * T['ebass'] + 0.8 * T['box']
    n = s.n
    t = np.arange(n) / 48000
    # nine years on one tape: slow wow, a little flutter, and in bar 21 it sticks
    w = 0.0011 * np.sin(TAU * 34 / s.dur * t) * 48000 / (TAU * 34 / s.dur) + 0.0009 * np.sin(TAU * 383 / s.dur * t) * 48000 / (TAU * 383 / s.dur)
    a = s.at(20, 0)
    L = 16 * s.step
    sag = np.zeros(n)
    k = np.arange(L)
    sag[a:a + L] = 2600 * np.sin(np.pi * k / L) ** 2
    ix = (np.arange(n) + w - sag) % n
    i0 = ix.astype(int)
    f = ix - i0
    x = x[i0] * (1 - f) + x[(i0 + 1) % n] * f
    # it cuts out twice, for exactly as long as it takes to hope
    g = np.ones(n)
    for b, st, ln in ((5, 9, 2.0), (13, 12, 1.0), (21, 8, 3.0)):
        j, m = s.at(b, st), int(ln * s.step)
        g[j:j + m] = 0.02
    g = flt(g, ('lp', 60), circ=True)
    x = x * g
    x = flt(x, ('hp4', 330), ('lp4', 3300), ('pk', 1100, 0.9, 4), ('pk', 2300, 1.5, 3), circ=True)
    x = x / np.std(x) * 0.16
    x = np.tanh(x * 2.2) / 2.2
    x = flt(crush(x, 9), ('hp4', 300), ('lp4', 3400), circ=True)
    y = x + 0.0035 * noise(n, -1, 300, 3400) + 0.0012 * flt(np.sign(sine(np.full(n, 60.0))), ('hp', 300), ('lp', 3000), circ=True)
    c = scatter(n / 48000, 1.6, [burst(0.003, 0.0004, 500, 3400) for _ in range(4)], 1.4, True) * 0.01
    y = (y + c).astype(F32)
    out = np.stack([y, y])
    e = conv(out, space(0.25, 0.5, 0.002, 8, 0.006, True), circ=True) * 0.12
    out = out + e
    return limit(out * db(-20 - lufs(out)), -1.6, circ=True)


track('hold')(hold)


# -------------------------------------------------------------- epilogue

def epilogue():
    # The same tune at 72, on a piano that has been looked after, and it ends.
    s = Song(72, 21, seedname='epilogue')
    T = {}
    s.__class__ = type('EpiSong', (Song,), {'__getitem__': lambda self, k: T.setdefault(k, np.zeros(self.n, F32))})
    A = T2
    H = 0.009
    # left hand: open tenths rolled upward; the right hand has the tune
    def roll(bar, notes, v=0.42, L=16, g=0.5):
        for i, m in enumerate(notes):
            s.put(s['lh'], epiano(note(m), round((L - i * 2) * s.step / 48000, 3), v, 0.5), bar, i * 2, g * (1 - 0.06 * i), H)
    intro = [['g2', 'd3', 'b3', 'f#4'], ['c3', 'g3', 'e4', 'b4']]
    vA = [['g2', 'd3', 'b3', 'f#4'], ['e2', 'b2', 'g3', 'd4'], ['a2', 'e3', 'c4', 'g4'], ['d2', 'a2', 'f#3', 'c4'], ['c3', 'g3', 'e4'], ['c3', 'g3', 'eb4'], ['d3', 'a3', 'c4', 'f#4'], ['g2', 'd3', 'b3', 'd4']]
    for i, c in enumerate(intro):
        roll(i, c)
    for i, c in enumerate(vA):
        roll(2 + i, c)
        roll(10 + i, c, 0.5)
    for i, c in enumerate([['c3', 'g3', 'e4', 'b4'], ['d3', 'a3', 'f#4'], ['g2', 'd3', 'b3', 'd4', 'g4', 'b4']]):
        roll(17 + i, c, 0.42, 16 if i < 2 else 30)
    mel = lambda b, t, v, k=12: s.melody(s['rh'], b, octave(t, k), lambda q, d, p: epiano(q, round(d * 1.15, 3), v, 0.7), 0.8, H)
    mel(2, A, 0.62)
    mel(10, TUNE, 0.74)
    # the last time it goes up instead of round, takes its breath, and comes home
    mel(17, 'g4:4 a4:4 b4:8 a4:6 b4:2 a4:4 f#4:4 g4:24', 0.6)
    # strings underneath from the second verse, a bass, a brush, nothing else
    st = pad(s, [(9.5, 1.5, ['g3', 'b3', 'd4'])] + [(11 + i, 1, c) for i, c in enumerate([['g3', 'b3', 'e4'], ['g3', 'c4', 'e4'], ['f#3', 'c4', 'd4'], ['g3', 'c4', 'e4'], ['g3', 'c4', 'eb4'], ['a3', 'c4', 'f#4'], ['g3', 'c4', 'e4'], ['a3', 'd4', 'f#4']])] + [(19, 1.4, ['g3', 'b3', 'd4', 'g4'])], cut=1900, lfo=0.0, att=0.9, voices=4, det=11)
    warm = pad(s, [(0, 1, ['g2', 'd3']), (1, 1, ['c3', 'g3'])] + [(2 + i, 1, [c[0], c[1]]) for i, c in enumerate(vA)], cut=520, att=0.8, lfo=0.0)
    for i, m in enumerate(['g2', 'e2', 'a2', 'd2', 'c2', 'c2', 'd2', 'c2', 'd2', 'g2']):
        r = note(m) + (12 if note(m) < 38 else 0)
        s.put(s['bs'], pluck(r, 2.2, 0.35), 10 + i, 0, 0.8, H)
        if i < 9:
            s.put(s['bs'], pluck(r + 7, 1.2, 0.3), 10 + i, 10, 0.45, H)
    for b in range(10, 18):
        for q in (4, 12):
            s.put(s['br'], unit(burst(0.25, 0.06, 1500, 9000, -1, 0.02)), b, q, 0.1, 0.006)
        for q in (0, 6, 8, 14):
            s.put(s['br'], unit(burst(0.08, 0.02, 3000, 9000, -1, 0.006)), b, q, 0.035, 0.006)
    tr = 1 + 0.18 * np.sin(TAU * 4.2 * np.arange(s.n) / 48000)
    ep = flt(T['rh'] * 0.9 + T['lh'] * 0.6, ('lp', 5200), ('ls', 200, 0.7, 2), circ=True)
    s.bus(np.stack([ep * tr, ep * (2 - tr)]).astype(F32), 0.5, send=0.1, hall=0.3)
    s.bus(st, 0.42, eq=(('hp', 160),), hall=0.4)
    s.bus(warm, 0.3, eq=(('hp', 60),), hall=0.2)
    s.bus(T['bs'], 0.35, 0.0, (('lp', 1800),), 0.05)
    s.bus(T['br'], 0.5, 0.2, (), 0.1, 0.1)
    x = s.master(-19, room=(0.8, 0.4), hall=(2.8, 0.4), glue_=False)
    n = x.shape[1]
    # not a loop: starts from silence and is allowed to finish
    f = np.ones(n)
    k = int(2.6 * 48000)
    f[-k:] = (0.5 + 0.5 * np.cos(np.pi * np.arange(k) / k))
    f[:240] *= np.arange(240) / 240
    return x * f


track('epilogue')(epilogue)


# ----------------------------------------------------------------- tally

def tally():
    # 120. Four adding machines, a bass, and the bell when a column comes out.
    s = Calm(120, 16, seedname='tally')
    s.root = 35
    s.perc('type', 0, 'key', 'X.xxX.xxX.xxX.xx|X.xxX.x.xXx.X.xx', 8, 1.0)
    s.perc('metal', 0, 'type', '..x..x..x..x..x.', 16, 1.0)
    s.perc('desk', 0, 'lever', '....x.......x...', 16, 0.8)
    s.perc('desk', 0, 'stamp', '................|................|................|............X...', 4, 1.0)
    s.perc('desk', 0, 'stapler', '......x...x.....|......x...x...x.', 8, 0.8)
    for b in (3, 7, 11, 15):
        s.put(s['desk'], office('carriage'), b, 4, 0.7)
        s.put(s['desk'], office('ding'), b, 9, 0.45)
    s.heart(0, 'X...X...X...X...', 16)
    s.low(0, '0M . 0m . . 0m . 0m 3m . . 1m . . 0m .|0M . 0m . . 0m . 0m 6m . 5m . 3m . 1m .|0M . 0m . . 0m . 0m 3m . . 1m . . 0m .|8M . 8m . 7m . 7m . 5m . 3m . 1m . . .', 4)
    s.seq(4, '12m . 12m . 15m . 12m 12m . 12m . 13m . 11m . 12m', 12, 0.8)
    s.drums(8, 8, h='..x...x...x...x.')
    s.ep(4, 'b4:2 a4:1 f#4:3 d4:2 e4:8', 0.55, 0.9)
    s.ep(8, 'b5:2 a5:1 f#5:3 d5:2 e5:8 r:4 d5:2 e5:2 f#5:8 b5:2 a5:1 f#5:3 d5:2 e5:8 r:16', 0.6, 0.9)
    s.ep(12, 'b5:2 a5:1 f#5:3 d5:2 g5:8 r:4 g5:2 f#5:2 e5:4 d5:4', 0.6, 0.9)
    s.chords([(0, 4, ['b2', 'f#3', 'd4']), (4, 3, ['b2', 'f#3', 'd4']), (7, 1, ['g2', 'd3', 'b3']), (8, 3, ['b2', 'f#3', 'd4']), (11, 1, ['g2', 'd3', 'b3']), (12, 2, ['g2', 'd3', 'b3']), (14, 1, ['e2', 'b2', 'g3']), (15, 1, ['f#2', 'c#3', 'a#3'])], cut=900, att=0.05)
    return s.mixdown(target=-20, type=0.9, metal=0.5, desk=0.6, bass=0.2, soft=0.5, room=(0.5, 0.5), hall=(1.6, 0.4), pad=0.25)


track('tally')(tally)
