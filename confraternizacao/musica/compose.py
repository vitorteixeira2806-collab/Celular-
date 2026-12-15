#!/usr/bin/env python3
"""
Trilha do video de confraternizacao: "Jingle Bells" ("Bate o Sino") em
arranjo pop/dance alegre, instrumental, 74 s, 120 BPM, Sol maior -> La maior.

Musica: "Jingle Bells", James Lord Pierpont, 1857 -- dominio publico.
O arranjo (harmonia, groove, contracantos, viradas, final) e original, feito
aqui em codigo; nao imita nenhuma gravacao moderna nem "Jingle Bell Rock".

Forma (compasso = 2 s, tempo = 0,5 s, 4/4 estrito, sem mudanca de andamento):
  INTRO    0-8   G  sinos de treno + celesta/glockenspiel no refrao (m1-m4)
  VERSE    8-24  G  "Dashing through the snow ..." trompete com surdina 8va +
                    pizzicato (+ celesta), groove leve; 20-24 s "laughing all
                    the way": prato splash, metais respondem nos contratempos
                    + glock uma terca acima, depois "ha-ha-HA!" dos metais
                    (legenda "muitas risadas")
  CHORUS1 24-40  G  banda completa, metais no tema, glock 8va, chimbal aberto
                    nos contratempos, pratos em 30 s e 36 s, "HEY!" em 39 s
  BREAK   40-48  G  celesta + vibrafone no refrao, pad quente filtrado,
                    build 44-48 (filtro abre), E7 em 47 s como pivo p/ La maior
  CHORUS2 48-64  A  refrao (2a metade) um tom acima, contracanto de cordas
                    (linha propria, entre o trompete e o glock 8va), metais
                    uma oitava abaixo do trompete, pandeirola
  OUTRO   64-68  A  "one - horse - o - pen" alargado, quatro golpes em
                    crescendo (64, 65, 66, 67) ate o 68
  FINAL   68-74  A  "SLEIGH!" tutti em 68 s, ressoa e some ate o silencio

Run from /home/user/Celular-/confraternizacao:

    python3 musica/compose.py            # compose + render + master + verify
    python3 musica/compose.py --verify   # only re-run the checks on trilha.wav

Pipeline (fully reproducible, fixed random seed):
  1. Compose the arrangement in code (mido)          -> musica/trilha.mid
  2. Render instrument groups ("stems") with the fluidsynth CLI
     (fast render, 48 kHz, FluidR3_GM, reverb + chorus on)
  3. Measure fluidsynth's engine latency on a calibration render and shift
     every stem back by it, so notes land sample-accurately on the grid
  4. numpy FX: noise risers, reverse cymbals, downlifter, sub hits tuned to
     the chord roots, layered synth kick, kick-driven "pump" on pads/bass,
     filter build
  5. Per-stem chain (stem_chain), per-bus peak limiters whose ceiling is
     lifted on the hits, mix, bus compression (threshold raised on the final
     hit and on the 64-67 tag), a gain staircase on the four tag stabs
     (TAG_RAMP_DB), true-peak (4x oversampled) look-ahead
     limiter, two-pass loudness normalisation (ffmpeg loudnorm measurement)
     to -14 LUFS with the WAV at <= -1.5 dBTP (MASTER_TP); the written WAV
     is then encoded with ffmpeg's AAC at 160k and 256k (what video.py
     muxes) and, where the decoded AAC would overshoot, the limiter ceiling
     gets a local dip until the AAC true peak is <= -1.0 dBTP (AAC_TP_MAX);
     fade to digital silence, TPDF dither
                                                      -> musica/trilha.wav
  6. Write musica/estrutura.json and run the verification report.

Dependencies: fluidsynth, ffmpeg/ffprobe, python3 + numpy, mido, scipy.
scipy is NOT part of the base toolset: install it once with
    pip install scipy
(it provides the Butterworth/zero-phase filters and the min/max/median
filters used by the limiter and the click check).
"""
import json
import math
import os
import random
import re
import subprocess
import sys
import wave

import numpy as np
import mido
try:
    from scipy import signal as sps
    from scipy import ndimage
except ImportError:                      # pragma: no cover
    sys.exit('compose.py needs scipy:  pip install scipy')

HERE = os.path.dirname(os.path.abspath(__file__))
SF2 = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
BUILD = os.environ.get('TRILHA_BUILD', '/tmp/claude-0/trilha_build')

SR = 48000
BPM = 120
TPB = 480                      # ticks per quarter note
BEAT = 60.0 / BPM              # 0.5 s
BAR = 4 * BEAT                 # 2.0 s
DUR = 74.0
NFRAMES = int(round(DUR * SR))  # 3,552,000
RENDER_END = 76.0              # MIDI keeps running past 74 s so tails exist

TARGET_LUFS = -14.0
TARGET_TP = -1.0          # spec limit (true peak of the WAV)
MASTER_TP = -1.5          # mastering aim: headroom for the lossy AAC deliverables
AAC_TP_MAX = -1.0         # the 160k AAC encode (WhatsApp) must stay under this

OUT_MID = os.path.join(HERE, 'trilha.mid')
OUT_WAV = os.path.join(HERE, 'trilha.wav')
OUT_JSON = os.path.join(HERE, 'estrutura.json')

SECTIONS = [
    ('INTRO', 0.0, 8.0),
    ('VERSE', 8.0, 24.0),
    ('CHORUS1', 24.0, 40.0),
    ('BREAK', 40.0, 48.0),
    ('CHORUS2', 48.0, 64.0),
    ('OUTRO', 64.0, 68.0),
    ('FINAL', 68.0, 74.0),
]
ACCENTS = [
    dict(t=0.0, name='start'),
    dict(t=8.0, name='verse'),
    dict(t=20.0, name='laughing'),
    dict(t=24.0, name='drop1'),
    dict(t=30.0, name='swap'),          # chorus-1 crash (+ timpani; video cut)
    dict(t=36.0, name='strobe'),        # chorus-1 crash (+ timpani; video cut)
    dict(t=39.0, name='hey'),
    dict(t=40.0, name='break'),
    dict(t=44.0, name='build'),
    dict(t=47.0, name='pivot'),
    dict(t=48.0, name='drop2'),
    dict(t=54.0, name='ch2_crash_a'),
    dict(t=60.0, name='ch2_crash_b'),
    dict(t=64.0, name='tag_one'),
    dict(t=65.0, name='tag_horse'),
    dict(t=66.0, name='tag_o'),
    dict(t=67.0, name='tag_pen'),
    dict(t=68.0, name='final'),
]
ACCENT_TIMES = [a['t'] for a in ACCENTS]

# --------------------------------------------------------------------------
# Harmony.  One entry per bar (0-indexed, bar i starts at 2*i s), each a pair
# of half-bar chords (beats 1-2, beats 3-4).
# --------------------------------------------------------------------------
def _bars(*names):
    return [[n, n] for n in names]


CHART = (
    [['G', 'G'], ['Em', 'Em'], ['Am7', 'D7sus4'], ['G', 'G']] +            # INTRO    0-3
    _bars('G', 'G', 'G', 'C', 'C', 'D', 'D7', 'G') +                         # VERSE    4-11
    _bars('G', 'G', 'G', 'G', 'C') + [['G(no3)', 'G']] + _bars('A7', 'D7') +  # CHORUS1 12-19
    [['Em', 'Em'], ['C', 'C'], ['Am7', 'D7sus4'], ['G', 'E7']] +            # BREAK   20-23
    _bars('A', 'A', 'A', 'A', 'D') + [['A(no3)', 'A']] + _bars('E7', 'A') +  # CHORUS2 24-31
    [['A', 'C#m'], ['D', 'E7']] +                                            # OUTRO   32-33
    _bars('A', 'A', 'A')                                                     # FINAL   34-36
)

# voicings: keys = mid-register chord (piano stabs), pad = warm voicing,
# str = string section, bass = low root (E1..D2), hi = glock chord tones
CH = {
    'G':      dict(keys=[62, 67, 71],     pad=[55, 62, 67, 71], str=[59, 62, 67, 71, 74], bass=31),
    'Em':     dict(keys=[64, 67, 71],     pad=[52, 59, 64, 67], str=[59, 64, 67, 71, 76], bass=28),
    'C':      dict(keys=[60, 64, 67],     pad=[48, 55, 64, 67], str=[60, 64, 67, 72, 76], bass=36),
    'Am7':    dict(keys=[60, 64, 67, 69], pad=[45, 55, 60, 64], str=[57, 60, 64, 67, 72], bass=33),
    'D7':     dict(keys=[60, 62, 66, 69], pad=[50, 57, 60, 66], str=[57, 62, 66, 72, 74], bass=38),
    'D7sus4': dict(keys=[60, 62, 67, 69], pad=[50, 57, 60, 67], str=[57, 62, 67, 72, 74], bass=38),
    'D':      dict(keys=[62, 66, 69],     pad=[50, 57, 62, 66], str=[57, 62, 66, 69, 74], bass=38),
    'A7':     dict(keys=[61, 64, 67, 69], pad=[45, 57, 61, 67], str=[52, 57, 61, 64, 67], bass=33),
    'E7':     dict(keys=[62, 64, 68, 71], pad=[52, 59, 62, 68], str=[56, 62, 64, 68, 71], bass=28),
    'A':      dict(keys=[61, 64, 69],     pad=[45, 57, 61, 64], str=[57, 61, 64, 69, 73], bass=33),
    'C#m':    dict(keys=[61, 64, 68],     pad=[49, 56, 61, 64], str=[56, 61, 64, 68, 73], bass=37),
    # open fifths under the upper-neighbour C5 / D5 ("fun it is"): no 3rd to rub against
    'G(no3)': dict(keys=[62, 67, 74],     pad=[55, 62, 67, 74], str=[55, 62, 67, 74, 79], bass=31),
    'A(no3)': dict(keys=[64, 69, 76],     pad=[57, 64, 69, 76], str=[57, 64, 69, 76, 81], bass=33),
}
CHORD_PCS = {k: sorted(set(p % 12 for p in v['keys'] + [v['bass']])) for k, v in CH.items()}
G_MAJOR_PCS = {7, 9, 11, 0, 2, 4, 6}
A_MAJOR_PCS = {9, 11, 1, 2, 4, 6, 8}
KEY_CHANGE_T = 48.0
NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def nn(m):
    return f'{NOTE_NAMES[m % 12]}{m // 12 - 1}'


def chord_at(bar, beat=0.0):
    return CHART[bar][0 if beat < 2.0 else 1]


def key_pcs_at(t):
    return G_MAJOR_PCS if t < KEY_CHANGE_T else A_MAJOR_PCS


# --------------------------------------------------------------------------
# Melodies: one list per measure of (MIDI pitch, duration in beats).
# Jingle Bells (Pierpont, 1857, public domain), exactly as the spec tables.
# --------------------------------------------------------------------------
D4, E4, Fs4, G4, A4, B4, C5, Cs5, D5, E5 = 62, 64, 66, 67, 69, 71, 72, 73, 74, 76
VERSE_G = [                                    # "Dashing through the snow ..."
    [(D4, 1), (B4, 1), (A4, 1), (G4, 1)],
    [(D4, 3), (D4, .5), (D4, .5)],
    [(D4, 1), (B4, 1), (A4, 1), (G4, 1)],
    [(E4, 4)],
    [(E4, 1), (C5, 1), (B4, 1), (A4, 1)],
    [(Fs4, 4)],
    [(D5, 1), (D5, 1), (C5, 1), (A4, 1)],      # "laughing all the
    [(B4, 4)],                                 #  way"
]
CHORUS_G = [                                   # "Jingle bells, jingle bells ..."
    [(B4, 1), (B4, 1), (B4, 2)],
    [(B4, 1), (B4, 1), (B4, 2)],
    [(B4, 1), (D5, 1), (G4, 1.5), (A4, .5)],
    [(B4, 4)],
    [(C5, 1), (C5, 1), (C5, 1.5), (C5, .5)],
    [(C5, 1), (B4, 1), (B4, 1), (B4, .5), (B4, .5)],
    [(B4, 1), (A4, 1), (A4, 1), (B4, 1)],
    [(A4, 2), (D5, 2)],                        # D5 at beat 3 = "HEY!"
]
CHORUS2_A = [                                  # second half of the chorus, in A
    [(Cs5, 1), (Cs5, 1), (Cs5, 2)],
    [(Cs5, 1), (Cs5, 1), (Cs5, 2)],
    [(Cs5, 1), (E5, 1), (A4, 1.5), (B4, .5)],
    [(Cs5, 4)],
    [(D5, 1), (D5, 1), (D5, 1.5), (D5, .5)],   # "Oh what fun it is": dotted, like chorus 1
    [(D5, 1), (Cs5, 1), (Cs5, 1), (Cs5, .5), (Cs5, .5)],
    [(E5, 1), (E5, 1), (D5, 1), (B4, 1)],
    [(A4, 4)],
]
TAG_A = [[(E5, 2), (E5, 2)], [(D5, 2), (B4, 2)]]                        # "one-horse o-pen"
FINAL_NOTE = A4                                                          # "SLEIGH!"
for _m in VERSE_G + CHORUS_G + CHORUS2_A + TAG_A:
    assert abs(sum(d for _, d in _m) - 4.0) < 1e-9, _m

# Chorus-2 string counter-melody (A major, long notes).  It lives in its OWN
# octave: between the trumpet tune (C#5-E5) and the flute/glock octave double
# (A5-E6), always a 3rd-6th under that double -- no unisons, no 2nds with it.
COUNTER_A = [                        #               chord | tune 8va
    [(81, 4)],                       # A5            | A   | C#6
    [(76, 2), (81, 2)],              # E5 A5         | A   | C#6
    [(81, 2), (76, 2)],              # A5 E5         | A   | C#6 E6 / A5 B5
    [(76, 2), (78, 2)],              # E5 F#5        | A   | C#6
    [(81, 2), (78, 2)],              # A5 F#5        | D   | D6
    [(81, 2), (76, 2)],              # A5 E5         | A   | D6 C#6 / C#6
    [(83, 2), (80, 2)],              # B5 G#5        | E7  | E6 E6 / D6 B5
    [(76, 4)],                       # E5            | A   | A5
]


def mel_events(measures, bar0):
    """(start beat, duration in beats, pitch) for a list of measures."""
    out, t = [], bar0 * 4.0
    for meas in measures:
        for p, d in meas:
            out.append((t, d, p))
            t += d
    return out


# --------------------------------------------------------------------------
# Channels: program, CC7 volume, CC10 pan, CC91 reverb, CC93 chorus, stem.
# Channel 16 is a second drum-kit track (written on MIDI channel 9) holding
# only the sleigh bells / bell tree / tambourine, rendered as its own stem;
# channel 17 likewise holds the hi-hats (closed / pedal / open, so the open
# hat is still choked by the next pedal hat), so their level is independent.
# --------------------------------------------------------------------------
CHANNELS = {
    0:  dict(name='Warm Pad',            prog=89, vol=92,  pan=64, rev=80, cho=50, stem='pads'),
    1:  dict(name='Piano (house stabs)', prog=0,  vol=100, pan=48, rev=40, cho=0,  stem='keys'),
    2:  dict(name='Pizzicato Strings',   prog=45, vol=100, pan=44, rev=56, cho=0,  stem='keys'),
    3:  dict(name='Celesta',             prog=8,  vol=110, pan=58, rev=64, cho=10, stem='bells'),
    4:  dict(name='Finger Bass',         prog=33, vol=110, pan=64, rev=0,  cho=0,  stem='bass'),
    5:  dict(name='Synth Bass',          prog=38, vol=84,  pan=64, rev=0,  cho=0,  stem='bass'),
    6:  dict(name='Lead Trumpet',        prog=56, vol=110, pan=62, rev=44, cho=0,  stem='lead'),
    7:  dict(name='Brass Section',       prog=61, vol=92,  pan=68, rev=48, cho=10, stem='brass7'),
    8:  dict(name='Strings',             prog=48, vol=96,  pan=64, rev=72, cho=25, stem='pads'),
    9:  dict(name='Drums',               prog=0,  vol=110, pan=64, rev=22, cho=0,  stem='drums'),
    10: dict(name='Orchestra Hit',       prog=55, vol=100, pan=64, rev=50, cho=0,  stem='hits'),
    11: dict(name='Glockenspiel',        prog=9,  vol=92,  pan=92, rev=70, cho=0,  stem='bells'),
    12: dict(name='Mute Tpt/Flute/Vibes', prog=59, vol=104, pan=64, rev=56, cho=0,  stem='lead'),
    13: dict(name='Timpani',             prog=47, vol=100, pan=64, rev=50, cho=0,  stem='drums'),
    14: dict(name='High Strings',        prog=48, vol=100, pan=44, rev=76, cho=20, stem='pads'),
    15: dict(name='Synth Brass Stabs',   prog=62, vol=88,  pan=64, rev=40, cho=0,  stem='brass'),
    16: dict(name='Sleigh Bells & Perc', prog=0,  vol=110, pan=64, rev=22, cho=0,  stem='perc', midi=9),
    17: dict(name='Hi-hats',             prog=0,  vol=110, pan=64, rev=22, cho=0,  stem='hats', midi=9),
}
STEMS = ['drums', 'hats', 'perc', 'bass', 'keys', 'bells', 'pads', 'lead', 'brass7', 'brass', 'hits']
# per-stem fluidsynth options.  The FluidR3 Brass Section preset carries its own
# large reverb send (wet/dry -1.5 dB even at CC91 0), which smears the repeated
# "jin-gle bells" notes: its stem is rendered with the reverb return at 0.2
# (wet/dry about -13 dB) instead of 0.75.
STEM_FS_EXTRA = {'brass7': ['-o', 'synth.reverb.level=0.2']}
# The FluidR3 Synth Brass (GM 62) stereo sample pair is partly out of phase
# (L/R correlation -0.4, -5..-7 dB in every band when summed to mono), so the
# stem is folded to ONE channel of the pair and re-panned in numpy.
SYNTH_BRASS_PAN = 84      # 0..127, right of centre (call-and-response vs piano/pizz)
# GM programs used on channel 12 (program changes at the section edges)
MUTE_TPT, FLUTE, VIBES = 59, 73, 11
JB_PRE = 0.04      # sleigh-bell notes start 20 ms early: the GM jingle sample's
                   # main shake transient comes ~25 ms after its note-on
LEAD_CH, BRASS_CH, FLUTE_CH, CELESTA_CH, GLOCK_CH, HATS_CH = 6, 7, 12, 3, 11, 17
# Slow GM brass attacks: note-ons are written a few ticks EARLY (note-offs stay
# on the grid) so the perceived attack (-6 dB point of the envelope) lands
# 3-6 ms after the beat, like the clap.  Measured -6 dB points before:
# Lead Trumpet +8 ms, Brass Section +21 ms, mute trumpet +16 ms, flute +40 ms.
PRE_TICKS = {LEAD_CH: 5, BRASS_CH: 14}   # applied to every note of these channels
TUNE12_PRE_TICKS = 10                    # ch 12 mute trumpet / flute (passed to tune())
# which channel carries the tune in each section, and its octave offset
# (used by verify() to check the MIDI melody against the tables)
LEAD_MAP = {'INTRO': (CELESTA_CH, 12), 'VERSE': (FLUTE_CH, 12), 'CHORUS1': (LEAD_CH, 0),
            'BREAK': (CELESTA_CH, 12), 'CHORUS2': (LEAD_CH, 0), 'OUTRO': (LEAD_CH, 0),
            'FINAL': (LEAD_CH, 0)}

# GM drum notes
KICK, SIDE, SNARE, CLAP, CHH, FTOM, PHH, LTOM, OHH, LMTOM, HMTOM, CRASH, HTOM = \
    36, 37, 38, 39, 42, 41, 44, 45, 46, 47, 48, 49, 50
TAMB, SPLASH, CRASH2, SHAKER, JBELL, BTREE = 54, 55, 57, 82, 83, 84

# Tag 64-67 ("one - horse - o - pen"): every stab a clear step up.  The brass
# grows in velocity and voicing (66 and 67 get chords, 67 the trumpet 8va), so
# the steps are also steps in brightness; the level steps themselves come from
# TAG_RAMP_DB in the master (see there).
TAG_BRASS_VEL = (80, 86, 94, 100)         # Brass Section, tune 8vb, per stab
TAG_BRASS_CHORD_VEL = (0, 0, 80, 80)       # Brass Section chord tones on "o-" / "-pen"
TAG_SYNTH_BRASS_VEL = (64, 70, 80, 86)     # Synth Brass stabs, per stab
TAG_PEN_8VA_VEL = 84                       # Lead Trumpet B5 over the "-pen" B4
VERSE_CRASH_VEL = (100, 78)                # crash + crash 2 on the verse downbeat (8.0 s)


# --------------------------------------------------------------------------
# Arrangement container
# --------------------------------------------------------------------------
class Arrangement:
    def __init__(self, seed=20261214):
        self.ev = {ch: [] for ch in CHANNELS}
        self.rng = random.Random(seed)
        self.kicks = []          # (seconds, velocity) for the layered synth kick

    @staticmethod
    def tick(beat):
        return int(round(beat * TPB))

    def note(self, ch, beat, dur, pitch, vel, human=6, pre=None):
        """pre: note-on this many ticks early (default PRE_TICKS of the channel)"""
        if human:
            vel += self.rng.randint(-human, human)
        vel = max(1, min(127, int(round(vel))))
        pre = PRE_TICKS.get(ch, 0) if pre is None else pre
        t0 = max(0, self.tick(beat) - pre)
        t1 = max(t0 + 1, self.tick(beat + dur))
        self.ev[ch].append((t0, 3, ('note_on', pitch, vel)))
        self.ev[ch].append((t1, 0, ('note_off', pitch, 0)))
        if ch == 9 and pitch == KICK:
            self.kicks.append((beat * BEAT, vel))

    def chord(self, ch, beat, dur, pitches, vel, human=6, pre=None):
        for p in pitches:
            self.note(ch, beat, dur, p, vel, human, pre)

    def cc(self, ch, beat, ctl, val, order=1):
        self.ev[ch].append((self.tick(beat), order, ('cc', ctl, int(max(0, min(127, round(val)))))))

    def cc_ramp(self, ch, b0, b1, ctl, v0, v1, step=0.125, curve=1.0):
        n = max(1, int(round((b1 - b0) / step)))
        for i in range(n + 1):
            u = i / n
            self.cc(ch, b0 + (b1 - b0) * u, ctl, v0 + (v1 - v0) * (u ** curve))

    def program(self, ch, beat, prog):
        self.ev[ch].append((self.tick(beat), -3, ('program', prog, 0)))

    def tune(self, ch, events, vel, transpose=0, legato=0.88, max_dur=None, human=3, pre=None):
        """Play melody events; downbeats and long notes slightly accented."""
        for (t, d, p) in events:
            v = vel + (5 if abs(t % 4.0) < 1e-9 else 0) + (3 if d >= 2 else 0)
            dd = d * legato if max_dur is None else min(d * legato, max_dur)
            self.note(ch, t, dd, p + transpose, v, human, pre)


def b(bar, beat=0.0):
    """absolute beat number for bar index + beat position (in beats)"""
    return bar * 4 + beat


def step_below(root, t):
    """diatonic step below a bass root (for approach notes)"""
    pcs = key_pcs_at(t)
    return root - 1 if (root - 1) % 12 in pcs else root - 2


# --------------------------------------------------------------------------
# Composition
# --------------------------------------------------------------------------
def compose():
    A = Arrangement()
    # ---- channel setup at tick 0 (before any note) ----
    for ch, c in CHANNELS.items():
        A.ev[ch].append((0, -3, ('program', c['prog'], 0)))
        for ctl, val in ((7, c['vol']), (10, c['pan']), (91, c['rev']), (93, c['cho']),
                         (11, 127), (64, 0)):
            A.ev[ch].append((0, -2, ('cc', ctl, val)))

    # expression (CC11) per section for the sustained layers (pad, strings)
    for bar, pad, strg in ((0, 100, 70), (4, 84, 70), (12, 74, 112), (20, 96, 84),
                           (24, 76, 120), (32, 96, 110), (34, 127, 127)):
        A.cc(0, b(bar), 11, pad, order=-1)
        A.cc(8, b(bar), 11, strg, order=-1)

    def sleigh(t0, t1, step, vels, human=4, dur=0.2):
        """sleigh bells from beat t0 to t1 (exclusive) every `step` beats,
        velocity pattern `vels` (list or callable(i, beat))"""
        n = int(round((t1 - t0) / step))
        for i in range(n):
            tb = t0 + i * step
            v = vels(i, tb) if callable(vels) else vels[i % len(vels)]
            if v > 0:
                A.note(16, max(0.0, tb - JB_PRE), dur, JBELL, v, human)

    def pizz_arp(bar, vel, steps=(0, 2, 1, 3, 0, 2, 1, 3), every=0.5, accent=10, transpose=0):
        for k, idx in enumerate(steps):
            tb = b(bar) + k * every
            c = CH[chord_at(bar, k * every)]['pad']
            A.note(2, tb, min(every, 0.5) * 0.9, c[idx % len(c)] + transpose,
                   vel + (accent if k * every % 1 == 0 else 0))

    def half_chords(ch, bar, vel, key='pad', dur_scale=1.0, human=4):
        for half in (0, 2):
            A.chord(ch, b(bar, half), 2.0 * dur_scale, CH[chord_at(bar, half)][key], vel, human)

    # ================= INTRO (bars 0-3, 0-8 s) =================
    A.note(16, 0.0, 6.0, BTREE, 70, human=0)                   # bell-tree sweep at t = 0
    # sleigh-bell 8ths, a real crescendo (vel 40 -> 118, downbeats +8)
    sleigh(b(0), b(3, 3), 0.5, lambda i, tb: min(118, 40 + 2.8 * i + (8 if i % 2 == 0 else 0)))
    for bar in (0, 1):                                          # soft 16ths under the held B5s
        sleigh(b(bar, 2.25), b(bar, 4.25), 0.5, lambda i, tb: 40)
    sleigh(b(3, 3), b(4), 0.25, lambda i, tb: 80 + 4 * i)       # shake into the verse
    intro_hook = mel_events(CHORUS_G[:4], 0)
    A.tune(CELESTA_CH, intro_hook, 100, transpose=12)
    A.tune(GLOCK_CH, intro_hook, 100, transpose=12, max_dur=1.5)
    for bar in range(4):
        half_chords(0, bar, 64 + 4 * bar)
        pizz_arp(bar, 68 + 3 * bar, transpose=12)               # sparkle, not boom
    for bar in range(4):                                        # clap-along + soft bass from 0.0
        for p in (1, 3):
            if bar == 3 and p == 3:
                continue
            A.note(9, b(bar, p), 0.25, CLAP, (62, 64, 66, 70)[bar])
        for half in (0, 2):
            A.note(4, b(bar, half), 1.8, CH[chord_at(bar, half)]['bass'] + 12, 68 if bar < 2 else 62)
            if bar >= 2:                                        # bars 3-4: the real octave joins
                A.note(4, b(bar, half), 1.8, CH[chord_at(bar, half)]['bass'], 60)
    # glock answers in the gaps of the held "bells" (bars 0-1, beats 3.5-4.5)
    for bar, arp in ((0, (86, 91, 95)), (1, (88, 91, 95))):     # D6 G6 B6 | E6 G6 B6
        for j, m in enumerate(arp):
            A.note(GLOCK_CH, b(bar, 2.5 + 0.5 * j), 0.45, m, 80 + 4 * j, human=2)
    # snare roll + riser 7.0-8.0 into the downbeat at 8.0 (16th breath at the end)
    roll = [b(3, 2) + i * 0.25 for i in range(4)] + [b(3, 3) + i * 0.125 for i in range(6)]
    for j, tb in enumerate(roll):
        A.note(9, tb, 0.1, SNARE, 46 + j * 6, human=2)

    # ================= VERSE (bars 4-11, 8-24 s) =================
    # verse downbeat 8.0 (the video flashes here): crash + a softer second
    # cymbal, so the air band opens on the "one" after the shake and the roll
    A.note(9, b(4), 6.0, CRASH, VERSE_CRASH_VEL[0], human=2)
    A.note(9, b(4), 4.0, CRASH2, VERSE_CRASH_VEL[1], human=0)
    verse = mel_events(VERSE_G, 4)
    # mute trumpet 8va, played softly (velocity also closes the GM filter, so
    # it is darker / less buzzy); level made up with CC7 here and with
    # VERSE_LEAD_MAKEUP_DB on the lead stem
    A.cc(FLUTE_CH, b(4) - 0.1, 7, 127, order=-1)
    A.tune(FLUTE_CH, verse, 66, transpose=12, legato=0.9, pre=TUNE12_PRE_TICKS)
    A.cc(FLUTE_CH, b(12) - 0.2, 7, CHANNELS[FLUTE_CH]['vol'], order=-1)
    A.tune(2, verse, 80, transpose=0, max_dur=0.45)               # pizzicato doubling (bounce)
    A.tune(CELESTA_CH, [e for e in verse if e[0] >= b(8)], 66, transpose=12, max_dur=1.0)
    for bar in range(4, 12):
        ch_ = chord_at(bar)
        nxt = chord_at(bar + 1)
        r = CH[ch_]['bass']
        last = (bar == 11)
        laugh = bar in (10, 11)
        kv = 80 + 1.5 * (bar - 4)
        for p in (0, 1, 2, 3):
            if last and p == 3:
                continue
            A.note(9, b(bar, p), 0.25, KICK, kv + (6 if p == 0 else 0))
        for p in (1, 3):
            if last and p == 3:
                continue
            A.note(9, b(bar, p), 0.25, CLAP, 78)
            A.note(9, b(bar, p), 0.25, SNARE, 50)
        if laugh:                                               # "muitas risadas": clap-along
            for p in (0, 2):
                if last and p == 2:
                    continue
                A.note(9, b(bar, p), 0.25, CLAP, 80)
        for k in range(8):
            if last and k >= 4:
                break
            A.note(9, b(bar, k * 0.5), 0.2, CHH, 46 if k % 2 else 34)
        sleigh(b(bar), b(bar, 2 if last else 4), 0.5, [84, 60])
        # bouncy bass: root, octave pops, fifth, approach into the next chord
        fifth = r + 7
        tnext = (bar + 1) * BAR
        # approach the next bar from a diatonic step below only when the chord
        # changes; under a held chord the leading tone would rub (min 9th)
        # against the pad / piano tonic, so approach from the fifth instead
        appr = fifth if CH[nxt]['bass'] == r else step_below(CH[nxt]['bass'], tnext)
        pat = [(0, 0.9, r, 94), (1.0, 0.4, r + 12, 78), (1.5, 0.4, r, 80), (2.0, 0.9, fifth, 86),
               (3.0, 0.4, r + 12, 78), (3.5, 0.4, appr, 80)]
        for pos, d, nt, v in pat:
            if last and pos >= 3.0:
                break
            A.note(4, b(bar, pos), d, nt, v)
            if bar >= 8:
                A.note(5, b(bar, pos), d * 0.9, nt, v - 22)
        # offbeat piano stabs
        for k in (1, 3, 5, 7):
            if last and k >= 5:
                break
            v = 78 if bar == 10 else 70 + (6 if k in (3, 7) else 0)      # bar 10: part of the answer
            A.chord(1, b(bar, k * 0.5), 0.2, CH[ch_]['keys'], v)
        A.chord(0, b(bar), 4.0, CH[ch_]['pad'], 62)
        if bar >= 8:
            A.chord(8, b(bar), 4.0, CH[ch_]['str'][:3], 58 + 4 * (bar - 8))
    # "laughing all the way" flourish (20-24 s, caption "muitas risadas"):
    # bar 10 is a call-and-response -- the trumpet sings "laugh-ing all the",
    # and on every off-beat the brass answers with a short D7 stab while the
    # glock echoes a third above the tune (off the trumpet's own harmonics);
    # a splash marks 20.0.  Bar 11: the brass laughs back "ha - ha - HA!"
    A.note(9, b(10), 2.0, SPLASH, 90, human=0)
    answer = [[66, 69, 74], [66, 69, 72], [62, 66, 72], [66, 69, 74]]
    third_up = {D5: 78, C5: 76, A4: 72}                            # D->F#, C->E, A->C
    for j, (t, d, p) in enumerate([e for e in verse if b(10) <= e[0] < b(11)]):
        A.chord(BRASS_CH, t + 0.5, 0.3, answer[j], 92, human=2)
        A.chord(15, t + 0.5, 0.3, answer[j], 80, human=2)
        A.note(GLOCK_CH, t + 0.5, 0.4, third_up[p] + 12, 100, human=3)
    for tb, v, ch_notes in ((b(11, 1.0), 90, [71, 74, 79]), (b(11, 1.5), 94, [71, 74, 79]),
                            (b(11, 2.0), 104, [74, 79, 83])):
        A.chord(BRASS_CH, tb, 0.3 if tb < b(11, 2.0) else 0.7, ch_notes, v, human=2)
        A.chord(15, tb, 0.25 if tb < b(11, 2.0) else 0.5, ch_notes, v - 26, human=2)
    for i, m in enumerate([79, 83, 86, 91, 95, 98]):                       # glock run up
        A.note(GLOCK_CH, b(11, 2.0) + i * 0.125, 0.5, m, 70 + 4 * i, human=2)
    # drum fill 23.0-24.0 (16ths, crescendo; last 16th left to the riser)
    fill = [SNARE, SNARE, SNARE, SNARE, HTOM, HTOM, HMTOM]
    for i, n in enumerate(fill):
        A.note(9, b(11, 2) + i * 0.25, 0.22, n, 62 + i * 6, human=3)
    sleigh(b(11, 2), b(11, 3.75), 0.25, lambda i, tb: 60 + 6 * i)

    # ================= CHORUS (G: bars 12-19, A: bars 24-31) =================
    def chorus(bar0, second):
        lift = 6 if second else 0
        A.note(9, b(bar0), 8.0, CRASH, 118, human=2)
        A.note(9, b(bar0), 8.0, CRASH2, 88, human=2)
        A.note(9, b(bar0 + 4), 6.0, CRASH2, 92, human=3)
        A.note(9, b(bar0 + 3), 2.0, CRASH, 106, human=0)       # 30.0 / 54.0 (photo swap)
        A.note(9, b(bar0 + 6), 4.0, CRASH2, 110, human=0)      # 36.0 / 60.0 (strobes)
        for k in (3, 6):                                        # + timpani on the root
            A.note(13, b(bar0 + k), 1.5, CH[chord_at(bar0 + k)]['bass'] + 12, 90, human=0)
        A.note(13, b(bar0), 2.0, CH[chord_at(bar0)]['bass'] + 12, 104, human=0)   # timpani
        for k in range(8):
            bar = bar0 + k
            hey_bar = (not second and k == 7)
            # last 8th before the "one" tag stab (63.75-64.0): air, like 39.5
            air = 3.5 if (second and k == 7) else 99.0
            for p in (0, 1, 2, 3):
                if hey_bar and p == 3:
                    continue                                    # drums drop out 39.5-40.0
                A.note(9, b(bar, p), 0.25, KICK, 112 + lift // 2)
            for p in (1, 3):
                if hey_bar and p == 3:
                    continue
                A.note(9, b(bar, p), 0.25, CLAP, 100 + lift)
                A.note(9, b(bar, p), 0.25, SNARE, 80 + lift)
            for p in range(4):
                if hey_bar and p >= 2:
                    break
                if hey_bar and p == 1:                          # clean 16th before "HEY!"
                    A.note(9, b(bar, p + 0.5), 0.2, CHH, 50)
                elif p + 0.5 < air:                             # house off-beat open hat
                    A.note(9, b(bar, p + 0.5), 0.3, OHH, min(127, 116 + lift))
                A.note(9, b(bar, p), 0.2, PHH, 36)
            n16 = 12 if hey_bar else 16
            # sleigh 16ths, accent on the '&' (the downbeat one is masked by
            # kick + clap + crash anyway)
            sleigh(b(bar), b(bar) + min(n16 * 0.25, air), 0.25,
                   lambda i, tb: 0 if (hey_bar and i == 7) else [84 + lift, 52 + lift, 100, 58 + lift][i % 4])
            if second:
                for i in (2, 4, 6, 10, 12, 14):                 # tambourine: '&'s + 2 & 4
                    if i * 0.25 < air:
                        A.note(16, b(bar) + i * 0.25, 0.2, TAMB, 92 if i in (4, 12) else 66, human=5)
            # octave-pumping bass (finger + synth layer)
            for p in range(8):
                if (hey_bar and p >= 3) or p * 0.5 >= air:
                    break
                ch_ = chord_at(bar, p * 0.5)
                r = CH[ch_]['bass']
                note = r if p % 2 == 0 else r + 12
                A.note(4, b(bar, p * 0.5), 0.42, note, (104 if p % 2 == 0 else 90) + lift // 2)
                A.note(5, b(bar, p * 0.5), 0.40, note, (92 if p % 2 == 0 else 80) + lift // 2)
            # house piano stabs: off-beat 8ths + a syncopated 16th push
            for pos in (0.5, 1.5, 2.5, 3.5) + ((1.75,) if k % 2 else (3.25,)):
                if (hey_bar and pos >= 1.75) or pos >= air:
                    continue
                ch_ = chord_at(bar, pos)
                A.chord(1, b(bar, pos), 0.22, CH[ch_]['keys'], 94 if pos % 1 == 0.5 else 78)
            # sustained strings + pad (half-bar chords); the strings stay UNDER
            # the tune (their top notes were above the trumpet and masked it)
            for half in (0, 2):
                A.chord(8, b(bar, half), 2.0, [p for p in CH[chord_at(bar, half)]['str'] if p < (72 if second else 70)],
                        88 + lift, 4)
            half_chords(0, bar, 60)
            # synth-brass stabs answering the tune's long notes
            ch_ = chord_at(bar)
            stab = [p + 12 for p in CH[ch_]['keys']][-3:]
            if k in (0, 1, 4):
                A.chord(15, b(bar, 2.5), 0.2, stab, 84 + lift)
                A.chord(15, b(bar, 3.5), 0.3, stab, 90 + lift)
            if k == 3:
                A.chord(15, b(bar, 1.0), 0.3, stab, 88 + lift)
                A.chord(15, b(bar, 1.5), 0.2, stab, 84 + lift)
                A.chord(15, b(bar, 2.5), 0.4, stab, 94 + lift)
            if second:
                # off-beat chord-tone sparkles on the CELESTA (silent 48-64 s): on
                # the glock they cut off / re-struck its own octave copy of the tune
                tones = sorted(set((t % 12) + 84 for t in CH[ch_]['keys']))
                for j, p in enumerate((0.5, 1.5, 2.5, 3.5)):
                    if p < air:
                        A.note(CELESTA_CH, b(bar, p), 0.3, tones[j % len(tones)], 50, human=4)
        tune = mel_events(CHORUS2_A if second else CHORUS_G, bar0)
        A.tune(LEAD_CH, tune, 104 + lift, legato=0.86)
        # brass section an octave BELOW the trumpet: in unison the two GM brass
        # samples cancelled on the hook notes (B4 -9.5 dB at the fundamental)
        A.tune(BRASS_CH, tune, 92 + lift, transpose=-12, legato=0.86)
        A.tune(GLOCK_CH, tune, 94 if second else 92, transpose=12, max_dur=1.0)
        A.tune(FLUTE_CH, tune, 62 + lift, transpose=12, legato=0.9, pre=TUNE12_PRE_TICKS)
        if second:
            A.tune(14, mel_events(COUNTER_A, bar0), 100, legato=0.98)        # string counter-melody
            A.cc(14, b(bar0), 11, 118, order=-1)
            A.cc(14, b(bar0), 7, 108, order=-1)
            A.cc(14, b(bar0 + 8), 7, CHANNELS[14]['vol'], order=-1)

    A.program(FLUTE_CH, b(12) - 0.2, FLUTE)                      # mute trumpet -> flute (before the early 24.0 note-on)
    chorus(12, second=False)
    # "HEY!" at 39.0 (bar 19 beat 3): orchestra hit + crash + sub, then air
    A.chord(10, b(19, 2), 1.0, [62, 74], 127, human=0)          # roots only: sample = root+5th
    A.chord(15, b(19, 2), 0.5, [66, 69, 72, 74], 72, human=0)   # under the hit, not over it
    A.note(9, b(19, 2), 4.0, CRASH, 112, human=0)
    A.note(9, b(19, 2), 0.25, CLAP, 108, human=0)
    A.note(13, b(19, 2), 1.0, 38 + 12, 100, human=0)                     # timpani D3
    A.note(4, b(19, 2), 0.9, 38, 100, human=0)

    # ================= BREAK (bars 20-23, 40-48 s) =================
    A.program(FLUTE_CH, b(20), VIBES)                            # flute -> vibraphone
    A.note(16, b(20), 6.0, BTREE, 64, human=0)                   # gentle sparkle at 40.0
    A.note(9, b(20), 6.0, CRASH2, 54, human=0)
    brk = mel_events(CHORUS_G[:4], 20)
    brk_a = [e for e in brk if e[0] < b(22)]
    brk_b = [e for e in brk if e[0] >= b(22)]                     # build: stay above the swell
    A.tune(CELESTA_CH, brk_a, 96, transpose=12)
    A.tune(CELESTA_CH, brk_b, 106, transpose=12)
    A.tune(FLUTE_CH, brk_a, 98, transpose=12)                     # vibraphone
    A.tune(FLUTE_CH, brk_b, 104, transpose=12)
    A.tune(GLOCK_CH, brk_b, 78, transpose=12, max_dur=1.0)       # sparkle over the build
    # the held B (46-48 s) rings on over the build: vibraphone re-strike at
    # 47.0 (B is the 5th of E7) and glock 8ths on B, getting louder into 48.0
    A.note(FLUTE_CH, b(23, 2), 1.8, B4 + 12, 106, human=0)
    for j in range(4):
        A.note(GLOCK_CH, b(23, 2 + 0.5 * j), 0.45, B4 + 12, 86 + 6 * j, human=0)
    # 40-44: sustain pedal on celesta + vibraphone (changed with the chord at
    # 42.0) so their tails bridge the held "bells" -- no drop-outs on a phone
    for ch_ in (CELESTA_CH, FLUTE_CH):
        A.cc(ch_, b(20), 64, 127)
        A.cc(ch_, b(20, 3.95), 64, 0)
        A.cc(ch_, b(21), 64, 127)
        A.cc(ch_, b(21, 3.95), 64, 0)
    # glock answers in the gaps of the held B's, echoing the intro (bars 0-1)
    for bar, arp in ((20, (88, 91, 95)), (21, (88, 91, 96))):     # E6 G6 B6 | E6 G6 C7
        for j, m in enumerate(arp):
            A.note(GLOCK_CH, b(bar, 2.5 + 0.5 * j), 1.0, m, 82 + 4 * j, human=2)
    for bar in range(20, 24):
        half_chords(0, bar, 76)
        half_chords(8, bar, 64, key='str')
        for half in (0, 2):
            c = CH[chord_at(bar, half)]
            A.chord(1, b(bar, half), 1.9, c['keys'], 50)
            A.note(4, b(bar, half), 1.9, c['bass'] + 12, 72)
        if bar < 22:                                            # 8th-note motion, soft
            pizz_arp(bar, 56, steps=(0, 2, 1, 3, 0, 2, 1, 3), every=0.5, accent=6)
            sleigh(b(bar), b(bar + 1), 0.5, [60, 38])
        else:
            pizz_arp(bar, 60 + 6 * (bar - 22))
    # build 44-48: kick quarters -> 8ths, snare 8ths -> 16ths, sleigh 8ths -> 16ths
    for p in range(4):
        A.note(9, b(22, p), 0.25, KICK, 84 + 3 * p)
        A.note(9, b(22, p + 0.5), 0.2, CHH, 38 + 3 * p)
    for i in range(7):
        A.note(9, b(23) + i * 0.5, 0.25, KICK, 96 + 2 * i)
    snares = [b(22) + i * 0.5 for i in range(8)] + [b(23) + i * 0.25 for i in range(15)]
    for j, tb in enumerate(snares):
        A.note(9, tb, 0.12, SNARE, 36 + j * (66 / len(snares)), human=2)
    sleigh(b(22), b(23), 0.5, lambda i, tb: 62 + 3 * i)
    sleigh(b(23), b(23, 3.75), 0.25, lambda i, tb: 70 + 2 * i)
    A.cc_ramp(8, b(22), b(24) - 0.125, 11, 84, 112, curve=1.4)
    A.chord(BRASS_CH, b(23, 2), 1.9, [64, 68, 74], 64, human=0)   # E7 swell (no B: the tune holds B)
    A.cc(BRASS_CH, b(23, 1.9), 11, 56, order=-1)                   # before the early brass note-on
    A.cc_ramp(BRASS_CH, b(23, 2), b(23, 3.875), 11, 56, 118, curve=1.7)
    A.cc(BRASS_CH, b(24), 11, 127, order=-1)

    # ================= CHORUS 2 (bars 24-31, 48-64 s, A major) =================
    A.program(FLUTE_CH, b(24) - 0.2, FLUTE)                      # vibraphone -> flute
    chorus(24, second=True)
    A.note(9, b(24), 0.25, CLAP, 110, human=0)
    A.chord(10, b(24), 1.0, [57, 69], 118, human=0)              # orchestra hit on the drop
    # turnaround tom fill 63.0-63.75 (an 8th of air before the "one" stab at 64.0)
    for i, n in enumerate([SNARE, SNARE, HTOM, HMTOM, LTOM, FTOM]):
        A.note(9, b(31, 2) + i * 0.25, 0.22, n, 80 + i * 6, human=3)
    A.chord(10, b(12), 1.0, [55, 67], 116, human=0)              # orchestra hit on drop 1

    # ================= OUTRO (bars 32-33, 64-68 s) =================
    # four tutti stabs, one per second, as a clear crescendo into 68.0 (each
    # one >= +1 LU momentary over the one before: the orchestration below plus
    # the TAG_RAMP_DB gain staircase in the master)
    tag = mel_events(TAG_A, 32)
    # brass section under the tune: the octave below on "one - horse", then
    # the full chord on "o-" (D: D4 F#4 A4) and "-pen" (E7: E4 G#4 D5, with
    # the trumpet 8va B5 on top), so the last two stabs get brighter, not
    # only louder (1-6 kHz presence); no unison with the trumpet's B4 / D5
    tag_brass = [[], [], [66, 69], [64, 68, 74]]
    for i, (t, d, p) in enumerate(tag):
        A.note(LEAD_CH, t, d * 0.9, p, (100, 104, 108, 112)[i], human=0)
        if i == 3:                                                           # "-pen": trumpet 8va
            A.note(LEAD_CH, t, d * 0.9, p + 12, TAG_PEN_8VA_VEL, human=0)
        A.note(BRASS_CH, t, d * 0.9, p - 12, TAG_BRASS_VEL[i], human=0)
        A.chord(BRASS_CH, t, d * 0.9, tag_brass[i], TAG_BRASS_CHORD_VEL[i], human=0)
        A.note(GLOCK_CH, t, min(d * 0.9, 1.5), p + 12, 86 + 4 * i, human=0)
        A.note(FLUTE_CH, t, d * 0.9, p + 12, 64 + 3 * i, human=0, pre=TUNE12_PRE_TICKS)
    A.note(9, b(32), 6.0, CRASH, 98, human=0)
    toms = [HTOM, HMTOM, LTOM, FTOM]
    stabs = [[69, 73, 76], [68, 73, 76], [66, 69, 74], [62, 64, 68, 71]]
    hit_roots = [[57, 69], [61, 73], [62, 74], [64, 76]]           # orchestra hit: roots only
    for i in range(4):
        tb = b(32) + 2 * i
        ch_ = chord_at(32 + i // 2, 2 * (i % 2))
        c = CH[ch_]
        # the crescendo is carried by the sustained mid-range (orchestra hit,
        # strings, pad, piano, brass); the transients (kit) and the low end stay
        # constant, so the peaks -- and the master limiter -- do not grow with it
        cr = (-3, 4, 9, 16)[i]
        A.chord(10, tb, 0.9, hit_roots[i], 100 + cr, human=0)
        A.chord(15, tb, 0.6, stabs[i], TAG_SYNTH_BRASS_VEL[i], human=0)
        A.note(9, tb, 0.25, KICK, 112, human=0)
        A.note(9, tb, 0.25, CLAP, 96, human=0)
        A.note(9, tb, 0.4, toms[i], (100, 100, 94, 86)[i], human=0)   # low toms: less boom
        if i:                                                       # "-pen": a real crash
            A.note(9, tb, 2.0, SPLASH if i < 3 else CRASH2, 86 if i < 3 else 92, human=0)
        A.note(13, tb, 1.5, c['bass'] + (24 if c['bass'] < 31 else 12), 100 + 2 * i, human=0)   # E3, not E2
        # (stabs, not pads: the chord is released before the next one -> air)
        A.note(4, tb, 1.5, c['bass'] + 12, 98, human=0)
        A.note(5, tb, 1.4, c['bass'] + (12 if c['bass'] < 31 else 0), 86, human=0)   # E2, not E1
        A.chord(8, tb, 1.5, c['str'], 84 + cr, human=2)
        A.chord(0, tb, 1.5, c['pad'], 72 + cr, human=2)
        A.chord(1, tb, 1.0, c['keys'], 80 + cr, human=2)
        A.chord(1, tb + 1.0, 0.22, c['keys'], 62 + cr, human=2)
        A.note(9, tb + 1.0, 0.25, KICK, 92)
    sleigh(b(32), b(33, 2), 0.25, lambda i, tb: [88, 48, 68, 52][i % 4])   # (no tambourine: stabs + air)
    # snare roll crescendo 67.125-68.0 (16ths -> 32nds, 16th breath before the
    # hit; it starts a 16th after the "-pen" stab instead of on top of it)
    roll = [b(33, 2) + i * 0.25 for i in range(1, 4)] + [b(33, 3) + i * 0.125 for i in range(6)]
    for j, tb in enumerate(roll):
        A.note(9, tb, 0.1, SNARE, 70 + j * 6, human=2)
    sleigh(b(33, 2), b(33, 3.75), 0.125, lambda i, tb: 62 + 3 * i)

    # ================= FINAL HIT "SLEIGH!" (t = 68.0) =================
    f0 = b(34)
    ring = (73.9 - 68.0) / BEAT                    # until 73.9 s
    A_full = [45, 52, 57, 61, 64, 69, 73, 76]
    A.note(9, f0, ring, CRASH, 112, human=0)
    A.note(9, f0, ring, CRASH2, 86, human=0)
    A.note(9, f0, 0.5, KICK, 110, human=0)
    A.note(9, f0, 0.5, CLAP, 84, human=0)
    A.note(9, f0, 0.5, SNARE, 76, human=0)
    A.note(13, f0, 3.0, 45, 112, human=0)          # timpani A2
    A.note(13, f0, 3.0, 40, 88, human=0)           # timpani E2
    A.chord(10, f0, 2.0, [45, 57, 69], 120, human=0)               # roots only (sample = root+5th)
    A.note(10, f0, 2.0, 81, 100, human=0)          # + A5 (A4 only once: a duplicate was cut to 0 length)
    A.note(4, f0, 4.0, 33 + 12, 94, human=0)       # (the low shelf on the bass stem
    A.note(5, f0, 3.0, 33, 84, human=0)            #  already makes these bigger)
    A.note(LEAD_CH, f0, ring, FINAL_NOTE, 106, human=0)
    A.note(LEAD_CH, f0, ring, FINAL_NOTE + 12, 90, human=0)
    A.chord(BRASS_CH, f0, ring, [57, 61, 64, 73, 76], 106, human=0)   # no A4: the trumpet has it
    A.chord(15, f0, 1.0, [69, 73, 76, 81], 96, human=0)
    A.note(FLUTE_CH, f0, ring, 81, 90, human=0)
    A.chord(8, f0, ring, A_full, 116, human=0)      # slow-attack strings + pad a bit lower:
    A.chord(14, f0, ring, [81, 85, 88], 108, human=0)
    A.chord(0, f0, ring, [45, 57, 61, 64, 69], 96, human=0)   # no swell after the hit
    A.cc(1, f0, 64, 127, order=-1)
    A.chord(1, f0, ring, [45, 57, 61, 64, 69, 73], 96, human=0)
    A.chord(CELESTA_CH, f0, 4.0, [81, 85, 88], 84, human=0)
    for i, m in enumerate([81, 85, 88, 93, 97, 100]):            # glock sparkle up
        A.note(GLOCK_CH, f0 + i * 0.125, 3.0, m, 92 - 5 * i, human=0)
    A.note(16, f0, ring, BTREE, 96, human=0)                     # bell-tree sweep
    sleigh(f0, f0 + 2.0, 0.125, lambda i, tb: 104 - 4 * i, human=0, dur=0.12)  # sleigh shake
    # ring-out: the chord simply sustains; ONE fade (final_fade in the master)
    A.cc(1, f0 + ring, 64, 0)
    # hi-hats (closed / pedal / open) move from the kit track to their own
    # track and stem; same MIDI channel, so the choke group still works
    hh = (CHH, PHH, OHH)
    is_hh = [e[2][0] in ('note_on', 'note_off') and e[2][1] in hh for e in A.ev[9]]
    A.ev[HATS_CH] += [e for e, m in zip(A.ev[9], is_hh) if m]
    A.ev[9] = [e for e, m in zip(A.ev[9], is_hh) if not m]
    return A


def write_midi(A, path, channels=None, end_s=DUR):
    mid = mido.MidiFile(type=1, ticks_per_beat=TPB)
    cond = mido.MidiTrack()
    mid.tracks.append(cond)
    cond.append(mido.MetaMessage('track_name', name='Jingle Bells (trad., 1857) - arr. confraternizacao', time=0))
    cond.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(BPM), time=0))
    cond.append(mido.MetaMessage('time_signature', numerator=4, denominator=4, time=0))
    cond.append(mido.MetaMessage('key_signature', key='G', time=0))
    last = 0
    key_tick = int(round(KEY_CHANGE_T / BEAT * TPB))
    marks = [(int(round(s / BEAT * TPB)), 'marker', name) for name, s, _ in SECTIONS]
    marks.append((key_tick, 'key', 'A'))
    for tk, kind, val in sorted(marks, key=lambda m: (m[0], m[1] != 'key')):
        if kind == 'key':
            cond.append(mido.MetaMessage('key_signature', key=val, time=tk - last))
        else:
            cond.append(mido.MetaMessage('marker', text=val, time=tk - last))
        last = tk
    end_tick = int(round(end_s / BEAT * TPB))
    cond.append(mido.MetaMessage('end_of_track', time=end_tick - last))
    for ch in sorted(CHANNELS):
        if channels is not None and ch not in channels:
            continue
        mch = CHANNELS[ch].get('midi', ch)
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        tr.append(mido.MetaMessage('track_name', name=CHANNELS[ch]['name'], time=0))
        evs = sorted(A.ev[ch], key=lambda e: (e[0], e[1]))
        # same pitch re-struck while still sounding: retrigger cleanly and
        # only release when the last overlapping copy ends
        active = {}
        clean = []
        for tk, o, e in evs:
            if e[0] == 'note_on':
                if active.get(e[1], 0) > 0:
                    clean.append((tk, 0, ('note_off', e[1], 0)))
                active[e[1]] = active.get(e[1], 0) + 1
            elif e[0] == 'note_off':
                active[e[1]] -= 1
                if active[e[1]] > 0:
                    continue
            clean.append((tk, o, e))
        last = 0
        for tk, _, e in clean:
            dt = tk - last
            if e[0] == 'program':
                msg = mido.Message('program_change', channel=mch, program=e[1], time=dt)
            elif e[0] == 'cc':
                msg = mido.Message('control_change', channel=mch, control=e[1], value=e[2], time=dt)
            elif e[0] == 'pitch':
                msg = mido.Message('pitchwheel', channel=mch, pitch=e[1], time=dt)
            elif e[0] == 'note_on':
                msg = mido.Message('note_on', channel=mch, note=e[1], velocity=e[2], time=dt)
            else:
                msg = mido.Message('note_off', channel=mch, note=e[1], velocity=0, time=dt)
            tr.append(msg)
            last = tk
        tr.append(mido.MetaMessage('end_of_track', time=max(0, end_tick - last)))
    mid.save(path)


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------
FS_OPTS = ['-o', 'synth.reverb.active=1', '-o', 'synth.chorus.active=1',
           '-o', 'synth.reverb.room-size=0.62', '-o', 'synth.reverb.damp=0.35',
           '-o', 'synth.reverb.width=0.9', '-o', 'synth.reverb.level=0.75',
           '-o', 'synth.chorus.nr=3', '-o', 'synth.chorus.level=1.2',
           '-o', 'synth.chorus.speed=0.3', '-o', 'synth.chorus.depth=6',
           '-o', 'synth.polyphony=512']


def fluid_render(midpath, rawpath, extra=()):
    cmd = ['fluidsynth', '-ni', '-F', rawpath, '-T', 'raw', '-O', 'float', '-r', str(SR),
           '-g', '0.4'] + FS_OPTS + list(extra) + [SF2, midpath]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    x = np.fromfile(rawpath, dtype='<f4').reshape(-1, 2).astype(np.float64)
    return x


def calibrate_latency():
    """Render one fast-attack note (Rhodes) at t = 1.000 s, reverb/chorus off,
    and return the engine latency in samples (first non-silent sample)."""
    mid = mido.MidiFile(type=1, ticks_per_beat=TPB)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(BPM), time=0))
    tr.append(mido.Message('program_change', channel=0, program=4, time=0))
    tr.append(mido.Message('program_change', channel=9, program=0, time=0))
    tr.append(mido.Message('note_on', channel=0, note=62, velocity=110, time=2 * TPB))   # 1.0 s
    tr.append(mido.Message('note_off', channel=0, note=62, velocity=0, time=TPB))
    tr.append(mido.Message('note_on', channel=0, note=69, velocity=110, time=TPB))       # 2.0 s
    tr.append(mido.Message('note_off', channel=0, note=69, velocity=0, time=TPB))
    tr.append(mido.Message('note_on', channel=9, note=CHH, velocity=110, time=TPB))      # 3.0 s
    tr.append(mido.Message('note_off', channel=9, note=CHH, velocity=0, time=TPB))
    tr.append(mido.MetaMessage('end_of_track', time=4 * TPB))
    p = os.path.join(BUILD, 'cal.mid')
    mid.save(p)
    x = fluid_render(p, os.path.join(BUILD, 'cal.raw'),
                     extra=['-o', 'synth.reverb.active=0', '-o', 'synth.chorus.active=0'])
    m = np.abs(x).max(1)
    lats = []
    for t in (1.0, 2.0, 3.0):
        s = int(round(t * SR))
        seg = m[s - 200:s + 4000]
        lats.append(int(np.argmax(seg > 1e-5)) - 200)
    return lats


def crash_source():
    """Render a single crash (no reverb) to be reversed by numpy."""
    mid = mido.MidiFile(type=1, ticks_per_beat=TPB)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(BPM), time=0))
    tr.append(mido.Message('program_change', channel=9, program=0, time=0))
    tr.append(mido.Message('note_on', channel=9, note=CRASH2, velocity=120, time=0))
    tr.append(mido.Message('note_on', channel=9, note=CRASH2, velocity=0, time=8 * TPB))
    tr.append(mido.MetaMessage('end_of_track', time=2 * TPB))
    p = os.path.join(BUILD, 'crash.mid')
    mid.save(p)
    x = fluid_render(p, os.path.join(BUILD, 'crash.raw'),
                     extra=['-o', 'synth.reverb.active=0', '-o', 'synth.chorus.active=0'])
    return x


# --------------------------------------------------------------------------
# numpy FX
# --------------------------------------------------------------------------
def place(buf, x, start_sample):
    s = int(start_sample)
    e = min(len(buf), s + len(x))
    if s < 0:
        x = x[-s:]
        s = 0
    if e > s:
        buf[s:e] += x[:e - s]


def taper(n, kind='in'):
    w = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))
    return w if kind == 'in' else w[::-1]


def swept_noise(n, f_start, f_end, seed, width_oct=1.0, N=2048):
    """Stereo noise whose band centre sweeps log-wise from f_start to f_end.
    Random-phase spectral frames, sine window, 50 % overlap (constant power)."""
    rng = np.random.default_rng(seed)
    hop = N // 2
    nfr = n // hop + 3
    out = np.zeros((nfr * hop + N, 2))
    win = np.sin(np.pi * (np.arange(N) + 0.5) / N)
    freqs = np.fft.rfftfreq(N, 1.0 / SR)
    lf = np.log2(np.maximum(freqs, 1.0))
    for i in range(nfr):
        u = min(1.0, max(0.0, (i * hop) / max(1, n)))
        fc = f_start * (f_end / f_start) ** u
        mask = np.exp(-0.5 * ((lf - np.log2(fc)) / width_oct) ** 2)
        mask[freqs < 30] = 0
        for c in range(2):
            ph = rng.uniform(0, 2 * np.pi, len(freqs))
            fr = np.fft.irfft(mask * np.exp(1j * ph), N) * win
            out[i * hop:i * hop + N, c] += fr
    out = out[:n]
    out /= np.sqrt(np.mean(out ** 2)) + 1e-12
    return out


def riser(t0, t1, level_db, seed, f_start=350.0, f_end=9000.0, curve=2.2):
    """Noise riser that peaks exactly at t1 (ends with a 2 ms taper)."""
    n = int(round((t1 - t0) * SR))
    x = swept_noise(n, f_start, f_end, seed, width_oct=0.9)
    u = np.arange(n) / n
    env = u ** curve
    x *= env[:, None] * 10 ** (level_db / 20)
    x[-96:] *= taper(96, 'out')[:, None]
    return int(round(t0 * SR)), x


def downlifter(t0, dur, level_db, seed):
    n = int(round(dur * SR))
    x = swept_noise(n, 7000.0, 250.0, seed, width_oct=1.0)
    u = np.arange(n) / n
    env = (1 - u) ** 2.0
    env[:96] *= taper(96, 'in')
    x *= env[:, None] * 10 ** (level_db / 20)
    return int(round(t0 * SR)), x


def reverse_cymbal(src, t_end, length, level_db):
    """Reverse of a rendered crash; its loudest point lands exactly on t_end."""
    m = np.abs(src).max(1)
    on = int(np.argmax(m > 1e-4)) + int(0.012 * SR)   # skip the stick transient
    n = int(round(length * SR))
    seg = lp(src, 9000.0)[on:on + n].copy()
    if len(seg) < n:
        seg = np.vstack([seg, np.zeros((n - len(seg), 2))])
    rev = seg[::-1].copy()
    # gentle fade-in (whole swell) + 2 ms taper at the very end
    fi = int(0.35 * n)
    rev[:fi] *= taper(fi, 'in')[:, None]
    fo = int(0.004 * SR)
    rev[-fo:] *= taper(fo, 'out')[:, None]
    rev /= np.abs(rev).max() + 1e-12
    rev *= 10 ** (level_db / 20)
    return int(round(t_end * SR)) - n, rev


def sub_hit(t0, level_db, dur=1.2, root=55.0):
    """Sub drop tuned to the chord: glides from the octave (2*root) down to
    the chord root, so it reinforces the harmony instead of a fixed 40 Hz."""
    f_hi, f_lo = 2.0 * root, root
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    f = f_lo + (f_hi - f_lo) * np.exp(-t / 0.09)
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.exp(-t / (dur * 0.3))
    a = int(0.002 * SR)
    env[:a] *= taper(a, 'in')
    env[-480:] *= taper(480, 'out')
    x = np.sin(ph) * env * 10 ** (level_db / 20)
    return int(round(t0 * SR)), np.stack([x, x], 1)


def synth_kick(vel, seed):
    """Punchy electronic kick layered under the GM kick (exactly on the grid)."""
    n = int(0.36 * SR)
    t = np.arange(n) / SR
    f = 62.0 + (160.0 - 62.0) * np.exp(-t / 0.025)
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.exp(-t / 0.07)
    a = 24
    env[:a] *= taper(a, 'in')
    env[-480:] *= taper(480, 'out')
    body = np.sin(ph) * env
    # soft beater "tick": 3 ms of band-limited noise with a smooth envelope
    rng = np.random.default_rng(seed)
    nc = int(0.003 * SR)
    cl = rng.standard_normal(nc + 64)
    cl = np.convolve(cl, np.hanning(9) / np.hanning(9).sum(), 'same')[32:32 + nc]   # ~< 5 kHz
    cl *= np.sin(np.pi * np.arange(nc) / nc) ** 2 * 0.10
    body[:nc] += cl
    g = (vel / 127.0) ** 1.6
    return np.stack([body, body], 1) * g


def air_crash(t0, level_db, seed, decay=0.8, dur=2.4):
    """Bright noise-burst crash layer (high-passed at 5 kHz) that starts
    exactly on t0, so the air band opens up on the downbeat instead of
    dropping after the riser."""
    n = int(round(dur * SR))
    rng = np.random.default_rng(seed)
    x = rng.standard_normal((n, 2))
    x = hp(x, 5000.0, 4)
    x = shelf_high(x, 10000.0, 2.0)
    t = np.arange(n) / SR
    env = np.exp(-t / decay)
    a = int(0.0015 * SR)
    env[:a] *= taper(a, 'in')
    env[-960:] *= taper(960, 'out')
    x = x / (np.sqrt(np.mean(x[:int(0.05 * SR)] ** 2)) + 1e-12)
    x *= env[:, None] * 10 ** (level_db / 20)
    return int(round(t0 * SR)), x


def duck_curve(times_depths, n, tau=0.11, att=0.004):
    """Kick-synchronous gain curve (sidechain 'pump')."""
    red = np.zeros(n)
    L = int(0.45 * SR)
    t = np.arange(L) / SR
    a = int(att * SR)
    for tt, depth_db in times_depths:
        shape = depth_db * np.exp(-t / tau)
        shape[:a] *= np.linspace(0, 1, a)
        s = int(round(tt * SR))
        e = min(n, s + L)
        if e > s:
            red[s:e] = np.maximum(red[s:e], shape[:e - s])
    return 10 ** (-red / 20)


def hp(x, fc, order=2):
    sos = sps.butter(order, fc, 'highpass', fs=SR, output='sos')
    return sps.sosfiltfilt(sos, x, axis=0)


def lp(x, fc, order=2):
    sos = sps.butter(order, fc, 'lowpass', fs=SR, output='sos')
    return sps.sosfiltfilt(sos, x, axis=0)


def shelf_high(x, fc, gain_db):
    """simple zero-phase high shelf: x + (g-1)*HP(x)"""
    g = 10 ** (gain_db / 20) - 1
    return x + g * hp(x, fc, 1)


def peak_eq(x, fc, gain_db, oct_width=1.0):
    """zero-phase bell EQ: x + (g-1)*BP(x) (band-pass of the given width)"""
    lo = fc / 2 ** (oct_width / 2)
    hi = min(fc * 2 ** (oct_width / 2), 0.45 * SR)
    sos = sps.butter(1, [lo, hi], 'bandpass', fs=SR, output='sos')
    g = 10 ** (gain_db / 20) - 1
    return x + g * sps.sosfiltfilt(sos, x, axis=0)


def filter_build(x, t_in, t0, t1, f_hold, f_end, xfade=0.03, blk=256):
    """Break/build filter: from t_in the signal is low-passed at f_hold
    (cross-faded in over `xfade`), then from t0 to t1 the cut-off opens
    log-wise to f_end, and right after t1 it cross-fades back to dry.
    Block-wise 2nd-order Butterworth with continuous state (causal)."""
    y = x.copy()
    s_in, s0, s1 = int(t_in * SR), int(t0 * SR), int(t1 * SR)
    nx = int(xfade * SR)
    s_end = min(len(x), s1 + nx)
    zi = None
    wet = np.zeros_like(x[s_in:s_end])
    for s in range(s_in, s_end, blk):
        e = min(s_end, s + blk)
        if s < s0:
            fc = f_hold
        elif s < s1:
            u = (s - s0) / (s1 - s0)
            fc = f_hold * (f_end / f_hold) ** (u ** 1.6)
        else:
            fc = f_end
        sos = sps.butter(2, fc, 'lowpass', fs=SR, output='sos')
        if zi is None:
            zi = sps.sosfilt_zi(sos)[:, :, None] * x[s][None, None, :]
        seg, zi = sps.sosfilt(sos, x[s:e], axis=0, zi=zi)
        wet[s - s_in:e - s_in] = seg
    mix = np.ones(s_end - s_in)
    mix[:nx] = taper(nx, 'in')
    mix[-nx:] = taper(nx, 'out')
    y[s_in:s_end] = x[s_in:s_end] * (1 - mix[:, None]) + wet * mix[:, None]
    return y


# --------------------------------------------------------------------------
# Mastering
# --------------------------------------------------------------------------
def write_f32(path, x):
    x.astype('<f4').tofile(path)


def ffmpeg_loudness(x):
    p = os.path.join(BUILD, 'meas.f32')
    write_f32(p, x)
    cmd = ['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', p,
           '-af', f'loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11:print_format=json', '-f', 'null', '-']
    r = subprocess.run(cmd, capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])
    return float(js['input_i']), float(js['input_tp']), float(js['input_lra'])


def aac_decoded(x, bitrate='160k'):
    """encode x with ffmpeg's native AAC at `bitrate` (48 kHz stereo, like the
    MP4 deliverables), decode it again and return it aligned with x"""
    p = os.path.join(BUILD, 'aac_src.f32')
    write_f32(p, x)
    out = os.path.join(BUILD, f'aac_loop_{bitrate}.m4a')
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR),
                    '-ac', '2', '-i', p, '-c:a', 'aac', '-b:a', bitrate, '-ar', str(SR), '-ac', '2', out],
                   check=True)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-i', out, '-f', 'f32le', '-ac', '2',
                        '-ar', str(SR), '-'], capture_output=True, check=True)
    y = np.frombuffer(r.stdout, dtype='<f4').reshape(-1, 2).astype(np.float64)
    seg = int(4 * SR)                                # find the decoder delay (normally 0)
    a, b_ = x[int(20 * SR):int(20 * SR) + seg, 0], y[int(20 * SR) - 2048:int(20 * SR) + seg + 2048, 0]
    lag = int(np.argmax(sps.correlate(b_, a, mode='valid', method='fft'))) - 2048
    y = y[lag:] if lag >= 0 else np.vstack([np.zeros((-lag, 2)), y])
    if len(y) < len(x):
        y = np.vstack([y, np.zeros((len(x) - len(y), 2))])
    return y[:len(x)]


def aac_true_peak(src, bitrate='160k'):
    """True peak (dBTP, ffmpeg ebur128) of an AAC encode of src (float array
    or WAV path) at `bitrate`, encoded the way the MP4 deliverables are
    (ffmpeg native aac, 48 kHz stereo).  Lossy coding adds overshoot, so the
    master keeps ~0.5 dB of true-peak headroom for it."""
    if isinstance(src, str):
        inp = ['-i', src]
    else:
        p = os.path.join(BUILD, 'aac_src.f32')
        write_f32(p, src)
        inp = ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', p]
    out = os.path.join(BUILD, f'aac_test_{bitrate}.m4a')
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error'] + inp +
                   ['-c:a', 'aac', '-b:a', bitrate, '-ar', str(SR), '-ac', '2', out], check=True)
    return file_true_peak(out)


def file_true_peak(path):
    """true peak (dBTP) of an audio file, ffmpeg ebur128 (no re-encoding)"""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true',
                        '-f', 'null', '-'], capture_output=True, text=True)
    summ = r.stderr[r.stderr.rfind('Summary:'):]
    return float(re.search(r'Peak:\s+(-?[\d.]+|-inf) dBFS', summ).group(1))


def bus_compressor(x, thr_db=-20.0, ratio=2.0, knee=6.0, rms_ms=20.0,
                   attack_ms=10.0, release_ms=160.0, block=48):
    """Feed-forward RMS bus compressor, strictly CAUSAL (no look-ahead):
    one-pole RMS detector (lfilter), soft-knee gain computer, then an
    attack/release smoother on the gain reduction, run on 1 ms blocks.
    thr_db may be a per-sample array (threshold automation)."""
    mono = np.mean(x ** 2, axis=1)
    a = math.exp(-1.0 / (rms_ms * 1e-3 * SR))
    p = sps.lfilter([1 - a], [1, -a], mono)
    lvl = 10 * np.log10(np.maximum(p, 1e-12))
    over = lvl - thr_db
    gr = np.where(over <= -knee / 2, 0.0,
                  np.where(over >= knee / 2, over * (1 - 1 / ratio),
                           (1 - 1 / ratio) * (over + knee / 2) ** 2 / (2 * knee)))
    nb = int(math.ceil(len(gr) / block))
    grb = np.pad(gr, (0, nb * block - len(gr)), mode='edge').reshape(nb, block).max(axis=1)
    fs_b = SR / block
    aa = math.exp(-1.0 / (attack_ms * 1e-3 * fs_b))
    ar = math.exp(-1.0 / (release_ms * 1e-3 * fs_b))
    sm = np.empty(nb)
    st = 0.0
    for i, v in enumerate(grb.tolist()):
        c = aa if v > st else ar
        st = c * st + (1 - c) * v
        sm[i] = st
    # block value applies from the END of its block onwards (causal)
    tb = (np.arange(nb) + 1) * block - 1
    g = np.interp(np.arange(len(gr)), tb, sm, left=0.0)
    return x * (10 ** (-g / 20))[:, None], g


def tp_envelope(x, os_factor=4):
    """per-sample true-peak envelope: max |x| over the sample and the
    os_factor-times oversampled points up to the next sample (both channels)"""
    u = np.abs(sps.resample_poly(x, os_factor, 1, axis=0)).max(axis=1)
    u = u[:os_factor * len(x)].reshape(len(x), os_factor).max(axis=1)
    return np.maximum(u, np.abs(x).max(axis=1))


def limiter(x, ceil_db, radius_ms=8.0, true_peak=False):
    """Zero-phase look-ahead limiter: centred min-filter of the required gain,
    then a centred moving average no wider than the min radius (so the
    smoothed gain never exceeds what each sample needs).  ceil_db may be a
    scalar or a per-sample array (time-varying ceiling).  true_peak: detect
    on the 4x oversampled signal (inter-sample peaks), so the ceiling is a
    true-peak ceiling and no gain is wasted on a sample-peak margin."""
    c = 10 ** (np.asarray(ceil_db, dtype=float) / 20)
    pk = tp_envelope(x) if true_peak else np.abs(x).max(axis=1)
    need = np.minimum(1.0, c / np.maximum(pk, 1e-12))
    R = int(radius_ms * 1e-3 * SR)
    g = ndimage.minimum_filter1d(need, size=2 * R + 1, mode='nearest')
    g = ndimage.uniform_filter1d(g, size=R, mode='nearest')
    g = np.minimum(g, need)
    return x * g[:, None], g


def final_fade(n, t0=68.25, slope_db_s=4.5, c0=73.2, t1=73.90):
    """The ONE fade of the song (no MIDI expression fades): after the final
    hit the ringing chord decays smoothly in dB from 68.25 s (the limiter
    holds the first 250 ms of the hit, and the slow GM brass/pad attacks would
    otherwise bloom back up right after it) (slope_db_s, so the natural
    +-1 dB loop/vibrato wobble of the GM strings and pad cannot make the level
    rise again), and a short raised-cosine taper from c0 brings it to digital
    silence exactly at t1 (73.90 s, before the 73.92 s deadline)."""
    t = np.arange(n) / SR
    g = np.ones(n)
    m = t >= t0
    g[m] = 10 ** (-slope_db_s * (t[m] - t0) / 20)
    m = (t >= c0) & (t < t1)
    u = (t[m] - c0) / (t1 - c0)
    g[m] *= 0.5 + 0.5 * np.cos(np.pi * u)
    g[t >= t1] = 0.0
    fi = 32
    g[:fi] *= np.linspace(0, 1, fi)
    return g


def to_int16(x, seed=7):
    rng = np.random.default_rng(seed)
    d = (rng.uniform(-0.5, 0.5, x.shape) + rng.uniform(-0.5, 0.5, x.shape)) / 32768.0
    env = (np.abs(x).max(axis=1) > 0).astype(float)[:, None]
    y = np.round((x + d * env) * 32767.0)
    y = np.clip(y, -32767, 32767)
    return y.astype('<i2')


def write_wav16(path, y):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(y.tobytes())


def read_wav16(path):
    with wave.open(path, 'rb') as w:
        n = w.getnframes()
        raw = w.readframes(n)
        ch = w.getnchannels()
    return np.frombuffer(raw, dtype='<i2').reshape(-1, ch).astype(np.float64) / 32768.0


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------
FX_GAP = 0.010     # risers / reverse cymbals stop 10 ms before the downbeat they lead into
RISERS = [(6.0, 8.0, -30, 1), (22.0, 24.0, -33, 2), (44.0, 48.0, -33, 3), (66.0, 68.0, -30, 4)]
REV_CYMBALS = [(8.0, 1.5, -25), (24.0, 2.0, -24), (48.0, 2.0, -23), (68.0, 1.5, -25)]
# sub drops (t, level dB, duration s, chord root Hz): each glides 2*root -> root
G1, A1, CS1, D1, E1 = 49.00, 55.00, 34.65, 36.71, 41.20
SUB_HITS = [(8.0, -20, 1.0, G1), (24.0, -16, 1.2, G1), (39.0, -18, 0.9, D1), (48.0, -17, 1.2, A1),
            (64.0, -20, 0.8, A1), (65.0, -20, 0.8, CS1), (66.0, -20, 0.8, D1), (67.0, -22, 0.8, E1),
            (68.0, -21, 3.0, A1)]
AIR_CRASHES = [(8.0, -23.5, 0.8, 21), (24.0, -23, 0.8, 22), (39.0, -25, 0.6, 23),
               (48.0, -22, 0.9, 24), (64.0, -27, 0.5, 25), (68.0, -22, 1.2, 26)]

STEM_GAINS_DB = dict(drums=3.0, hats=6.3, kick=-10.5, perc=0.5, bass=-0.5, keys=0.5, bells=1.0, pads=-1.5,
                     lead=0.5, brass7=0.5, brass=-2.0, hits=1.0, fx=-3.0)
# bus peak limiters (ceiling = chorus RMS of the bus + crest dB).  Around the
# hits the video is cut to, the ceiling is lifted by BUS_LIFT_DB (T-10 ms ..
# T+80 ms, raised-cosine edges) so the drops, the tag stabs and the final
# "SLEIGH!" keep their transient instead of being flattened on their own bus.
BUS_PEAK_CREST = dict(drums=15.5, brass=19.5, perc=14.0)
BUS_LIFT_TIMES = (24.0, 39.0, 48.0, 64.0, 65.0, 66.0, 67.0, 68.0)
BUS_LIFT_DB = 4.0
VERSE_LEAD_MAKEUP_DB = 4.5          # lead stem 8-24 s: the softly played mute trumpet ...
VERSE_LEAD_DARKEN_DB = 10.0         # ... with its buzzy 3.5-7.5 kHz band cut (verse < chorus)
INTRO_BELLS_PRESENCE_DB = 4.0       # bells stem 0-8 s, 2-5 kHz
# tune lift on the 'lead' + 'brass7' stems in the choruses (melody 3-6 dB over
# the band): chorus 1, then chorus 2 + tag + final (the densest part)
CHORUS_LEAD_LIFT = [(23.93, 23.99, 39.9, 39.98, 2.0), (47.93, 47.98, 63.8, 63.95, 3.0),
                    (63.7, 63.75, 73.0, 74.0, 2.5)]
BASS_LOW_SHELF_DB = 4.0             # bass stem: more fundamental below ~80 Hz
PERC_WIDTH = 0.42                   # sleigh bells: decorrelated side from the >5 kHz band
# master bus compressor threshold automation: raised on the final "SLEIGH!"
# (68-69 s, back by 70.5 s), so the tutti chord is not squeezed harder than
# the drops -- the final hit stays the single biggest moment
COMP_THR_DB = -21.0
FINAL_COMP_LIFT = (67.98, 68.0, 69.0, 70.5, 3.0)
# ... and eased off step by step over the four tag stabs (64-68 s), so the
# bus compressor does not flatten their crescendo
TAG_COMP_LIFT = (64.0, 67.9, 69.0, 70.5, 4.0)
# ... and a pre-limiter gain staircase on them (dB on the 64/65/66/67 stabs):
# with the compressor alone the last steps were only +0.6 / +0.1 LU.  Each
# step is taken in the 40 ms just before its stab (the brass note-ons come up
# to 15 ms early), where only tails sound; the first one in the 8th of air
# after the 63 s tom fill.  From 67 s on the gain is 0 dB, so the 68 s hit is
# untouched and stays the single biggest moment.
TAG_RAMP_DB = (-1.1, -0.8, -0.4, 0.0)
TAG_RAMP_EDGES = ((63.76, 63.97), (64.94, 64.98), (65.94, 65.98), (66.94, 66.98))
PUMP_DB = dict(chorus=5.0, verse=1.2)   # pads/strings sidechain depth (bass: half, fixed)
PUMP_TAU = 0.15


def span_curve(n, spans):
    """Per-sample curve from (a0, a1, b1, b0, value) spans: 0 before a0,
    raised-cosine up to `value` at a1, flat until b1, raised-cosine down to 0
    at b0 (times in s).  Overlapping spans take the maximum."""
    c = np.zeros(n)
    for a0, a1, b1, b0, v in spans:
        s0, s1, s2, s3 = (min(n, int(round(t * SR))) for t in (a0, a1, b1, b0))
        seg = np.full(s3 - s0, float(v))
        seg[:s1 - s0] *= taper(s1 - s0, 'in')
        seg[s2 - s0:] *= taper(s3 - s2, 'out')
        c[s0:s3] = np.maximum(c[s0:s3], seg)
    return c


def tag_ramp(n):
    """per-sample linear gain of the tag staircase (TAG_RAMP_DB / TAG_RAMP_EDGES):
    raised-cosine moves from one step to the next, 0 dB outside the tag"""
    db = np.zeros(n)
    prev = 0.0
    for (a, e), v in zip(TAG_RAMP_EDGES, TAG_RAMP_DB):
        s0, s1 = (min(n, int(round(t * SR))) for t in (a, e))
        db[s0:s1] = prev + (v - prev) * taper(s1 - s0, 'in')
        db[s1:] = v
        prev = v
    return 10 ** (db / 20)


def decorrelate(m, seed=5, n_taps=9, span_ms=7.0, tau_ms=4.0):
    """Sparse random-sign FIR (velvet-noise style, unit energy, 0.4-7 ms):
    a mono signal comes out decorrelated from itself, for a side channel."""
    rng = np.random.default_rng(seed)
    pos = np.sort(rng.choice(np.arange(int(0.0004 * SR), int(span_ms * 1e-3 * SR)), n_taps, replace=False))
    g = rng.choice([-1.0, 1.0], n_taps) * np.exp(-pos / (tau_ms * 1e-3 * SR))
    g /= np.sqrt(np.sum(g ** 2))
    out = np.zeros_like(m)
    for k, gk in zip(pos, g):
        out[k:] += gk * m[:len(m) - k]
    return out


def stem_chain(st, x, pump, pump_bass):
    """Per-stem processing: EQ, filters, sidechain pump, break filter, stereo.
    Linear in the signal (apart from the bass exciter), so build() and the
    analysis tools can push isolated parts through exactly the same chain."""
    n = len(x)
    if st == 'drums':
        return hp(x, 30)
    if st == 'hats':                                    # off-beat open hats: air, no thump
        return shelf_high(hp(x, 250, 2), 9000, 1.5)
    if st == 'perc':                                    # sleigh bells: bright, not harsh
        y = peak_eq(lp(hp(x, 1800, 2), 13000, 2), 4200, -3.0, 1.0)
        # widen the shimmer: a decorrelated copy of the >5 kHz mid goes to the
        # side channel (+L / -R), so the bells spread out while the mono sum
        # is untouched (the side cancels in L+R)
        d = decorrelate(hp(y.mean(axis=1), 5000.0, 2))
        return y + PERC_WIDTH * np.stack([d, -d], 1)
    if st == 'bass':
        y = lp(hp(x, 32), 2600)
        y = y + (10 ** (BASS_LOW_SHELF_DB / 20) - 1) * lp(y, 80.0, 2)   # low shelf: fundamental
        y = y * pump_bass[:, None]
        # harmonic enhancement so the bass line also reads on phone speakers
        ref = np.percentile(np.abs(y), 99.5) + 1e-9
        sat = np.tanh(4.0 * y / ref) * ref / 4.0      # unity small-signal gain
        y = y - 1.6 * lp(hp(sat - y, 160, 2), 1200, 2)  # add 3rd/5th harmonics only
        return filter_build(y, 40.0, 44.0, 48.0, 900.0, 20000.0)
    if st == 'keys':
        return filter_build(shelf_high(hp(x, 110), 5000, 1.0), 40.0, 44.0, 48.0, 1800.0, 20000.0)
    if st == 'bells':
        y = lp(hp(x, 300), 14000)
        # intro (celesta + glock carry the hook): +INTRO_BELLS_PRESENCE_DB
        # around 3 kHz so the first seconds sparkle on phone speakers
        w = span_curve(n, [(0.0, 0.0, 7.8, 8.0, 1.0)])
        sos = sps.butter(1, [2000.0, 5000.0], 'bandpass', fs=SR, output='sos')
        return y + ((10 ** (INTRO_BELLS_PRESENCE_DB / 20) - 1) * w)[:, None] * sps.sosfiltfilt(sos, y, axis=0)
    if st == 'pads':
        return filter_build(hp(x, 120) * pump[:, None], 40.0, 44.0, 48.0, 1400.0, 20000.0)
    if st == 'lead':                                    # presence for the tune
        y = peak_eq(hp(x, 160), 2500, 2.0, 1.2)
        # verse (only the mute trumpet sounds on this stem 8-24 s): band cut +
        # make-up, faded in/out within 40 ms / 130 ms of the section edges
        w = span_curve(n, [(7.96, 8.0, 23.85, 23.98, 1.0)])
        sos = sps.butter(1, [3500.0, 7500.0], 'bandpass', fs=SR, output='sos')
        y = y + ((10 ** (-VERSE_LEAD_DARKEN_DB / 20) - 1) * w)[:, None] * sps.sosfiltfilt(sos, y, axis=0)
        lift = VERSE_LEAD_MAKEUP_DB * w + span_curve(n, CHORUS_LEAD_LIFT)
        return y * (10 ** (lift / 20))[:, None]
    if st == 'brass7':                                  # brass section (tune 8vb), near-dry
        y = peak_eq(hp(x, 110), 2500, 2.0, 1.2)
        return y * (10 ** (span_curve(n, CHORUS_LEAD_LIFT) / 20))[:, None]
    if st == 'brass':                                   # synth brass: one side of the pair, re-panned
        m = shelf_high(hp(x, 150), 4000, 1.0)[:, 0]
        th = SYNTH_BRASS_PAN / 127 * np.pi / 2
        return np.stack([m * np.cos(th), m * np.sin(th)], 1) * np.sqrt(2)
    if st == 'hits':
        return hp(x, 90)
    raise KeyError(st)


def bus_peak_gain(x, crest_db, name, lift_db):
    """Look-ahead peak limiter gain for one bus.  The GM clap/snare/tambourine
    backbeats and the synth-brass stabs have ~19 dB crest factors; shaving
    their top few dB on their OWN bus is far less audible than letting the
    master limiter duck the whole mix on every backbeat."""
    ref = max(10 * np.log10(np.mean(x[int(a * SR):int(e * SR)] ** 2) + 1e-20)
              for a, e in ((24.0, 40.0), (48.0, 64.0)))
    _, gl = limiter(x, ref + crest_db + lift_db, radius_ms=6.0)
    gdb = -20 * np.log10(gl)
    at = ' '.join(f'{T:g}:{gdb[int((T - 0.01) * SR):int((T + 0.08) * SR)].max():.1f}'
                  for T in BUS_LIFT_TIMES)
    print(f'[bus] {name:5s} peak limiter @ {ref + crest_db:6.1f} dBFS (chorus RMS + {crest_db} dB, '
          f'+{BUS_LIFT_DB:g} dB on the hits): max GR {gdb.max():.2f} dB @ {np.argmax(gdb) / SR:.2f}s, '
          f'GR > 1 dB on {100 * np.mean(gdb > 1):.2f}% of samples; GR at the hits (dB) {at}')
    return gl


def build():
    os.makedirs(BUILD, exist_ok=True)
    A = compose()
    write_midi(A, OUT_MID)
    print(f'[midi] wrote {OUT_MID}')

    lats = calibrate_latency()
    lat = int(min(lats))
    print(f'[calib] fluidsynth engine latency (samples): {lats} -> compensate {lat} '
          f'({lat / SR * 1000:.2f} ms)')

    n_total = int(RENDER_END * SR)
    stems = {}
    for st in STEMS:
        chans = [ch for ch, c in CHANNELS.items() if c['stem'] == st]
        mp = os.path.join(BUILD, f'stem_{st}.mid')
        write_midi(A, mp, channels=chans, end_s=RENDER_END)   # extra 2 s so tails exist
        x = fluid_render(mp, os.path.join(BUILD, f'stem_{st}.raw'), extra=STEM_FS_EXTRA.get(st, ()))
        x = x[lat:]                                 # latency compensation
        if len(x) < n_total:
            x = np.vstack([x, np.zeros((n_total - len(x), 2))])
        stems[st] = x[:n_total]
        print(f'[render] {st:6s} channels {chans}  peak {20 * np.log10(np.abs(x).max() + 1e-12):6.1f} dBFS')

    n = n_total
    # ---------------- FX stem ----------------
    fx = np.zeros((n, 2))
    csrc = crash_source()
    for (t0, t1, lv, sd) in RISERS:
        s, x = riser(t0, t1 - FX_GAP, lv, sd, curve=2.2 if t1 - t0 <= 2.0 else 2.8)
        place(fx, x, s)
    for (te, ln, lv) in REV_CYMBALS:
        s, x = reverse_cymbal(csrc, te - FX_GAP, ln, lv)
        place(fx, x, s)
    s, x = downlifter(40.0, 2.0, -28, 11)
    place(fx, x, s)
    for (tt, lv, du, root) in SUB_HITS:
        s, x = sub_hit(tt, lv, dur=du, root=root)
        place(fx, x, s)
    # bright noise-burst crash on the big downbeats (air band opens on the hit)
    for (tt, lv, dec, sd) in AIR_CRASHES:
        s, x = air_crash(tt, lv, sd, decay=dec)
        place(fx, x, s)

    # ---------------- layered synth kick ----------------
    kick = np.zeros((n, 2))
    for i, (tt, vel) in enumerate(sorted(A.kicks)):
        kg = 10 ** (-3.0 / 20) if abs(tt - 68.0) < 1e-6 else 1.0    # final hit: less sub pile-up
        if tt < 24.0 or 40.0 <= tt < 48.0:
            kg *= 10 ** (-3.0 / 20)                                   # lighter verse / build kick
        place(kick, synth_kick(vel, i) * kg, int(round(tt * SR)))

    # ---------------- kick-driven pump ----------------
    td, tdb = [], []
    for tt, vel in A.kicks:
        if 24.0 <= tt < 40.0 or 48.0 <= tt < 64.0:
            td.append((tt, PUMP_DB['chorus']))
            tdb.append((tt, 1.5))
        elif 8.0 <= tt < 24.0 or 44.0 <= tt < 48.0:
            td.append((tt, PUMP_DB['verse']))
            tdb.append((tt, 0.6))
    pump = duck_curve(td, n, tau=PUMP_TAU)
    pump_bass = duck_curve(tdb, n, tau=0.05)

    # ---------------- stem processing + bus peak control + mix ----------------
    parts = {st: stem_chain(st, stems[st], pump, pump_bass) for st in STEMS}
    parts['kick'], parts['fx'] = kick, fx
    lift = span_curve(n, [(T - 0.010, T, T + 0.050, T + 0.080, BUS_LIFT_DB) for T in BUS_LIFT_TIMES])
    busg = {}
    for name, crest in BUS_PEAK_CREST.items():
        busg[name] = bus_peak_gain(parts[name], crest, name, lift)
        parts[name] = parts[name] * busg[name][:, None]
    g = {k: 10 ** (v / 20) for k, v in STEM_GAINS_DB.items()}
    mix = sum(parts[k] * g[k] for k in parts)
    dump = bool(os.environ.get('TRILHA_DUMP_STEMS'))
    if dump:                                         # analysis aid: gained, pre-master stems
        for k in parts:
            np.save(os.path.join(BUILD, f'mixstem_{k}.npy'), (parts[k] * g[k])[:NFRAMES].astype(np.float32))
    mix = mix[:NFRAMES]
    mix = hp(mix, 22)                               # DC / rumble
    mix -= mix.mean(axis=0)

    # ---------------- master ----------------
    I0, tp0, _ = ffmpeg_loudness(mix)
    pre_db = -18.0 - I0
    mix *= 10 ** (pre_db / 20)                      # pre-normalise for the compressor
    thr = COMP_THR_DB + span_curve(len(mix), [FINAL_COMP_LIFT, TAG_COMP_LIFT])
    comp, gr = bus_compressor(mix, thr_db=thr, ratio=2.2)
    tagg = tag_ramp(len(comp))
    comp *= tagg[:, None]                            # tag staircase, before the limiter
    print(f'[master] tag staircase {"/".join(f"{v:+.1f}" for v in TAG_RAMP_DB)} dB on the 64/65/66/67 stabs')
    print(f'[master] pre-mix loudness {I0:.2f} LUFS; bus comp max GR {gr.max():.2f} dB, '
          f'mean GR in choruses {gr[int(24 * SR):int(40 * SR)].mean():.2f} dB')
    print('[master] bus comp GR just before the hits (causal: no pre-ducking): ' + ', '.join(
        f'{T:.0f}s: {gr[int((T - 0.1) * SR)]:.2f}/{gr[int((T - 0.05) * SR)]:.2f}/{gr[int(T * SR)]:.2f} dB'
        for T in (8.0, 24.0, 48.0, 68.0)) + '  (T-100ms/T-50ms/T)')
    fade = final_fade(NFRAMES)
    I1, _, _ = ffmpeg_loudness(comp * fade[:, None])
    gain_db = TARGET_LUFS - I1                       # pass 1 -> linear gain
    # true-peak limiter at MASTER_TP; where the 160k AAC encode still overshoots
    # (lossy coding of the noisy drop transients), the ceiling is pulled down
    # locally (codec-aware dips, +-40 ms) until the encode stays < AAC_TP_MAX
    ceil_db = MASTER_TP - 0.1
    dips = np.zeros(NFRAMES)
    out = None
    for it in range(12):
        y, lg = limiter(comp * 10 ** (gain_db / 20), ceil_db - dips, true_peak=True)
        y *= fade[:, None]
        I, TP, LRA = ffmpeg_loudness(y)             # pass 2 (verification / correction)
        lgr = -20 * np.log10(lg)
        ok_i = abs(I - TARGET_LUFS) <= 0.1
        ok_tp = TP <= MASTER_TP - 0.02
        aac = {}
        if ok_i and ok_tp:
            # measure exactly what will be written (silent tail, dither, int16),
            # encoded at both deliverable bitrates; ebur128 decides, the decoded
            # true-peak envelope says where to dip
            yq = y.copy()
            yq[-int(0.1 * SR):] = 0.0
            yq = to_int16(yq).astype(np.float64) / 32768.0
            env = None
            for br in ('160k', '256k'):
                e_ = 20 * np.log10(tp_envelope(aac_decoded(yq, br)) + 1e-12)
                aac[br] = file_true_peak(os.path.join(BUILD, f'aac_loop_{br}.m4a'))
                env = e_ if env is None else np.maximum(env, e_)
        print(f'[master] pass {it + 2}: gain {gain_db:+.2f} dB ceiling {ceil_db:.2f} dBTP '
              f'(AAC dips max {dips.max():.2f} dB on {np.mean(dips > 0.05) * DUR:.2f} s) -> I {I:.2f} LUFS, '
              f'TP {TP:.2f} dBTP, AAC TP ' + (' '.join(f'{k} {v:.2f}' for k, v in aac.items()) or '-') +
              f', LRA {LRA:.1f}; limiter max GR {lgr.max():.2f} dB '
              f'@ {np.argmax(lgr) / SR:.3f}s, GR>1dB on {100 * np.mean(lgr > 1):.2f}% of samples')
        out, out_lgr, out_lg, out_gain = y, lgr, lg, gain_db
        if ok_i and ok_tp:
            if max(aac.values()) <= AAC_TP_MAX - 0.15:
                break
            over = np.maximum(0.0, env - (AAC_TP_MAX - 0.3))
            R = int(0.04 * SR)
            over = ndimage.maximum_filter1d(over, size=2 * R + 1)
            dips = dips + ndimage.uniform_filter1d(over, size=R)     # what is still over, added
            continue
        if not ok_tp:
            ceil_db -= (TP - (MASTER_TP - 0.05))
        gain_db += TARGET_LUFS - I
    print('[master] limiter GR on the hits (max in T-10..T+80 ms): ' + ', '.join(
        f'{T:g}s {out_lgr[int((T - 0.01) * SR):int((T + 0.08) * SR)].max():.2f}'
        for T in BUS_LIFT_TIMES) + ' dB')
    w68 = out_lgr[int(67.99 * SR):int(68.2 * SR)]
    print(f'[master] limiter GR on the final hit (67.99-68.20 s): max {w68.max():.2f} dB, '
          f'> 1 dB for {np.sum(w68 > 1) / SR * 1000:.1f} ms')
    out[-int(0.1 * SR):] = 0.0                       # guarantee digital silence at the end
    if dump:                                         # analysis aid: every gain curve of the chain
        mg = 10 ** (pre_db / 20) * 10 ** (-gr / 20) * tagg * 10 ** (out_gain / 20) * out_lg * fade
        mg[-int(0.1 * SR):] = 0.0
        np.savez(os.path.join(BUILD, 'curves.npz'), pump=pump, pump_bass=pump_bass, master_gain=mg,
                 lat=lat, **{f'bus_{k}': v for k, v in busg.items()})
    y16 = to_int16(out)
    assert y16.shape == (NFRAMES, 2)
    write_wav16(OUT_WAV, y16)
    print(f'[wav] wrote {OUT_WAV}')

    def bar_chord(i):
        a, c = CHART[i]
        return a if a == c else f'{a}-{c}'

    est = dict(
        bpm=BPM,
        bar_seconds=BAR,
        sections=[dict(name=nm, start=s, end=e) for nm, s, e in SECTIONS],
        accents=ACCENTS,
        duration_s=DUR,
        song='Jingle Bells ("Bate o Sino"), J. L. Pierpont, 1857 - public domain; '
             'original instrumental pop/dance arrangement',
        key='G major (0-48 s) -> A major (48-74 s)',
        key_change_s=KEY_CHANGE_T,
        time_signature='4/4',
        beat_seconds=BEAT,
        bars=[dict(bar=i + 1, start=BAR * i, chord=bar_chord(i)) for i in range(37)],
        risers=[dict(start=a, end=e) for a, e, _, _ in RISERS],
        fills=[dict(start=7.0, end=8.0, what='snare roll + riser'),
               dict(start=23.0, end=24.0, what='drum fill + riser + reverse cymbal'),
               dict(start=39.5, end=40.0, what='drums drop out after HEY (air)'),
               dict(start=44.0, end=48.0, what='build: kick 4ths->8ths, snare roll, riser, filter opens'),
               dict(start=63.0, end=64.0, what='tom fill'),
               dict(start=67.0, end=68.0, what='snare roll crescendo + riser')],
        hits=[dict(t=t, what=w) for t, w in (
            (8.0, 'verse downbeat: crash + crash 2 + air crash + sub'),
            (20.0, '"laughing all the way": splash, brass answers + glock on the off-beats'),
            (24.0, 'drop 1: crash + orchestra hit + sub'),
            (30.0, 'crash + timpani (photo swap)'), (36.0, 'crash + timpani (strobes)'),
            (39.0, 'HEY! orchestra hit + crash'),
            (48.0, 'drop 2 (key change): crash + orchestra hit + sub'),
            (54.0, 'crash + timpani'), (60.0, 'crash + timpani'),
            (64.0, 'tag stab "one"'), (65.0, 'tag stab "horse"'), (66.0, 'tag stab "o-"'),
            (67.0, 'tag stab "-pen"'), (68.0, 'final tutti "SLEIGH!"'))],
    )
    with open(OUT_JSON, 'w') as f:
        json.dump(est, f, indent=2, ensure_ascii=False)
    print(f'[json] wrote {OUT_JSON}')
    return A


# --------------------------------------------------------------------------
# Verification
# --------------------------------------------------------------------------
def onset_offset_ms(x, T, thr_db=6.0, win_ms=1.0):
    """First transient around T.  Energy envelope = |analytic signal|^2 of the
    mono mix (Hilbert), averaged over 1 ms windows; this has no zero-crossing
    dips on low-frequency kick/sub waveforms.  The onset is the centre of the
    first window in [T-20ms, T+30ms] whose energy exceeds the maximum of the
    window [T-40ms, T-8ms] by thr_db.
    Returns (offset in ms, jump in dB over that baseline within 10 ms)."""
    s0, s1 = int((T - 0.1) * SR), int((T + 0.1) * SR)
    seg = x[s0:s1].mean(axis=1)
    env2 = np.abs(sps.hilbert(seg)) ** 2
    w = int(win_ms * 1e-3 * SR)
    c = np.concatenate([[0], np.cumsum(env2)])
    L = 10 * np.log10((c[w:] - c[:-w]) / w + 1e-14)
    tk = s0 / SR + (np.arange(len(L)) + w / 2) / SR      # window centre times
    base = L[(tk >= T - 0.040) & (tk <= T - 0.008)].max()
    cand = np.where((tk >= T - 0.020) & (tk <= T + 0.030) & (L > base + thr_db))[0]
    if len(cand) == 0:
        return None, None
    k = cand[0]
    return (tk[k] - T) * 1000.0, L[k:k + int(0.01 * SR)].max() - base


def midi_notes(path):
    """[(track name, channel, start s, end s, pitch, velocity)] from a MIDI file"""
    mid = mido.MidiFile(path)
    out = []
    for tr in mid.tracks:
        name = next((m.name for m in tr if m.type == 'track_name'), '')
        acc = 0
        on = {}
        for m in tr:
            acc += m.time
            if m.type == 'note_on' and m.velocity > 0:
                on[(m.channel, m.note)] = (acc, m.velocity)
            elif m.type in ('note_off', 'note_on') and (m.channel, m.note) in on:
                t0, v = on.pop((m.channel, m.note))
                out.append((name, m.channel, t0 / TPB * BEAT, acc / TPB * BEAT, m.note, v))
    return out


def expected_melody():
    """{section: [(start s, dur s, pitch)]} straight from the spec tables"""
    def ev(meas, bar0):
        return [(t * BEAT, d * BEAT, p) for t, d, p in mel_events(meas, bar0)]
    return {'INTRO': ev(CHORUS_G[:4], 0), 'VERSE': ev(VERSE_G, 4), 'CHORUS1': ev(CHORUS_G, 12),
            'BREAK': ev(CHORUS_G[:4], 20), 'CHORUS2': ev(CHORUS2_A, 24), 'OUTRO': ev(TAG_A, 32),
            'FINAL': [(68.0, 2.0, FINAL_NOTE)]}


def melody_check(notes):
    """Compare the tune-carrying channel of every section with the tables:
    same pitches (after removing the octave offset), same onsets, and each
    note sounding for 80-100 % of its written length (articulation)."""
    exp = expected_melody()
    ok_all = True
    lines = []
    for nm, s, e in SECTIONS:
        ch, off = LEAD_MAP[nm]
        # note-ons written early on purpose (slow brass attacks): undo the shift
        pre = (TUNE12_PRE_TICKS if ch == FLUTE_CH else PRE_TICKS.get(ch, 0)) / TPB * BEAT
        got = sorted((t0 + pre, t1 - t0 - pre, p - off) for (_, c, t0, t1, p, _) in notes
                     if c == ch and s - 1e-6 <= t0 + pre < e - 1e-6)
        # an octave doubling on the tune channel (the trumpet 8va on the tag's
        # "-pen") is not a melody note: keep the lowest note of each onset
        dbl = [g for g in got if any(abs(h[0] - g[0]) < 1e-6 and h[2] == g[2] - 12 for h in got)]
        got = [g for g in got if g not in dbl]
        want = exp[nm]
        if nm == 'FINAL':
            got = [g for g in got if g[2] == FINAL_NOTE][:1]
        bad = []
        if len(got) != len(want):
            bad.append(f'{len(got)} notes vs {len(want)} expected')
        for (gt, gd, gp), (wt, wd, wp) in zip(got, want):
            if abs(gt - wt) > 1e-3 or gp != wp:
                bad.append(f'{gt:.3f}s {nn(gp)} vs {wt:.3f}s {nn(wp)}')
            elif nm != 'FINAL' and not (0.4 * wd <= gd <= wd + 1e-6):
                bad.append(f'{gt:.3f}s {nn(gp)} length {gd:.3f}s vs {wd:.3f}s')
        ok = not bad
        ok_all &= ok
        lines.append(f'  {nm:8s} {CHANNELS[ch]["name"]:20s} (octave {off:+d}, on {-pre * 1000:+.1f} ms): {len(got):2d} notes '
                     f'{" ".join(nn(p) for _, _, p in want[:12])}{" ..." if len(want) > 12 else ""}'
                     f'{f" (+{len(dbl)} 8va)" if dbl else ""}  '
                     f'{"OK" if ok else "MISMATCH " + "; ".join(bad[:4])}')
    return ok_all, lines


def verify(A=None):
    print('\n================ VERIFICATION ================')
    # ---- ffprobe ----
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                        'stream=codec_name,sample_rate,channels,bits_per_sample,duration,duration_ts',
                        '-of', 'json', OUT_WAV], capture_output=True, text=True)
    st = json.loads(r.stdout)['streams'][0]
    with wave.open(OUT_WAV, 'rb') as w:
        nfr = w.getnframes()
    print(f"ffprobe: codec {st['codec_name']}, {st['sample_rate']} Hz, {st['channels']} ch, "
          f"{st.get('bits_per_sample')} bit, duration {st['duration']} s, duration_ts {st.get('duration_ts')}")
    print(f'frames: {nfr}  (expected {NFRAMES}) -> {"OK" if nfr == NFRAMES else "FAIL"}')

    # ---- loudness ----
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', OUT_WAV, '-af', 'ebur128=peak=true',
                        '-f', 'null', '-'], capture_output=True, text=True)
    summ = r.stderr[r.stderr.rfind('Summary:'):]
    I = float(re.search(r'I:\s+(-?[\d.]+) LUFS', summ).group(1))
    LRA = float(re.search(r'LRA:\s+(-?[\d.]+) LU', summ).group(1))
    TPk = float(re.search(r'Peak:\s+(-?[\d.]+|-inf) dBFS', summ).group(1))
    print(f'ebur128: integrated {I:.1f} LUFS, LRA {LRA:.1f} LU, true peak {TPk:.1f} dBTP '
          f'({"OK" if TPk <= MASTER_TP + 0.05 else "CHECK"}: aim {MASTER_TP}, limit {TARGET_TP})')
    aac = {br: aac_true_peak(OUT_WAV, br) for br in ('160k', '256k')}
    print('AAC encodes (ffmpeg aac): ' + ', '.join(f'{br} true peak {v:.2f} dBTP' for br, v in aac.items()) +
          f' -> {"OK" if max(aac.values()) <= AAC_TP_MAX else "FAIL"} (limit {AAC_TP_MAX} dBTP)')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', OUT_WAV, '-af',
                        'loudnorm=I=-14:TP=-1:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])
    print(f"loudnorm: input_i {js['input_i']} LUFS, input_tp {js['input_tp']} dBTP, "
          f"input_lra {js['input_lra']} LU")

    x = read_wav16(OUT_WAV)
    # ---- clipping / DC / silence ----
    raw = np.round(x * 32768).astype(int)
    nclip = int(np.sum(np.abs(raw) >= 32767))
    print(f'sample peak {20 * np.log10(np.abs(x).max()):.2f} dBFS; samples at full scale: {nclip}; '
          f'DC offset L {x[:, 0].mean():.2e} R {x[:, 1].mean():.2e}')
    tail = x[-int(0.08 * SR):]
    last_nz = int(np.nonzero(np.abs(x).max(1) > 0)[0][-1]) / SR
    print(f'last 80 ms: peak {np.abs(tail).max():.2e}, all zero = {bool(np.all(tail == 0))}; '
          f'last non-zero sample at {last_nz:.3f} s; first sample {x[0].tolist()}')

    # ---- per-bar RMS ----
    print('\nPer-bar RMS (dBFS):')
    sec_of = lambda t: next(nm for nm, s, e in SECTIONS if s <= t < e)
    rms = []
    for bar in range(37):
        seg = x[int(bar * 2.0 * SR):int((bar + 1) * 2.0 * SR)]
        v = 10 * np.log10(np.mean(seg ** 2) + 1e-20)
        rms.append(v)
        print(f'  bar {bar + 1:2d}  {bar * 2:5.1f}-{bar * 2 + 2:5.1f}s  {sec_of(bar * 2.0):8s} '
              f'{"/".join(CHART[bar]) if CHART[bar][0] != CHART[bar][1] else CHART[bar][0]:10s} {v:7.1f}  '
              + '#' * max(0, int((v + 50) / 1.0)))
    sec_rms = {}
    for nm, s, e in SECTIONS:
        seg = x[int(s * SR):int(e * SR)]
        sec_rms[nm] = 10 * np.log10(np.mean(seg ** 2) + 1e-20)
    print('Section RMS: ' + ', '.join(f'{k} {v:.1f}' for k, v in sec_rms.items()))
    order_ok = (sec_rms['INTRO'] < sec_rms['VERSE'] < sec_rms['CHORUS1'] <= sec_rms['CHORUS2'] and
                sec_rms['BREAK'] < sec_rms['VERSE'])
    print(f'energy shape intro<verse<chorus1<=chorus2, break<verse: {"OK" if order_ok else "CHECK"}')

    # ---- onsets ----
    print('\nOnset timing (first transient around the grid point):')
    onsets = {}
    for T in (8.0, 20.0, 24.0, 30.0, 36.0, 39.0, 48.0, 64.0, 65.0, 66.0, 67.0, 68.0):
        off, jump = onset_offset_ms(x, T)
        onsets[str(T)] = off
        if off is None:
            print(f'  t={T:5.1f}s  no transient >= 6 dB found  FAIL')
            continue
        print(f'  t={T:5.1f}s  offset {off:+6.2f} ms  (energy jump {jump:.1f} dB)  '
              f'{"OK" if abs(off) <= 10 else "FAIL"}')
    nz = int(np.argmax(np.abs(x).max(1) > 10 ** (-60 / 20)))
    print(f'  t=  0.0s  first sample above -60 dBFS at {nz / SR * 1000:+.2f} ms')
    if A is None:
        A = compose()
    kick_offs = []
    for tt, vel in sorted(A.kicks):
        if tt < 1 or tt > 72:
            continue
        off, jump = onset_offset_ms(x, tt, thr_db=3.0)
        if off is not None:
            kick_offs.append(off)
    kick_offs = np.array(kick_offs)
    print(f'  all kick hits ({len(kick_offs)}/{len(A.kicks)} detected): mean {kick_offs.mean():+.2f} ms, '
          f'max |offset| {np.abs(kick_offs).max():.2f} ms, within 10 ms: '
          f'{int(np.sum(np.abs(kick_offs) <= 10))}')

    # ---- air band (> 6 kHz) around the big downbeats ----
    xh = hp(x, 6000.0, 4)
    db = lambda a, b_: 10 * np.log10(np.mean(xh[int(a * SR):int(b_ * SR)] ** 2) + 1e-20)
    print('\nAir band >6 kHz (dBFS) 200 ms before vs 300 ms after each hit:')
    for T in (8.0, 24.0, 39.0, 48.0, 64.0, 68.0):
        pre, post = db(T - 0.2, T), db(T, T + 0.3)
        print(f'  t={T:5.1f}s  before {pre:6.1f}  after {post:6.1f}  ({post - pre:+.1f} dB) '
              f'{"OK" if post >= pre else "CHECK"}')

    # ---- ring-out after the final hit ----
    steps = [(t, 10 * np.log10(np.mean(x[int(t * SR):int((t + 0.25) * SR)] ** 2) + 1e-20))
             for t in np.arange(68.0, 74.0, 0.25)]
    mono_ok = all(steps[i + 1][1] <= steps[i][1] + 0.05 for i in range(len(steps) - 1))
    print('Ring-out RMS per 250 ms from 68 s: ' + ' '.join(f'{v:.1f}' for _, v in steps) +
          f'  -> monotonic decay: {"OK" if mono_ok else "CHECK"}')

    # ---- clicks ----
    # isolated HF spikes (>14 dB over the local 30 ms median of the >12 kHz
    # envelope) that are NOT within 12 ms of a note-on or an FX start/end
    notes = midi_notes(OUT_MID)
    evt = [t0 for (_, _, t0, _, _, _) in notes]
    evt = np.array(sorted(set(evt + ACCENT_TIMES + [a for a, _, _, _ in RISERS])))
    hf = np.abs(hp(x.mean(axis=1)[:, None], 12000, 4)[:, 0])
    w = 12
    envd = ndimage.maximum_filter1d(hf, w)[::w]
    loc = ndimage.median_filter(envd, size=int(0.03 * SR / w))
    ratio = 20 * np.log10((envd + 1e-9) / (loc + 1e-9))
    spikes = np.where((ratio > 14) & (envd > 10 ** (-60 / 20)))[0] * w / SR
    unexplained = [t for t in spikes if np.min(np.abs(evt - t)) > 0.012]
    print(f'\nClick check: {len(spikes)} HF spike samples above -60 dBFS at note/hit onsets; '
          f'unexplained spikes: {len(unexplained)}'
          + (f' at {sorted(set(round(t, 3) for t in unexplained))[:10]}' if unexplained else ''))
    edge = []
    for t in sorted(set([s for _, s, _ in SECTIONS] + [DUR])):
        a, bnd = max(0, int((t - 0.003) * SR)), min(len(x) - 1, int((t + 0.003) * SR))
        sm = x[a:bnd + 1]
        edge.append(f'{t:.0f}s:{20 * np.log10(np.abs(np.diff(sm, axis=0)).max() + 1e-9):.1f}')
    print('Largest sample step (dBFS) within +-3 ms of section edges (onsets of hits are '
          'expected there): ' + ', '.join(edge))

    # ---- key check (G major until 48 s, A major after; chord tones of the
    #      chromatic dominants A7 / E7 allowed while those chords sound) ----
    outkey = []
    total = 0
    # note-ons written early (PRE_TICKS / TUNE12_PRE_TICKS) are judged at their grid time
    q = BEAT / 4
    knotes = [(nm_, c, round(t0 / q) * q if (c in (LEAD_CH, BRASS_CH, FLUTE_CH) and
                                            0 < round(t0 / q) * q - t0 < 0.02) else t0, t1, p, v)
             for (nm_, c, t0, t1, p, v) in notes]
    for (_, c, t0, t1, p, v) in knotes:
        if c in (9, 13):
            continue
        total += 1
        bar = min(36, int(t0 // BAR))
        allowed = key_pcs_at(t0) | set(CHORD_PCS[chord_at(bar, (t0 - bar * BAR) / BEAT)])
        if p % 12 not in allowed:
            outkey.append((round(t0, 3), c, nn(p)))
    chrom = sorted(set((nn(p)[:-1], chord_at(min(36, int(t0 // BAR)), (t0 % BAR) / BEAT))
                       for (_, c, t0, _, p, _) in knotes
                       if c not in (9, 13) and p % 12 not in key_pcs_at(t0)))
    tim = [nn(p) for (_, c, _, _, p, _) in notes if c == 13]
    print(f'\nKey check: {total} pitched notes (+{len(tim)} timpani: {", ".join(tim)}); '
          f'chromatic dominant tones used (note, bar chord): {chrom}; '
          f'out-of-key/out-of-chord: {outkey if outkey else "none"}')
    rng = {}
    for (_, c, t0, _, p, _) in notes:
        if c != 9:
            lo, hi = rng.get(c, (127, 0))
            rng[c] = (min(lo, p), max(hi, p))
    print('Ranges: ' + '; '.join(f'{CHANNELS[c]["name"]} {nn(lo)}-{nn(hi)}' for c, (lo, hi) in sorted(rng.items())))
    print(f'first note-on: {min(t0 for (_, _, t0, _, _, _) in notes):.3f} s')

    # ---- melody vs the spec tables ----
    mel_ok, lines = melody_check(notes)
    print('\nMelody check (MIDI vs Jingle Bells tables):')
    print('\n'.join(lines))
    print(f'melody: {"OK" if mel_ok else "MISMATCH"}')

    report = dict(frames=nfr, integrated_lufs=I, true_peak_dbtp=TPk, aac_true_peak_dbtp=aac, lra=LRA,
                  onsets_ms=onsets,
                  per_bar_rms_db=[round(v, 1) for v in rms], section_rms=sec_rms,
                  kick_max_abs_offset_ms=float(np.abs(kick_offs).max()), out_of_key=outkey,
                  melody_ok=mel_ok)
    with open(os.path.join(BUILD, 'report.json'), 'w') as f:
        json.dump(report, f, indent=2)
    return report


if __name__ == '__main__':
    if '--verify' in sys.argv:
        verify()
    else:
        arr = build()
        verify(arr)
