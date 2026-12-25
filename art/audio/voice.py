"""Everyone who speaks, from nothing: a formant synthesiser after Klatt.

  words   -> phonemes      LEX, transcribed by hand
  line    -> prosody       SAY: which words carry the weight, where the breath goes
  phoneme -> durations     Klatt's rules (final lengthening, clusters, stress)
          -> formant tracks with loci, so each consonant bends its neighbours
  source  -> glottal pulses, breath, and shaped noise for fricatives and bursts
  tract   -> a cascade of moving resonators, one exact filter per 3 ms
  chain   -> PA horn, telephone, or a loudspeaker in someone's chest

render(id) writes assets/audio/voice/<id>.wav. dry(id) gives the voice before its
loudspeaker, with the tracks it was meant to follow (for analyse.py).
"""
import json
import os

from dsp import *
from dsp import _good

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'assets', 'audio', 'voice')

# ------------------------------------------------------------- phonemes
# Vowels: start (F1 F2 F3), end, usual and shortest length in ms, level dB.
V = {
    'IY': ((300, 2150, 2900), (280, 2250, 2960), 155, 55, 1), 'IH': ((400, 1900, 2560), (430, 1780, 2560), 135, 40, 0),
    'EH': ((540, 1760, 2500), (570, 1640, 2500), 150, 70, 0), 'AE': ((660, 1720, 2420), (680, 1580, 2430), 220, 80, 0),
    'AA': ((720, 1130, 2480), (710, 1160, 2480), 230, 100, 0), 'AO': ((590, 890, 2480), (600, 940, 2480), 230, 100, 0),
    'AH': ((630, 1230, 2480), (610, 1260, 2480), 140, 60, 0), 'UH': ((450, 1090, 2300), (460, 1170, 2320), 160, 60, 0),
    'UW': ((330, 1150, 2250), (310, 950, 2220), 200, 70, 1), 'ER': ((480, 1310, 1660), (460, 1330, 1640), 180, 80, 0),
    'AX': ((500, 1420, 2500), (500, 1420, 2500), 105, 45, -1), 'IX': ((410, 1800, 2560), (410, 1800, 2560), 100, 40, -1),
    'EY': ((490, 1820, 2520), (320, 2180, 2700), 190, 90, 0), 'AY': ((720, 1190, 2480), (390, 1980, 2580), 250, 130, 0),
    'OW': ((550, 1080, 2420), (370, 830, 2300), 215, 80, 0), 'AW': ((710, 1300, 2480), (410, 900, 2300), 250, 110, 0),
    'OY': ((550, 860, 2420), (370, 1950, 2560), 270, 140, 0),
}
# Sonorants: target, usual, shortest, level.
S = {
    'W': ((290, 640, 2150), 80, 55, -4), 'Y': ((270, 2220, 2980), 75, 40, -4), 'R': ((320, 1080, 1430), 80, 45, -3),
    'RR': ((430, 1300, 1650), 85, 45, -2), 'L': ((340, 1080, 2780), 75, 45, -4), 'LL': ((450, 830, 2720), 85, 50, -3),
}
N = {'M': ((470, 1150, 2130), 75, 55, -3), 'N': ((470, 1450, 2520), 65, 45, -3), 'NG': ((470, 1950, 2600), 90, 60, -4)}
# Obstruents: usual, shortest, voiced, level of the noise in dB under a vowel, its spectrum
# as (freq, bandwidth, gain) peaks, and the low edge.
F = {
    'F': (105, 75, 0, -21, ((1400, 1600, .5), (4200, 5000, .7), (8000, 5000, 1)), 700),
    'V': (60, 40, 1, -27, ((1400, 1600, .5), (4200, 5000, .8), (8000, 5000, 1)), 700),
    'TH': (95, 65, 0, -23, ((1500, 1200, .4), (5200, 3500, .8), (8000, 5000, 1)), 1000),
    'DH': (50, 32, 1, -28, ((1500, 1200, .5), (5200, 4000, 1)), 900),
    'S': (110, 65, 0, -9, ((3250, 600, .24), (4700, 900, .55), (6200, 1400, 1), (8300, 2200, .7)), 2900),
    'Z': (78, 45, 1, -13, ((3250, 600, .26), (4700, 900, .55), (6200, 1400, 1), (8300, 2200, .6)), 2900),
    'SH': (110, 80, 0, -8, ((2450, 380, 1), (3400, 700, .75), (4800, 1500, .45), (6400, 2500, .25)), 1700),
    'ZH': (72, 45, 1, -14, ((2450, 380, 1), (3400, 700, .75), (4800, 1500, .4)), 1700),
    'HH': (75, 40, 0, 0, (), 0),  # only breath, through the vowel that follows
}
P = {  # closure usual, shortest, voiced, burst level, spectrum, burst tau ms, voice onset ms (stressed, not)
    'P': (75, 45, 0, -15, ((800, 1200, 1), (2200, 2500, .4)), 5, (52, 20)), 'B': (70, 45, 1, -17, ((600, 900, 1), (1900, 2500, .3)), 4, (8, 6)),
    'T': (62, 38, 0, -7, ((3700, 1300, .7), (5200, 2600, 1)), 7, (62, 26)), 'D': (60, 38, 1, -10, ((3500, 1300, .8), (4800, 2600, 1)), 6, (12, 9)),
    'K': (68, 42, 0, -8, None, 11, (66, 30)), 'G': (64, 42, 1, -11, None, 9, (20, 14)),
    'CH': (52, 34, 0, -8, F['SH'][4], 60, (12, 8)), 'JH': (48, 32, 1, -12, F['SH'][4], 38, (6, 5)),
    'DX': (24, 20, 1, -30, ((3500, 2000, 1),), 3, (0, 0)),
}
PLACE = dict(P='lab', B='lab', M='lab', F='ldn', V='ldn', TH='dnt', DH='dnt', T='alv', D='alv', N='alv', S='alv', Z='alv', DX='alv',
             SH='pal', ZH='pal', CH='pal', JH='pal', K='vel', G='vel', NG='vel')


def locus(ph, v):
    """Where the formants of vowel target v stand at the edge of consonant ph."""
    f1, f2, f3 = v
    p = PLACE[ph]
    a, b = {'lab': (.82, 130), 'ldn': (.78, 210), 'dnt': (.55, 640), 'alv': (.44, 1010), 'pal': (.36, 1270), 'vel': (0, 0)}[p]
    g2 = a * f2 + b
    if p == 'vel':
        g2 = .38 * f2 + 1420 if f2 > 1500 else 1.02 * f2 + 230
    g3 = {'lab': .75 * f3 + 480, 'ldn': .75 * f3 + 520, 'dnt': .5 * f3 + 1290, 'alv': .4 * f3 + 1600, 'pal': .4 * f3 + 1520,
          'vel': max(g2 + 220, .35 * f3 + 1330)}[p]
    k = .45 if ph in N else .28
    return k * f1 + (250 if ph in N else 190), g2, g3


# -------------------------------------------------------------- lexicon

LEX = {}
for _l in """
a AH0|accident AE1 K S AH0 D AH0 N T|adjuster AH0 JH AH1 S T ER0|adjusters AH0 JH AH1 S T ER0 Z|all AO1 L|an AE0 N|and AE0 N D|are AA0 R|as AE0 Z
apologize AH0 P AA1 L AH0 JH AY2 Z|applicant AE1 P L AH0 K AH0 N T|approved AH0 P R UW1 V D|asked AE1 S K T|assets AE1 S EH2 T S|at AE0 T
authority AH0 TH AO1 R AH0 DX IY0|auto AO1 DX OW0|back B AE1 K|badge B AE1 JH|bearing B EH1 R IH0 NG|because B IH0 K AH1 Z|been B IH1 N|being B IY1 IH0 NG
belongs B IH0 L AO1 NG Z|below B IH0 L OW1|branch B R AE1 N CH|break B R EY1 K|busy B IH1 Z IY0|but B AH0 T|buy B AY1|by B AY0|calculation K AE2 L K Y AH0 L EY1 SH AH0 N
calling K AO1 L IH0 NG|can't K AE1 N T|cannot K AE1 N AA2 T|car K AA1 R|choose CH UW1 Z|claim K L EY1 M|claims K L EY1 M Z|closes K L OW1 Z IH0 Z|come K AH1 M
company K AH1 M P AH0 N IY0|congratulations K AH0 N G R AE2 CH AH0 L EY1 SH AH0 N Z|consider K AH0 N S IH1 D ER0|continues K AH0 N T IH1 N Y UW0 Z|correct K ER0 EH1 K T
cost K AO1 S T|coverage K AH1 V R IH0 JH|credential K R IH0 D EH1 N SH AH0 L|dates D EY1 T S|deal D IY1 L|decision D IH0 S IH1 ZH AH0 N|denied D IH0 N AY1 D
destroy D IH0 S T R OY1|director D ER0 EH1 K T ER0|do D UW1|door's D AO1 R Z|doors D AO1 R Z|down D AW1 N|draining D R EY1 N IH0 NG|duration D ER0 EY1 SH AH0 N
eight EY1 T|elevator EH1 L AH0 V EY2 DX ER0|eleven IH0 L EH1 V AH0 N|ever EH1 V ER0|every EH1 V R IY0|everything EH1 V R IY0 TH IH2 NG|example IH0 G Z AE1 M P AH0 L
exceeded IH0 K S IY1 D IH0 D|executives IH0 G Z EH1 K Y AH0 DX IH0 V Z|expected IH0 K S P EH1 K T IH0 D|feet F IY1 T|fence F EH1 N S|fifty F IH1 F T IY0|files F AY1 L Z
finish F IH1 N IH0 SH|finished F IH1 N IH0 SH T|first F ER1 S T|five F AY1 V|floor F L AO1 R|for F ER0|forty F AO1 R T IY0|found F AW1 N D|four F AO1 R|freight F R EY1 T
front F R AH1 N T|gate G EY1 T|goes G OW1 Z|going G OW1 IH0 NG|got G AA1 T|great G R EY1 T|green G R IY1 N|handwriting HH AE1 N D R AY2 DX IH0 NG|happened HH AE1 P AH0 N D
harmed HH AA1 R M D|has HH AE0 Z|hasn't HH AE1 Z AH0 N T|have HH AE0 V|he HH IY0|he'd HH IY0 D|hello HH AH0 L OW1|helpful HH EH1 L P F AH0 L|here HH IH1 R|hi HH AY1
hold HH OW1 L D|hon HH AH1 N|hour AW1 ER0|i AY1|i'm AY1 M|i've AY1 V|if IH0 F|in IH0 N|inside IH0 N S AY1 D|insured IH0 N SH UH1 R D|investigated IH0 N V EH1 S T IH0 G EY2 DX IH0 D
is IH0 Z|it IH0 T|it's IH0 T S|kept K EH1 P T|know N OW1|knows N OW1 Z|lamps L AE1 M P S|leaving L IY1 V IH0 NG|level L EH1 V AH0 L|limited L IH1 M IH0 DX IH0 D|load L OW1 D
long L AO1 NG|longer L AO1 NG G ER0|look L UH1 K|looked L UH1 K T|looking L UH1 K IH0 NG|lord L AO1 R D|loss L AO1 S|losses L AO1 S IH0 Z|lost L AO1 S T|lower L OW1 ER0
mad M AE1 D|mail M EY1 L|man M AE1 N|many M EH1 N IY0|march M AA1 R CH|marked M AA1 R K T|me M IY1|member M EH1 M B ER0|midnight M IH1 D N AY2 T|minutes M IH1 N AH0 T S
money M AH1 N IY0|music M Y UW1 Z IH0 K|my M AY0|name N EY1 M|names N EY1 M Z|next N EH1 K S T|nine N AY1 N|no N OW1|nobody N OW1 B AH0 DX IY0|nobody's N OW1 B AH0 DX IY0 Z
not N AA1 T|now N AW1|number N AH1 M B ER0|of AH0 V|oh OW1|okafor OW0 K AA1 F AO2 R|on AA0 N|once W AH1 N S|one W AH1 N|only OW1 N L IY0|open OW1 P AH0 N|others AH1 DH ER0 Z
our AW0 ER0|outcome AW1 T K AH2 M|own OW1 N|page P EY1 JH|paid P EY1 D|past P AE1 S T|patience P EY1 SH AH0 N S|payable P EY1 AH0 B AH0 L|paying P EY1 IH0 NG|pending P EH1 N D IH0 NG
people P IY1 P AH0 L|percent P ER0 S EH1 N T|perfect P ER1 F IH0 K T|phone F OW1 N|picked P IH1 K T|plan P L AE1 N|planned P L AE1 N D|please P L IY1 Z|position P AH0 Z IH1 SH AH0 N
premises P R EH1 M IH0 S IH0 Z|processed P R AA1 S EH2 S T|promoted P R AH0 M OW1 DX IH0 D|put P UH1 T|ray R EY1|read R IY1 D|records R EH1 K ER0 D Z|recoveries R IH0 K AH1 V R IY0 Z
regional R IY1 JH AH0 N AH0 L|remember R IH0 M EH1 M B ER0|remove R IH0 M UW1 V|reserve R IH0 Z ER1 V|reserved R IH0 Z ER1 V D|retained R IH0 T EY1 N D|retention R IH0 T EH1 N SH AH0 N
right R AY1 T|room R UW1 M|run R AH1 N|said S EH1 D|says S EH1 Z|show SH OW1|signed S AY1 N D|site S AY1 T|so S OW1|somebody S AH1 M B AA2 DX IY0|somebody's S AH1 M B AA2 DX IY0 Z
sorry S AA1 R IY0|staff S T AE1 F|stay S T EY1|sundays S AH1 N D EY2 Z|table T EY1 B AH0 L|table's T EY1 B AH0 L Z|taken T EY1 K AH0 N|taught T AO1 T|than DH AH0 N|thank TH AE1 NG K
that DH AE1 T|that's DH AE1 T S|the DH AH0|thee DH IY0|them DH EH0 M|there DH EH1 R|there's DH EH0 R Z|they DH EY0|they've DH EY0 V|thing TH IH1 NG|things TH IH1 NG Z|third TH ER1 D
this DH IH1 S|those DH OW1 Z|thought TH AO1 T|thousand TH AW1 Z AH0 N D|time T AY1 M|to T UW0|told T OW1 L D|too T UW1|took T UH1 K|tree T R IY1|tried T R AY1 D|up AH1 P|us AH0 S
vacant V EY1 K AH0 N T|variance V EH1 R IY0 AH0 N S|very V EH1 R IY0|walnut W AO1 L N AH2 T|was W AH0 Z|wash W AA1 SH|we W IY0|welcome W EH1 L K AH0 M|well W EH1 L|were W ER0
where W EH1 R|why W AY1|windshields W IH1 N D SH IY2 L D Z|wipe W AY1 P|with W IH0 DH|won't W OW1 N T|would W UH0 D|years Y IH1 R Z|yell Y EH1 L|yet Y EH1 T|you Y UW0|you're Y AO0 R|your Y AO0 R
""".strip().split('\n'):
    for _w in _l.split('|'):
        _k, _p = _w.split(' ', 1)
        LEX[_k] = _p.split()

# Lines. *word is where the sentence lands, 'word is a lesser accent, everything else
# with a stressed syllable gets a small one, -word gets none. Stops: ; a join, then , . ? !
# and ~ for a longer silence.
SAY = {
    'm_101': "the 'branch closes at *midnight . please 'finish your *files .",
    'm_102': "'thank you ; for your *patience . your 'loss is -now being *processed .",
    'm_103': "our 'records show 'one adjuster on *site . our 'records show *no -adjusters -on -site . please *hold .",
    'm_104': "'that credential ; belongs to a member of *staff . the 'member of -staff ; has been *retained .",
    'm_105': "you are 'leaving ; thee insured *premises . your 'coverage *continues .",
    'i_101': "*oh . 'somebody ; picked *up .",
    'i_102': "i've been on *hold . it's 'all *right , i 'know you're *busy .",
    'i_103': "the 'front doors won't *open , -hon . they were 'marked *lost ; at 'eleven fifty *eight . 'so were *you .",
    'i_104': "there's a 'freight *elevator ; past the *mail -room . it goes *down . i'm *sorry . it 'only goes *down .",
    'm_201': "'welcome to *recoveries . 'everything the company has ever *lost ; is 'kept *here . 'so is everything ; it is *going -to .",
    'm_202': "'thank you ; for 'draining the lower *level . thee 'assets below ; were not *finished .",
    'm_203': "an 'accident ; is only a *cost ; that 'nobody *planned . *we *plan .",
    'm_204': "you have ex'ceeded your 'expected duration ; by one *hour . the 'variance is being *investigated . the 'variance ; is *you .",
    'i_201': "'look at the *dates ; on the *windshields . that 'green -one ; says 'march *third .",
    'i_202': "'march hasn't *happened -yet . 'somebody's going to *buy that -car , and 'wash it on *sundays .",
    'm_301': "'records *retention . please do 'not *run . please do 'not remove *files . please do 'not read your *own .",
    'm_302': "'no member of staff ; has been *harmed . they have been *retained .",
    'm_303': "we 'asked for an example ; of a 'perfect *decision . you were 'very *helpful .",
    'i_301': "they've got *names -on , those 'things with the *lamps . have you *looked ?",
    'i_302': "'ray *okafor , auto *claims . he put 'me on -hold *too . but he'd come *back ; and 'apologize for the *music .",
    'i_303': "'so , you *found -it .",
    'i_304': "i'm 'not calling to *yell -at -you . 'nine *years ; is a 'long time to stay *mad .",
    'i_305': "it was the 'four *minutes , that's *all . i 'thought it would have 'taken you *longer .",
    'm_401': "'this floor ; is reserved for *executives . your 'badge has been *promoted . *congratulations .",
    'm_402': "the po'sition of 'regional *director ; is now *vacant . you are thee 'only *applicant .",
    'i_401': "'that table's ; where they *signed -it . *walnut . i *remember , because the 'man on the *phone ; -told -me .",
    'i_402': "he 'said , i'm 'looking at a *walnut -table , and i'm very *sorry ; for your *loss .",
    'd_401': "'losses are down 'forty *percent ! do you know *why ? because 'we *choose -them !",
    'd_402': "i *approved -it ! i 'approved *all -of -it ! it 'only ever 'asked me *once !",
    'd_403': "'put me down ; as *pending .",
    'm_501': "you are in'side the *calculation -now . please 'wipe your *feet .",
    'm_502': "you 'cannot destroy a *reserve . it is only *money ; that was 'not *paid . there is a 'great *deal -of -it .",
    'i_501': "there's a *page . the *first -page . it has 'my *name -on -it , in 'your *handwriting .",
    'i_502': "you 'can't break that *thing , -hon . 'lord knows ; people have *tried .",
    'i_503': "but 'nobody's ever tried ; *paying -it .",
    'm_503': "'that gate ; is 'load *bearing .",
    'm_504': "your 'authority is limited ; to 'five *thousand .",
    'm_505': "if 'this claim is *paid , 'every claim is *payable . please con'sider the *others . there are 'so many *others .",
    'm_506': "de*nied ; is the 'correct *outcome . 'you *taught -us -that .",
    'm_507': "*thank -you . ~ for your *patience .",
    'i_504': "*well . 'that took you 'longer than *four -minutes .",
    'c_601': "*hello ? *hi . it's a *tree . it's come *down ; on 'next door's *fence . 'is this the right *number ?",
}
FUNC = set("a an and are as at but by for has have he he'd if in is it it's my of on our than the thee them there's they they've to us was we were with would you you're your do been being i i'm i've".split())

# f0 Hz, vocal tract scale, tempo (1 = Klatt's 150 wpm), pitch range, open quotient, tilt Hz (lower is duller), breath, jitter, waver
WHO = {
    'model': dict(f0=138, tract=1.05, slow=1.12, rng=1.0, oq=.56, tilt=3300, breath=.035, jit=.002, wav=0, pause=1.0, fall=5.0, drop=2.4),
    'iris': dict(f0=178, tract=1.13, slow=1.20, rng=.85, oq=.72, tilt=1900, breath=.13, jit=.009, wav=.013, pause=1.0, fall=4.5, drop=2.8),
    'director': dict(f0=104, tract=.94, slow=1.05, rng=1.35, oq=.42, tilt=5000, breath=.05, jit=.016, wav=0, pause=.75, fall=6.0, drop=3.0),
    'caller': dict(f0=212, tract=1.16, slow=1.02, rng=1.25, oq=.58, tilt=3400, breath=.05, jit=.006, wav=0, pause=.8, fall=5.0, drop=2.6),
}
LINES = {k: v for k, v in json.load(open(os.path.join(ROOT, 'src', 'story', 'lines.json'))).items() if k[0] != '_'}


def ids():
    return list(LINES)


def isv(p):
    return p in V


# ----------------------------------------------------------- the front end

def parse(text):
    """Script line -> phrases of phoneme segments with stress and accent."""
    out, cur = [], []
    for w in text.split():
        if w in ';,.?!~':
            if w == '~':
                out[-1]['gap'] += .25
            else:
                out.append(dict(segs=cur, end=w, gap={';': 0, ',': .17, '.': .34, '?': .34, '!': .26}[w]))
                cur = []
            continue
        acc = 1 if w not in FUNC else 0
        for mark, a in (('*', 3), ("'", 2), ('-', 0)):
            i = w.find(mark)
            if i >= 0 and w not in LEX:
                w, acc = w[:i] + w[i + 1:], a
                break
        ph = LEX[w]
        func = w in FUNC and acc == 0
        for j, p in enumerate(ph):
            st = int(p[-1]) if p[-1].isdigit() else None
            q = p[:-1] if st is not None else p
            if st == 0:
                q = {'AH': 'AX', 'IH': 'IX'}.get(q, q)
            cur.append(dict(p=q, st=st, acc=acc if st == 1 or (acc > 1 and st == 0 and not any(x[-1] == '1' for x in ph)) else 0,
                            first=j == 0, last=j == len(ph) - 1, func=func, w=w))
    # allophones that depend on what comes next, across words
    for ph in out:
        s = ph['segs']
        for i, a in enumerate(s):
            nx = s[i + 1]['p'] if i + 1 < len(s) else None
            pv = s[i - 1]['p'] if i else None
            if a['p'] in ('R', 'L') and pv in V and not (nx in V):
                a['p'] *= 2
            if a['p'] == 'T' and a['last'] and pv in V and nx in V:
                a['p'] = 'DX'
    return out


def durations(phr, who):
    s = phr['segs']
    vow = [i for i, a in enumerate(s) if isv(a['p'])]
    final = vow[-1] if vow else 0
    for i, a in enumerate(s):
        p = a['p']
        nx = s[i + 1] if i + 1 < len(s) else None
        pv = s[i - 1] if i else None
        inh, mn = (V[p][2:4] if p in V else S[p][1:3] if p in S else N[p][1:3] if p in N else F[p][:2] if p in F else P[p][:2])
        k = 1.0
        if isv(p):
            if i != final:
                k *= .78
            elif phr['end'] != ';':
                k *= 1.25
            if a['st'] == 0:
                k *= .7
            elif a['st'] == 2:
                k *= .85
            if a['acc'] >= 2:
                k *= 1.18 if a['acc'] == 3 else 1.06
            if a['func']:
                k *= .85
            if nx:
                q = nx['p']
                if q in P and not P[q][2]:
                    k *= .72 if i == final else .85
                elif q in F and F[q][2]:
                    k *= 1.2 if i == final else 1.05
        else:
            if i > final:
                k *= 1.25 if phr['end'] != ';' else 1.05
            if (nx and not isv(nx['p']) and nx['p'] not in S) or (pv and not isv(pv['p']) and pv['p'] not in S):
                k *= .78
            if nx and isv(nx['p']) and nx['st'] == 0 and not a['first']:
                k *= .75
        a['d'] = ((inh - mn) * k + mn) * who['slow'] / 1000
        if p == 'DX':
            a['d'] = .026
        if p in P and p != 'DX':
            vst = nx is not None and (nx['p'] in V and nx['st'] in (1, 2) or nx['p'] in S)
            v = P[p][6][0 if vst else 1] / 1000
            if pv and pv['p'] == 'S' and not a['first']:
                v = .012
            if nx and nx['p'] in P or (nx and nx['p'] in N):
                v = .006
            a['vot'] = v
            a['fr'] = P[p][5] / 1000 * (1.15 if p in ('CH', 'JH') and vst else 1)
            a['rel'] = a['fr'] + .5 * v if p in ('CH', 'JH') else max(v, .012)
            a['d'] += a['rel']
    return s


# ------------------------------------------------------------- the tracks

def _ease(n):
    return .5 - .5 * np.cos(np.pi * (np.arange(n) + .5) / max(n, 1))


def tracks(line, who):
    """Everything the voice does over time, at 1 ms: f0, F1-F3, levels, and a list
    of noises with their places."""
    T, noises, marks = [], [], []
    lead = .03
    t = lead
    for ph in line:
        for a in durations(ph, who):
            a['t'] = t
            t += a['d']
            a['end'] = t
        ph['t1'] = t
        t += ph['gap'] * who['pause'] if ph is not line[-1] else 0
    total = t + .13
    n = int(total * 1000) + 2
    Fm = np.zeros((3, n))
    Fm[:] = np.array([[500], [1450], [2500]])
    av, ah, nas, b1 = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    ms = lambda s: int(round(s * 1000))
    seg_all = [a for ph in line for a in ph['segs']]
    for ph in line:
        s = ph['segs']

        def edge(i, side):
            """Target of segment i on the side facing its neighbour."""
            p = s[i]['p']
            return V[p][side] if p in V else S[p][0] if p in S else None

        def near(i, step):
            """The next sonorant target in a direction (through h and consonants)."""
            j = i + step
            while 0 <= j < len(s):
                if s[j]['p'] in V or s[j]['p'] in S:
                    return edge(j, 0 if step > 0 else 1)
                j += step
            return None

        for i, a in enumerate(s):
            p = a['p']
            i0, i1 = ms(a['t']), ms(a['end'])
            L = i1 - i0
            pv = s[i - 1]['p'] if i else None
            nx = s[i + 1]['p'] if i + 1 < len(s) else None
            if p in V or p in S:
                v0 = np.array(edge(i, 0), float)
                v1 = np.array(edge(i, 1), float)
                if p in V and a['st'] == 0 or a['func']:  # reduced: drawn toward its neighbours
                    for w, j in ((v0, -1), (v1, 1)):
                        q = near(i, j)
                        if q is not None:
                            w += .18 * (np.array(q) - w)
                if p in V and nx == 'RR':
                    v1[2] = .5 * v1[2] + .5 * 1750
                if p in V and nx == 'LL':
                    v1[1] = .7 * v1[1] + .3 * 900
                if p in V and V[p][0] != V[p][1] and L < 110:
                    v1 = v1 + (110 - L) / 200 * (v0 - v1)
                x = np.linspace(0, 1, max(L, 2))[:L]
                g = np.clip((x - .3) / .52, 0, 1) if p in ('AY', 'AW', 'OY') else np.clip((x - .15) / .7, 0, 1)
                g = g * g * (3 - 2 * g)
                y = v0[:, None] * (1 - g) + v1[:, None] * g
                for q, side, tgt in ((pv, 0, v0), (nx, 1, v1)):
                    if q is None or q == 'HH':
                        continue
                    if q in PLACE:
                        e = np.array(locus(q, tgt))
                        ln = [.032, .055, .055] if q in P else [.03, .05, .055]
                    else:
                        o = np.array(edge(i - 1 if side == 0 else i + 1, 1 - side), float)
                        w = .5 if q in V and p in V else (.72 if q in S and p in V else .28)
                        e = tgt + w * (o - tgt)
                        ln = [.06, .075, .075]
                    for c in range(3):
                        m = min(ms(ln[c] * who['slow']), int(L * .48))
                        if m > 1:
                            k = _ease(m)
                            d = e[c] - tgt[c]
                            if side == 0:
                                y[c, :m] += d * (1 - k)
                            else:
                                y[c, L - m:] += d * k
                Fm[:, i0:i1] = y
                lv = V[p][4] if p in V else S[p][3]
                lv += {0: -2.5, 1: 0, 2: -1}.get(a['st'], 0) + (1.5 if a['acc'] == 3 else 0) - (1.0 if a['func'] else 0)
                av[i0:i1] = db(lv)
                if p in V and pv in N:
                    nas[i0:i0 + min(50, L // 3)] = np.linspace(.7, 0, min(50, L // 3))
                if p in V and nx in N:
                    m = min(80, L // 2)
                    nas[i1 - m:i1] = np.linspace(0, .8, m)
            else:
                l = near(i, -1)
                r = near(i, 1)
                l = l if l is not None else r if r is not None else (500, 1450, 2500)
                r = r if r is not None else l
                if p == 'HH':
                    Fm[:, i0:i1] = np.array(r)[:, None]
                    b1[i0:i1] = 1
                    ah[i0:i1] = db(-13) * np.sin(np.linspace(.35, np.pi * .75, L))
                    if pv is not None:
                        av[i0:i1] = db(-14)
                    continue
                a0, a1 = np.array(locus(p, l)), np.array(locus(p, r))
                g = _ease(L)
                Fm[:, i0:i1] = a0[:, None] * (1 - g) + a1[:, None] * g
                if p in N:
                    tg = np.array(N[p][0], float)[:, None]
                    Fm[0, i0:i1] = tg[0]
                    Fm[1:, i0:i1] = .45 * Fm[1:, i0:i1] + .55 * tg[1:]
                    nas[i0:i1] = 1
                    av[i0:i1] = db(N[p][3])
                elif p in F:
                    voiced = F[p][2]
                    if voiced:
                        av[i0:i1] = db(-9 if nx is not None or p in ('V', 'DH') else -14)
                        Fm[0, i0:i1] = 250
                    lv = F[p][3] + (2 if a['first'] else 0)
                    noises.append((a['t'] - .008, a['d'] + .014, lv, F[p][4], F[p][5], voiced, 'fric', a))
                    b1[i0:i1] = .6 * (1 - voiced)
                elif p == 'DX':
                    av[i0:i1] = db(-9)
                    Fm[0, i0:i1] = 330
                else:
                    clos = i1 - ms(a['rel'])
                    voiced = P[p][2]
                    if voiced:
                        av[i0:clos] = db(-15) * np.linspace(1, .55 if pv else 1, max(clos - i0, 1))
                        Fm[0, i0:clos] = 200
                    if P[p][4] is None:  # velar: the burst rides on F2
                        f2 = float(np.clip(locus(p, r)[1], 1100, 2450))
                        sp = ((f2, 350, 1), (f2 * 2.05, 1200, .35), (5200, 3000, .12))
                    else:
                        sp = P[p][4]
                        if PLACE[p] == 'alv' and nx in ('R', 'RR', 'ER'):
                            sp = ((2500, 600, 1), (3600, 1200, .7))
                    drop = 0 if nx in V or nx in S or nx is None else -5
                    if not (nx in P and nx not in ('CH', 'JH')) and nx not in N:
                        noises.append((clos / 1000, a['fr'] * (1 if p in ('CH', 'JH') else 4), P[p][3] + drop, sp, sp[0][0] * .45, voiced,
                                       'aff' if p in ('CH', 'JH') else 'burst', a))
                    if not voiced and p not in ('CH', 'JH') and a['vot'] > .015:
                        m = i1 - clos
                        ah[clos:i1] = db(-13 if nx else -20) * np.clip(np.arange(m) / 6, 0, 1) * np.linspace(1, .55, m)
                        b1[clos:i1] = 1
                    elif voiced and p not in ('CH', 'JH'):
                        av[clos + ms(min(a['vot'], .010)):i1] = db(-5) if nx else db(-18)
        # voice fades with the breath at the end of a phrase
        if ph['end'] != ';':
            i1 = ms(ph['t1'])
            m = min(70, ms(s[-1]['d']))
            av[i1 - m:i1] *= np.linspace(1, .25, m)
    return dict(n=n, total=total, F=Fm, av=av, ah=ah, nas=nas, b1=b1, noises=noises, f0=melody(line, who, n), segs=seg_all)


def melody(line, who, n):
    """Pitch: a slope for each breath, a hill for each accent, and a last word."""
    pts = []
    first = True
    g = who['rng']
    groups, cur = [], []
    for ph in line:
        cur.append(ph)
        if ph['end'] != ';':
            groups.append(cur)
            cur = []
    for gi, grp in enumerate(groups):
        t0, t1 = grp[0]['segs'][0]['t'], grp[-1]['t1']
        span = max(t1 - t0, .3)
        base = lambda t: (1.8 - who['drop'] * min((t - t0) / span, 1) * min(1, span / 1.6)) * g
        accs = [a for ph in grp for a in ph['segs'] if a['p'] in V and a['acc']]
        end = grp[-1]['end']
        pts.append((t0, base(t0) - .3))
        for q, a in enumerate(accs):
            h = {1: 1.4, 2: 3.0, 3: 4.6}[a['acc']] * g * (1 - .22 * min((a['t'] - t0) / span, 1))
            last = q == len(accs) - 1
            pk = a['t'] + a['d'] * (.35 if last and end != '?' else .55)
            if end == '?' and last:
                pts.append((a['t'], base(a['t']) - 1.2 * g))
                continue
            if a['t'] - .09 > pts[-1][0] + .03:
                pts.append((a['t'] - .05, base(a['t']) - .2))
            pts.append((pk, base(pk) + h))
            fall = min(a['end'] + .04, t1 - .02) if last else a['end'] + .08
            nxt = accs[q + 1]['t'] - .06 if not last else 9e9
            if fall < nxt:
                pts.append((max(fall, pk + .03), base(fall) + (0 if not last else -.4 * g if end == ',' else -1.8 * g)))
        for ph in grp[:-1]:  # a small lift at a join, so the ear waits
            pass
        if end == '?':
            pts.append((t1, base(t1) + 7.5 * g))
        elif end == ',':
            pts.append((t1, base(t1) + 1.8 * g))
        else:
            pts.append((t1, base(t1) - (who['fall'] - 1.2) * (g ** .5) * .8))
        pts.append((t1 + .02, pts[-1][1]))
    pts.sort()
    P0 = np.array(pts)
    keep = np.concatenate([[True], np.diff(P0[:, 0]) > .004])
    P0 = P0[keep]
    t = np.arange(n) / 1000
    st = np.interp(t, P0[:, 0], P0[:, 1])
    k = np.hanning(75)
    k /= k.sum()
    st = np.convolve(np.pad(st, 37, mode='edge'), k, 'valid')[:n]
    # voiced consonants pull the pitch down a little as the pressure drops
    dip = np.zeros(n)
    for ph in line:
        for a in ph['segs']:
            if (a['p'] in F and F[a['p']][2]) or (a['p'] in P and P[a['p']][2]):
                dip[int(a['t'] * 1000):int(a['end'] * 1000)] = -.7
    dip = np.convolve(dip, np.hanning(41) / np.hanning(41).sum(), 'same')
    return who['f0'] * 2 ** ((st + dip) / 12)


# ---------------------------------------------------------- source and tract

def _smooth(x, w):
    k = np.hanning(w + 2)[1:-1]
    k /= k.sum()
    return np.convolve(np.pad(x, w // 2, mode='edge'), k, 'valid')[:len(x)]


def res(f, bw, z):
    """Klatt's digital resonator, unity gain at DC. One row per frame."""
    r = np.exp(-np.pi * bw / C.sr)
    b = 2 * r * np.cos(TAU * f / C.sr)
    c = -r * r
    return (1 - b - c)[:, None] / (1 - z * (b[:, None] + z * c[:, None]))


def shape_noise(n, peaks, lo):
    """Noise through parallel resonances, as from a constriction near the lips."""
    m = _good(n + 512)
    X = np.fft.rfft(R.standard_normal(m))
    f = np.fft.rfftfreq(m, 1 / C.sr)
    h = sum(g / np.sqrt(1 + ((f - c) / (bw / 2)) ** 2) ** 1.6 for c, bw, g in peaks)
    h *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 6) / np.sqrt(1 + (f / 11000) ** 8)
    y = np.fft.irfft(X * h, m)[:n]
    return y / (np.std(y) + 1e-9)


def dry(i):
    """The naked voice of a line, level 1 = an average stressed vowel."""
    who = WHO[LINES[i]['who']]
    seed('voice ' + i)
    tr = tracks(parse(SAY[i]), who)
    n = ns(tr['total'])
    x1 = np.arange(n) / C.sr * 1000
    up = lambda v: np.interp(x1, np.arange(tr['n']) + .5, v)
    f0 = up(tr['f0'])
    t = np.arange(n) / C.sr
    f0 = f0 * (1 + who['jit'] * np.interp(t, np.arange(0, tr['total'] + .02, .009), R.standard_normal(len(np.arange(0, tr['total'] + .02, .009)))))
    if who['wav']:  # an old voice is never quite still
        f0 = f0 * (1 + who['wav'] * np.sin(TAU * phase(5.1 + .7 * np.sin(TAU * .6 * t), n)) * (.6 + .4 * np.sin(TAU * .37 * t + 1)))
    av = up(_smooth(tr['av'], 13))
    ah = up(_smooth(tr['ah'], 5))
    p = phase(f0, n) % 1.0
    # glottal flow derivative: opens slowly, shuts hard
    oq = who['oq']
    u = p / oq
    g = np.where(p < oq, 2 * u - 3 * u * u, 0.0)
    g = g / np.std(g)
    tilt = who['tilt']
    a = np.exp(-TAU * tilt / C.sr)
    g = flt(g, ('lp', tilt * 1.6, .5))
    if who is WHO['director']:
        g = g * (1 + .35 * np.sign(np.sin(np.pi * phase(f0, n))) * .5)
    asp = noise(n, -2, 150, 9000)
    pulse_ = .35 + .65 * np.clip(np.sin(np.pi * np.clip(u, 0, 1)), 0, 1)
    voiced = g * av
    breath = asp * (who['breath'] * 3.2 * av * pulse_ + ah * 4.5)
    sc = who['tract']
    Fs = [_smooth(tr['F'][c], 11) * sc for c in range(3)]
    nas = _smooth(tr['nas'], 15)
    b1 = _smooth(tr['b1'], 9)

    def H(extra):
        def fn(tm, z):
            k = np.clip((tm * 1000).astype(int), 0, tr['n'] - 1)
            f1, f2, f3 = (Fs[c][k] for c in range(3))
            na = nas[k]
            h = res(f1, 55 + .04 * f1 + 70 * na + extra + 180 * b1[k], z)
            h = h * res(f2, 60 + .025 * f2 + 90 * na + extra * .4, z) * res(np.maximum(f3, f2 + 200), 90 + .03 * f3 + 90 * na, z)
            o = np.ones(len(k))
            for f, bw in ((3450, 230), (4300, 320), (5300, 450), (6300, 600), (7300, 800), (8400, 1000)):
                h = h * res(o * f * sc, o * bw, z)
            fz = 270 + 200 * na
            return h * res(o * 270, o * 110, z) / res(fz, o * 110, z)
        return fn
    y = tvf(voiced, H(0), nfft=2048) + tvf(breath, H(140), nfft=2048) * .22
    ref = np.sqrt(np.mean(y[av > .7] ** 2)) if np.any(av > .7) else np.std(y)
    y = y / (ref + 1e-9)
    for t0, d, lv, sp, lo, vo, kind, a in tr['noises']:
        m = ns(d)
        if m < 32:
            continue
        e = np.arange(m) / m
        q = shape_noise(m, tuple((f * (1 + (sc - 1) * .6), bw, gg) for f, bw, gg in sp), lo)
        if kind == 'burst':
            w = np.exp(-np.arange(m) / C.sr / (a['fr'] * .8)) * np.clip(np.arange(m) / 20, 0, 1) * 1.6
        elif kind == 'aff':
            w = (.55 + .9 * np.exp(-e * 9)) * np.clip(np.arange(m) / 30, 0, 1) * np.clip((1 - e) / .4, 0, 1) ** .8
        else:
            w = np.clip(e / .3, 0, 1) ** 1.2 * np.clip((1 - e) / .22, 0, 1)
        i0 = ns(max(t0, 0))
        if vo and kind == 'fric':
            pp = pulse_[i0:i0 + m]
            w[:len(pp)] *= .45 + pp
        add(y, q * w * db(lv), i0)
    return y, tr


# --------------------------------------------------------------- loudspeakers

def level(x):
    """A broadcast engineer's hand: quiet consonants up, loud vowels down."""
    x = x / (np.sqrt(np.mean(x[np.abs(x) > .05] ** 2)) + 1e-9) * .16
    return comp(x, -24, 2.6, .004, .09, 6)


def pa(x):
    # a horn in a corridor ceiling: no lows, a honk, the wall opposite 58 ms later
    x = level(x)
    x = flt(x, ('hp4', 210), ('lp4', 6200), ('pk', 560, 1.6, 2.5), ('pk', 1650, 1.8, 3), ('pk', 2900, 1.6, 5), ('nt', 4650, 3))
    x = drive(x, 1.7, .08, k=2)
    y = x + .16 * flt(np.concatenate([np.zeros(ns(.058)), x])[:len(x)], ('lp', 2600), ('hp', 350))
    y = y + .05 * flt(np.concatenate([np.zeros(ns(.091)), x])[:len(x)], ('lp', 1800), ('hp', 400))
    return y + .10 * conv(y, space(.22, .35, .004, 8, .012))


def phone(x, noise_=.010, crackle=2.2, grit=1.6):
    x = level(flt(x, ('hp', 180), ('pk', 430, .9, 4), ('hs', 1500, .7, 5)))
    x = flt(x, ('hp4', 300), ('lp4', 3400), ('pk', 1000, .8, 2), ('pk', 2500, 1.1, 4))
    x = drive(x, grit, .05, k=2)
    n = len(x)
    y = x + noise_ * noise(n, -2, 300, 3400) + noise_ * .5 * flt(np.sign(np.sin(TAU * 60 * np.arange(n) / C.sr)), ('hp4', 300), ('lp', 1500))
    ks = [burst(.004, .0005, 500, 3400) for _ in range(4)]
    y = y + .035 * scatter(n / C.sr, crackle, ks, 1.6)[:n]
    return flt(y, ('hp4', 280), ('lp4', 3500))


def chest(x):
    # a megaphone where his heart was
    x = level(x)
    lo = flt(x, ('lp', 300))
    x = flt(x, ('hp4', 260), ('pk', 800, 1.5, 5), ('pk', 2300, 1.3, 7), ('lp4', 4600))
    x = drive(x, 5.5, .22) * .5
    x = flt(x, ('hp', 240), ('lp4', 4800), ('pk', 1350, 3, 3))
    r = x * np.sin(TAU * 47 * np.arange(len(x)) / C.sr)
    y = x + .16 * r + .7 * drive(lo, 3, k=2)
    y = y + .22 * flt(np.concatenate([np.zeros(ns(.034)), y])[:len(y)], ('lp', 2200))
    return y + .10 * conv(y, space(.2, .3, .003, 8, .01))


CHAIN = {'model': pa, 'iris': phone, 'director': chest, 'caller': lambda x: phone(x, .006, .8, 1.3)}
LOUD = {'model': -13.5, 'iris': -14.5, 'director': -11.5, 'caller': -14.0}


def render(i):
    x, tr = dry(i)
    who = LINES[i]['who']
    y = CHAIN[who](x)
    y = y[:ns(tr['total'])]  # 130 ms after the last sound: room, then nothing
    y = hann_fade(y, .004, .07)
    y = finish(y, LOUD[who], -3.0, .02, squash=7, trim=who in ('model', 'director'), floor=-50)
    os.makedirs(OUT, exist_ok=True)
    write_wav(os.path.join(OUT, i + '.wav'), y)


assert set(SAY) == set(LINES), set(SAY) ^ set(LINES)
