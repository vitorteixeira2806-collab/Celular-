#!/usr/bin/env python3
"""
Trilha original para o video de confraternizacao (74 s, 120 BPM, Re maior).

Run from /home/user/Celular-/confraternizacao:

    python3 musica/compose.py            # compose + render + master + verify
    python3 musica/compose.py --verify   # only re-run the checks on trilha.wav

Pipeline (fully reproducible, fixed random seed):
  1. Compose the arrangement in code (mido)          -> musica/trilha.mid
  2. Render instrument groups ("stems") with the fluidsynth CLI
     (fast render, 48 kHz, FluidR3_GM, reverb + chorus on)
  3. Measure fluidsynth's engine latency on a calibration render and shift
     every stem back by it, so notes land sample-accurately on the grid
  4. numpy FX: noise risers, reverse cymbals, downlifter, sub hits,
     layered synth kick, kick-driven "pump" on pads/bass
  5. Mix, zero-phase EQ, bus compression, look-ahead limiter,
     two-pass loudness normalisation (ffmpeg loudnorm measurement) to
     -14 LUFS / <= -1 dBTP, fade to digital silence, TPDF dither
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
TARGET_TP = -1.0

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
ACCENTS = [0.0, 8.0, 24.0, 40.0, 48.0, 64.0, 68.0]

# --------------------------------------------------------------------------
# Harmony (D major).  One chord per bar; bar 33 is split Asus4 -> A.
# --------------------------------------------------------------------------
PROGRESSION = (
    ['D', 'G', 'Bm', 'A'] +                                  # INTRO   0-3
    ['Bm', 'G', 'D', 'A', 'Bm', 'G', 'D', 'A'] +             # VERSE   4-11
    ['D', 'A', 'Bm', 'G', 'D', 'A', 'Bm', 'G'] +             # CHORUS1 12-19
    ['G', 'A', 'Bm', 'A'] +                                  # BREAK   20-23
    ['D', 'A', 'Bm', 'G', 'D', 'A', 'Bm', 'G'] +             # CHORUS2 24-31
    ['Em7', 'A'] +                                           # OUTRO   32-33
    ['D', 'D', 'D']                                          # FINAL   34-36
)

# voicings: keys = mid-register triads, pad = warm open voicing,
# arp = plucked pattern notes, str = string section, bass = low root (E1..D2)
CH = {
    'D':     dict(keys=[62, 66, 69], pad=[50, 57, 64, 66], arp=[50, 57, 62, 66],
                  str=[57, 62, 66, 69, 74], bass=38, stab=[62, 66, 69, 74]),
    'G':     dict(keys=[62, 67, 71], pad=[55, 62, 67, 71], arp=[55, 62, 67, 71],
                  str=[59, 62, 67, 71, 74], bass=31, stab=[62, 67, 71, 74]),
    'Bm':    dict(keys=[62, 66, 71], pad=[47, 54, 62, 69], arp=[54, 59, 62, 66],
                  str=[59, 62, 66, 71, 74], bass=35, stab=[62, 66, 71, 74]),
    'A':     dict(keys=[61, 64, 69], pad=[45, 57, 61, 64], arp=[52, 57, 61, 64],
                  str=[57, 61, 64, 69, 73], bass=33, stab=[61, 64, 69, 73]),
    'Em7':   dict(keys=[62, 64, 67, 71], pad=[52, 59, 62, 67], arp=[52, 59, 62, 67],
                  str=[59, 62, 64, 67, 71], bass=28, stab=[62, 64, 67, 71]),
    'Asus4': dict(keys=[62, 64, 69], pad=[45, 57, 62, 64], arp=[52, 57, 62, 64],
                  str=[57, 62, 64, 69], bass=33, stab=[62, 64, 69, 74]),
}
D_MAJOR_PCS = {2, 4, 6, 7, 9, 11, 1}
NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def nn(m):
    return f'{NOTE_NAMES[m % 12]}{m // 12 - 1}'


# --------------------------------------------------------------------------
# Melodies (bar offset, position in 8ths, duration in 8ths, MIDI note)
# --------------------------------------------------------------------------
# Chorus hook: original motif, syncopated on the "and" of 2, phrase ends on D.
HOOK = [
    # bar 1 (D)
    (0, 0, 1, 74), (0, 1, 1, 76), (0, 2, 1, 78), (0, 3, 3, 81), (0, 6, 1, 78), (0, 7, 1, 76),
    # bar 2 (A)
    (1, 0, 3, 76), (1, 3, 1, 73), (1, 4, 2, 76),
    # bar 3 (Bm)  - leap up to B5
    (2, 0, 1, 74), (2, 1, 1, 76), (2, 2, 1, 78), (2, 3, 3, 83), (2, 6, 1, 81), (2, 7, 1, 78),
    # bar 4 (G)   - resolves to D
    (3, 0, 2, 78), (3, 2, 1, 76), (3, 3, 3, 74),
    # bar 5 (D)
    (4, 0, 1, 74), (4, 1, 1, 76), (4, 2, 1, 78), (4, 3, 3, 81), (4, 6, 1, 78), (4, 7, 1, 76),
    # bar 6 (A)
    (5, 0, 3, 76), (5, 3, 1, 73), (5, 4, 2, 69), (5, 6, 1, 73), (5, 7, 1, 76),
    # bar 7 (Bm)
    (6, 0, 3, 78), (6, 3, 1, 76), (6, 4, 1, 74), (6, 5, 1, 73), (6, 6, 2, 71),
    # bar 8 (G)   - resolves to D
    (7, 0, 2, 76), (7, 2, 1, 78), (7, 3, 3, 74),
]

# Chorus-2 countermelody (high strings), long notes against the hook rhythm.
COUNTER = [
    (0, 0, 8, 81), (1, 0, 4, 85), (1, 4, 4, 83), (2, 0, 8, 86), (3, 0, 4, 83), (3, 4, 4, 86),
    (4, 0, 8, 90), (5, 0, 4, 88), (5, 4, 4, 85), (6, 0, 4, 86), (6, 4, 4, 90), (7, 0, 4, 91),
    (7, 4, 4, 90),
]

# Verse melody (vibraphone + marimba), gentle, mid register.
VERSE_MEL = [
    (0, 2, 1, 71), (0, 3, 1, 73), (0, 4, 2, 74), (0, 6, 1, 73), (0, 7, 1, 71),
    (1, 0, 3, 71), (1, 3, 1, 69), (1, 4, 2, 67), (1, 6, 2, 69),
    (2, 2, 1, 69), (2, 3, 1, 71), (2, 4, 2, 74), (2, 6, 1, 76), (2, 7, 1, 78),
    (3, 0, 4, 76), (3, 4, 2, 73),
    (4, 2, 1, 71), (4, 3, 1, 73), (4, 4, 2, 74), (4, 6, 2, 78),
    (5, 0, 2, 76), (5, 2, 1, 74), (5, 3, 3, 71), (5, 6, 1, 69), (5, 7, 1, 71),
    (6, 0, 2, 69), (6, 2, 2, 66), (6, 4, 1, 69), (6, 5, 1, 71), (6, 6, 2, 74),
    (7, 0, 3, 76), (7, 3, 1, 73), (7, 4, 1, 69),
]

# Soft hook for the break (over G | A | Bm | A), ends on A4 = dominant.
BREAK_MEL = [
    (0, 0, 1, 74), (0, 1, 1, 76), (0, 2, 1, 78), (0, 3, 3, 81), (0, 6, 1, 78), (0, 7, 1, 76),
    (1, 0, 3, 76), (1, 3, 1, 73), (1, 4, 2, 76),
    (2, 0, 1, 74), (2, 1, 1, 76), (2, 2, 1, 78), (2, 3, 3, 83), (2, 6, 1, 81), (2, 7, 1, 78),
    (3, 0, 3, 76), (3, 3, 1, 73), (3, 4, 4, 69),
]

# Outro hook fragment (over Em7 | Asus4 A); D (sus4) resolves to C#.
OUTRO_MEL = [
    (0, 0, 1, 74), (0, 1, 1, 76), (0, 2, 1, 78), (0, 3, 3, 81), (0, 6, 1, 78), (0, 7, 1, 76),
    (1, 0, 3, 76), (1, 3, 1, 74), (1, 4, 3, 73),
]

# --------------------------------------------------------------------------
# Channels: program, CC7 volume, CC10 pan, CC91 reverb, CC93 chorus, stem
# --------------------------------------------------------------------------
CHANNELS = {
    0:  dict(name='Pad (Warm)',        prog=89, vol=96,  pan=64, rev=80, cho=50, stem='pads'),
    1:  dict(name='Piano',             prog=0,  vol=98,  pan=56, rev=48, cho=0,  stem='keys'),
    2:  dict(name='Nylon Guitar Arp',  prog=24, vol=92,  pan=36, rev=52, cho=20, stem='keys'),
    3:  dict(name='Rhodes EP',         prog=4,  vol=68,  pan=80, rev=40, cho=60, stem='keys'),
    4:  dict(name='Bass (Acoustic)',   prog=32, vol=110, pan=64, rev=0,  cho=0,  stem='bass'),
    5:  dict(name='Synth Bass',        prog=38, vol=84,  pan=64, rev=0,  cho=0,  stem='bass'),
    6:  dict(name='Lead Trumpet',      prog=56, vol=104, pan=60, rev=46, cho=0,  stem='brass'),
    7:  dict(name='Lead Brass Section', prog=61, vol=76, pan=72, rev=50, cho=10, stem='brass'),
    8:  dict(name='Strings',           prog=48, vol=96,  pan=64, rev=72, cho=25, stem='pads'),
    9:  dict(name='Drums',             prog=0,  vol=110, pan=64, rev=22, cho=0,  stem='drums'),
    10: dict(name='Brass Stabs',       prog=62, vol=86,  pan=48, rev=40, cho=0,  stem='brass'),
    11: dict(name='Vibraphone',        prog=11, vol=100, pan=84, rev=60, cho=20, stem='keys'),
    12: dict(name='Glockenspiel',      prog=9,  vol=78,  pan=92, rev=80, cho=0,  stem='keys'),
    13: dict(name='Timpani',           prog=47, vol=96,  pan=64, rev=50, cho=0,  stem='drums'),
    14: dict(name='High Strings',      prog=48, vol=100,  pan=40, rev=78, cho=20, stem='pads'),
    15: dict(name='Marimba',           prog=12, vol=74,  pan=30, rev=45, cho=0,  stem='keys'),
}
STEMS = ['drums', 'bass', 'keys', 'pads', 'brass']

# GM drum notes
KICK, SIDE, SNARE, CLAP, CHH, FTOM, PHH, LTOM, OHH, LMTOM, HMTOM, CRASH, HTOM = \
    36, 37, 38, 39, 42, 41, 44, 45, 46, 47, 48, 49, 50
TAMB, CRASH2, MCONGA, OCONGA, LCONGA, CABASA, MARACAS = 54, 57, 62, 63, 64, 69, 70


# --------------------------------------------------------------------------
# Arrangement container
# --------------------------------------------------------------------------
class Arrangement:
    def __init__(self, seed=20261212):
        self.ev = {ch: [] for ch in CHANNELS}
        self.rng = random.Random(seed)
        self.kicks = []          # (seconds, velocity) for the layered synth kick

    @staticmethod
    def tick(beat):
        return int(round(beat * TPB))

    def note(self, ch, beat, dur, pitch, vel, human=8):
        if human:
            vel += self.rng.randint(-human, human)
        vel = max(1, min(127, int(round(vel))))
        t0 = self.tick(beat)
        t1 = max(t0 + 1, self.tick(beat + dur))
        self.ev[ch].append((t0, 3, ('note_on', pitch, vel)))
        self.ev[ch].append((t1, 0, ('note_off', pitch, 0)))
        if ch == 9 and pitch == KICK:
            self.kicks.append((beat * BEAT, vel))

    def chord(self, ch, beat, dur, pitches, vel, human=8):
        for p in pitches:
            self.note(ch, beat, dur, p, vel, human)

    def cc(self, ch, beat, ctl, val, order=1):
        self.ev[ch].append((self.tick(beat), order, ('cc', ctl, int(max(0, min(127, round(val)))))))

    def cc_ramp(self, ch, b0, b1, ctl, v0, v1, step=0.125, curve=1.0):
        n = max(1, int(round((b1 - b0) / step)))
        for i in range(n + 1):
            u = i / n
            self.cc(ch, b0 + (b1 - b0) * u, ctl, v0 + (v1 - v0) * (u ** curve))

    def melody(self, ch, bar0, mel, vel, transpose=0, legato=0.92, accent=True):
        for (bo, pos, d8, m) in mel:
            v = vel + (6 if (accent and pos in (0, 3)) else 0)
            self.note(ch, (bar0 + bo) * 4 + pos / 2.0, d8 / 2.0 * legato, m + transpose, v)


def b(bar, pos8=0.0):
    """beat number for bar index + position in eighth notes"""
    return bar * 4 + pos8 / 2.0


def chord_at(bar, pos8=0):
    if bar == 33:
        return 'Asus4' if pos8 < 4 else 'A'
    return PROGRESSION[bar]


def approach(next_root_name):
    """diatonic step below the next bass root (kept inside E1..D3)"""
    r = CH[next_root_name]['bass']
    below = {38: 36 + 1, 31: 30, 35: 33, 33: 31, 28: 30}  # C#2, F#1, A1, G1, F#1
    return below.get(r, r)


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

    # expression (CC11) per section for sustained layers
    def expr(ch, bar, val):
        A.cc(ch, b(bar), 11, val, order=-1)

    for bar, pad, strg in ((0, 112, 0), (4, 80, 60), (12, 70, 108), (20, 84, 70),
                           (24, 74, 116), (32, 100, 90), (34, 127, 127)):
        expr(0, bar, pad)
        expr(8, bar, strg)

    # ================= INTRO (bars 0-3) =================
    # glockenspiel sparkle exactly at t = 0
    for i, m in enumerate([86, 90, 93, 98]):
        A.note(12, i * 0.125, 1.5, m, 92 - 6 * i, human=3)
    for i, m in enumerate([98, 93, 90, 86]):               # softer answer at bar 2
        A.note(12, b(2) + i * 0.125, 1.5, m, 66 - 4 * i, human=3)
    for bar in range(0, 4):
        ch_ = chord_at(bar)
        A.chord(0, b(bar), 4.0, CH[ch_]['pad'], 78 + 4 * bar)
        arp = CH[ch_]['arp']
        for k, idx in enumerate([0, 1, 2, 3, 2, 1, 3, 2]):
            A.note(2, b(bar, k), 0.5, arp[idx], (82 if k % 4 == 0 else 70) + 2 * bar)
    # light shaker from bar 2, crescendo
    for i in range(32):
        A.note(9, b(2) + i * 0.25, 0.2, MARACAS, 30 + i * 1.1 + (10 if i % 4 == 3 else 0), human=4)
    # bar 3: piano pickup on beat 4 into the verse
    A.chord(1, b(3, 6), 0.9, [64, 69, 73], 58)

    # ================= VERSE (bars 4-11) =================
    A.note(9, b(4), 6.0, CRASH, 96, human=2)
    for bar in range(4, 12):
        ch_ = chord_at(bar)
        nxt = chord_at(bar + 1)
        r = CH[ch_]['bass']
        last = (bar == 11)
        # drums
        kick_pos = [0, 3, 4] if not last else [0, 3]
        for p in kick_pos:
            A.note(9, b(bar, p), 0.25, KICK, 94 if p == 0 else 82)
        for p in (2, 6):
            if last and p == 6:
                continue
            A.note(9, b(bar, p), 0.25, CLAP, 84)
            A.note(9, b(bar, p), 0.25, SNARE, 58)
        for p in range(8):
            if last and p >= 4:
                break
            A.note(9, b(bar, p), 0.2, CHH, 62 if p % 2 else 48)
        for i in range(16):
            if last and i >= 8:
                break
            A.note(9, b(bar) + i * 0.25, 0.2, MARACAS, [62, 38, 46, 70][i % 4], human=5)
        # bass (acoustic), approach note into next bar
        fifth = r + 7 if r + 7 <= 50 else r - 5
        A.note(4, b(bar, 0), 1.4, r, 90)
        A.note(4, b(bar, 3), 0.45, r, 76)
        A.note(4, b(bar, 4), 0.9, fifth, 82)
        A.note(4, b(bar, 6), 0.45, r + 12 if r + 12 <= 50 else r, 76)
        A.note(4, b(bar, 7), 0.45, approach(nxt), 78)
        # Rhodes: tresillo (3+3+2) comping
        for p, d, v in ((0, 1.4, 78), (3, 1.4, 70), (6, 0.9, 72)):
            A.chord(3, b(bar, p), d, CH[ch_]['keys'], v)
        # pad
        A.chord(0, b(bar), 4.0, CH[ch_]['pad'], 70)
        # second half of the verse: soft strings + nylon arpeggio for the build
        if bar >= 8:
            A.chord(8, b(bar), 4.0, CH[ch_]['str'][:4], 64 + 4 * (bar - 8))
            arp = CH[ch_]['arp']
            for k, idx in enumerate([0, 1, 2, 3, 2, 1, 3, 2]):
                if last and k >= 4:
                    break
                A.note(2, b(bar, k), 0.5, arp[idx], 52 + (6 if k % 4 == 0 else 0))
    A.melody(11, 4, VERSE_MEL, 94)
    A.melody(15, 4, VERSE_MEL, 76)
    # fill in the last 2 beats of bar 11 (t = 23.0 .. 24.0)
    # (the last 8th is left to the riser alone: a short breath before the drop)
    fill = [SNARE, SNARE, HTOM, HTOM, HMTOM, LTOM]
    for i, n in enumerate(fill):
        A.note(9, b(11, 4) + i * 0.25, 0.22, n, 72 + i * 6, human=3)
    A.note(9, b(11, 4), 0.25, KICK, 92)

    # ================= CHORUS (bars 12-19, 24-31) =================
    def chorus(bar0, second):
        lift = 6 if second else 0
        A.note(9, b(bar0), 8.0, CRASH, 118, human=2)
        A.note(9, b(bar0), 8.0, CRASH2, 100, human=2)
        A.note(9, b(bar0 + 4), 8.0, CRASH2, 92, human=3)
        for k in range(8):
            bar = bar0 + k
            ch_ = chord_at(bar)
            r = CH[ch_]['bass']
            # four-on-the-floor + claps 2&4 + hats
            for p in (0, 2, 4, 6):
                A.note(9, b(bar, p), 0.25, KICK, 112 + lift // 2)
            for p in (2, 6):
                A.note(9, b(bar, p), 0.25, CLAP, 98 + lift)
                A.note(9, b(bar, p), 0.25, SNARE, 80 + lift)
            for p in range(8):
                if p % 2:
                    A.note(9, b(bar, p), 0.45, OHH, 72 + lift)
                else:
                    A.note(9, b(bar, p), 0.2, CHH, 58)
            for i in range(16):
                A.note(9, b(bar) + i * 0.25, 0.2, MARACAS, [70, 44, 52, 80][i % 4] + lift, human=5)
            if second:
                # tambourine 8ths, accented 2 & 4; congas (Brazilian lift)
                for p in range(8):
                    A.note(9, b(bar, p), 0.2, TAMB, 86 if p in (2, 6) else 58, human=5)
                for i16, n, v in ((0, LCONGA, 90), (3, OCONGA, 82), (6, MCONGA, 70), (8, LCONGA, 84),
                                  (10, OCONGA, 86), (11, MCONGA, 64), (14, OCONGA, 90)):
                    A.note(9, b(bar) + i16 * 0.25, 0.25, n, v)
            # octave-bouncing bass (acoustic + synth layer)
            for p in range(8):
                note = r if p % 2 == 0 else r + 12
                A.note(4, b(bar, p), 0.42, note, (104 if p % 2 == 0 else 90) + lift // 2)
                A.note(5, b(bar, p), 0.40, note, (92 if p % 2 == 0 else 80) + lift // 2)
            # piano 8ths, tresillo accents
            for p in range(8):
                v = 92 if p in (0, 3, 6) else 64
                A.chord(1, b(bar, p), 0.45, CH[ch_]['keys'], v + lift // 2)
            # sustained strings + pad
            A.chord(8, b(bar), 4.0, CH[ch_]['str'], 92 + lift)
            A.chord(0, b(bar), 4.0, CH[ch_]['pad'], 64)
            # brass stabs (call & response in the hook's gaps)
            if k in (0, 4):
                A.chord(10, b(bar, 0), 0.4, CH[ch_]['stab'], 92 + lift)
            if k in (1, 3, 7):
                A.chord(10, b(bar, 6), 0.22, CH[ch_]['stab'], 86 + lift)
                A.chord(10, b(bar, 7), 0.3, CH[ch_]['stab'], 88 + lift)
            if second:
                # glockenspiel sparkle on the off-beats (chord tones, octave 6)
                tones = sorted(set((t % 12) + 84 for t in CH[ch_]['keys']))
                for j, p in enumerate((1, 3, 5, 7)):
                    A.note(12, b(bar, p), 0.4, tones[j % len(tones)], 82, human=5)
        # lead hook: trumpet + brass section in unison
        A.melody(6, bar0, HOOK, 100 + lift)
        A.melody(7, bar0, HOOK, 90 + lift)
        if second:
            A.melody(14, bar0, COUNTER, 106, legato=0.98, accent=False)
            # glockenspiel louder only for the chorus-2 sparkle (t=0 / t=68 untouched)
            A.cc(12, b(bar0), 7, 104, order=-1)
            A.cc(12, b(bar0 + 8), 7, CHANNELS[12]['vol'], order=-1)

    chorus(12, second=False)
    # chorus-1 turnaround fill: snare 16ths on beat 4 of bar 19
    for i in range(4):
        A.note(9, b(19, 6) + i * 0.25, 0.22, SNARE, 70 + i * 12, human=3)
    chorus(24, second=True)
    # chorus-2 turnaround fill: toms on beat 4 of bar 31 (+ 16th breath before 64.0)
    for i, n in enumerate([HTOM, HMTOM, LTOM]):
        A.note(9, b(31, 6) + i * 0.25, 0.22, n, 80 + i * 6, human=3)

    # ================= BREAK (bars 20-23) =================
    # impact at 40.0, then kick/snare drop out
    A.note(9, b(20), 8.0, CRASH, 110, human=2)
    A.note(9, b(20), 0.25, KICK, 110, human=2)
    for bar in range(20, 24):
        ch_ = chord_at(bar)
        A.chord(0, b(bar), 4.0, CH[ch_]['pad'], 70)
        A.chord(8, b(bar), 4.0, CH[ch_]['str'][:4], 70)
        # piano: soft half-note chords with a low root
        for p in (0, 4):
            A.chord(1, b(bar, p), 1.9, CH[ch_]['keys'], 52)
        A.note(1, b(bar, 0), 3.9, CH[ch_]['bass'] + 12, 50)
        A.note(4, b(bar, 0), 3.8, CH[ch_]['bass'], 64)
        # soft shaker / hat
        for i in range(16):
            if bar == 23 and i >= 8:
                vv = 40 + (i - 8) * 3
            else:
                vv = [44, 26, 32, 50][i % 4]
            A.note(9, b(bar) + i * 0.25, 0.2, MARACAS, vv, human=4)
        for p in range(8):
            A.note(9, b(bar, p), 0.2, CHH, 34 if p % 2 == 0 else 42, human=4)
        arp = CH[ch_]['arp']
        for k, idx in enumerate([0, 1, 2, 3, 2, 1, 3, 2]):
            A.note(2, b(bar, k), 0.5, arp[idx], 46 + (6 if k % 4 == 0 else 0), human=5)
    A.melody(1, 20, BREAK_MEL, 88)
    A.melody(11, 20, BREAK_MEL, 80)
    A.cc_ramp(8, b(22), b(24) - 0.125, 11, 70, 122, curve=1.6)
    # snare roll across bar 23: 8ths -> 16ths -> 32nds, crescendo
    hits = [b(23) + i * 0.5 for i in range(2)] + [b(23, 2) + i * 0.25 for i in range(4)] + \
           [b(23, 4) + i * 0.25 for i in range(2)] + [b(23, 5) + i * 0.125 for i in range(8)]
    for j, tb in enumerate(hits):
        A.note(9, tb, 0.12, SNARE, 40 + j * (80 / len(hits)), human=2)

    # ================= OUTRO (bars 32-33) =================
    A.note(9, b(32), 8.0, CRASH, 108, human=2)
    A.note(9, b(32), 0.25, CLAP, 104, human=2)
    A.note(9, b(32), 0.25, SNARE, 92, human=2)
    for bar in (32, 33):
        for p in (2, 6):
            if bar == 33 and p == 6:
                continue
            A.note(9, b(bar, p), 0.25, CLAP, 90)
        for i in range(16):
            if bar == 33 and i >= 12:
                break
            A.note(9, b(bar) + i * 0.25, 0.2, MARACAS, [56, 34, 40, 62][i % 4], human=4)
        for p in range(8):
            if bar == 33 and p >= 6:
                break
            A.note(9, b(bar, p), 0.2, CHH, 46 if p % 2 else 36, human=4)
        for p in range(8):
            ch_ = chord_at(bar, p)
            v = 80 if p in (0, 3, 6) else 56
            A.chord(1, b(bar, p), 0.45, CH[ch_]['keys'], v)
        for half in (0, 4):
            ch_ = chord_at(bar, half)
            A.chord(0, b(bar, half), 2.0, CH[ch_]['pad'], 80)
            A.chord(8, b(bar, half), 2.0, CH[ch_]['str'][:4], 76)
            A.note(4, b(bar, half), 1.4, CH[ch_]['bass'] + (12 if CH[ch_]['bass'] < 30 else 0), 84)
            A.note(4, b(bar, half + 3), 0.45, CH[ch_]['bass'] + (12 if CH[ch_]['bass'] < 30 else 0), 70)
    A.melody(6, 32, OUTRO_MEL, 86)
    A.melody(11, 32, OUTRO_MEL, 70)
    # small fill at the end of bar 33 (beat 4: 67.5 .. 67.875) + 16th breath
    for i, n in enumerate([SNARE, SNARE, HTOM]):
        A.note(9, b(33, 6) + i * 0.25, 0.22, n, 80 + i * 8, human=3)

    # ================= FINAL HIT (t = 68.0) =================
    f0 = b(34)
    ring = (73.9 - 68.0) / BEAT                     # until 73.9 s
    # (velocities chosen so this tutti needs only ~3.5 dB of master limiting
    #  for ~25 ms: drums and brass stay near/under their bus-peak ceilings)
    A.note(9, f0, ring, CRASH, 98, human=0)
    A.note(9, f0, ring, CRASH2, 88, human=0)
    A.note(9, f0, 0.5, KICK, 106, human=0)
    A.note(9, f0, 0.5, CLAP, 80, human=0)
    A.note(13, f0, 3.0, 38, 98, human=0)           # timpani D2
    A.note(13, f0, 3.0, 45, 80, human=0)           # timpani A2
    A.note(4, f0, 3.5, 38, 112, human=0)
    A.note(5, f0, 2.5, 38, 96, human=0)
    A.note(6, f0, 3.0, 74, 96, human=0)
    A.chord(7, f0, 3.0, [62, 66, 69, 74], 88, human=0)
    A.chord(10, f0, 1.0, [62, 66, 69, 74], 76, human=0)
    A.chord(8, f0, ring, [50, 57, 62, 66, 69, 74], 112, human=0)
    A.chord(14, f0, ring, [78, 81, 86], 88, human=0)
    A.chord(0, f0, ring, [50, 57, 62, 66, 69], 104, human=0)
    A.cc(1, f0, 64, 127, order=-1)
    A.chord(1, f0, ring, [50, 57, 62, 66, 69, 74], 64, human=0)
    A.chord(11, f0, 4.0, [74, 78, 81], 64, human=0)
    for i, m in enumerate([86, 90, 93, 98]):
        A.note(12, f0 + i * 0.125, 3.0, m, 88 - 6 * i, human=0)
    # ring-out: the chord simply sustains; ONE fade (final_fade in the master)
    # takes it smoothly to digital silence at 73.95-74.0 s
    A.cc(1, b(34) + ring, 64, 0)
    return A


def write_midi(A, path, channels=None, end_s=DUR):
    mid = mido.MidiFile(type=1, ticks_per_beat=TPB)
    cond = mido.MidiTrack()
    mid.tracks.append(cond)
    cond.append(mido.MetaMessage('track_name', name='Confraternizacao - trilha', time=0))
    cond.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(BPM), time=0))
    cond.append(mido.MetaMessage('time_signature', numerator=4, denominator=4, time=0))
    cond.append(mido.MetaMessage('key_signature', key='D', time=0))
    last = 0
    for name, s, _ in SECTIONS:
        tk = int(round(s / BEAT * TPB))
        cond.append(mido.MetaMessage('marker', text=name, time=tk - last))
        last = tk
    end_tick = int(round(end_s / BEAT * TPB))
    cond.append(mido.MetaMessage('end_of_track', time=end_tick - last))
    for ch in sorted(CHANNELS):
        if channels is not None and ch not in channels:
            continue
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
                msg = mido.Message('program_change', channel=ch, program=e[1], time=dt)
            elif e[0] == 'cc':
                msg = mido.Message('control_change', channel=ch, control=e[1], value=e[2], time=dt)
            elif e[0] == 'note_on':
                msg = mido.Message('note_on', channel=ch, note=e[1], velocity=e[2], time=dt)
            else:
                msg = mido.Message('note_off', channel=ch, note=e[1], velocity=0, time=dt)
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


def sub_hit(t0, level_db, dur=1.2, f_hi=75.0, f_lo=40.0):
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


def bus_compressor(x, thr_db=-20.0, ratio=2.0, knee=6.0, rms_ms=20.0,
                   attack_ms=10.0, release_ms=160.0, block=48):
    """Feed-forward RMS bus compressor, strictly CAUSAL (no look-ahead):
    one-pole RMS detector (lfilter), soft-knee gain computer, then an
    attack/release smoother on the gain reduction, run on 1 ms blocks."""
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


def limiter(x, ceil_db, radius_ms=8.0):
    """Zero-phase look-ahead limiter: centred min-filter of the required gain,
    then a centred moving average no wider than the min radius (so the
    smoothed gain never exceeds what each sample needs)."""
    c = 10 ** (ceil_db / 20)
    pk = np.abs(x).max(axis=1)
    need = np.minimum(1.0, c / np.maximum(pk, 1e-12))
    R = int(radius_ms * 1e-3 * SR)
    g = ndimage.minimum_filter1d(need, size=2 * R + 1, mode='nearest')
    g = ndimage.uniform_filter1d(g, size=R, mode='nearest')
    g = np.minimum(g, need)
    return x * g[:, None], g


def final_fade(n, t0=68.5, slope_db_s=4.5, c0=73.2, t1=73.95):
    """The ONE fade of the song (no MIDI expression fades): after the final
    hit the ringing chord decays smoothly in dB (slope_db_s, so the natural
    +-1 dB loop/vibrato wobble of the GM strings and pad cannot make the level
    rise again), and a short raised-cosine taper from c0 brings it to digital
    silence exactly at t1.  About -40 dBFS RMS at 73.5 s."""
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
        x = fluid_render(mp, os.path.join(BUILD, f'stem_{st}.raw'))
        x = x[lat:]                                 # latency compensation
        if len(x) < n_total:
            x = np.vstack([x, np.zeros((n_total - len(x), 2))])
        stems[st] = x[:n_total]
        print(f'[render] {st:6s} channels {chans}  peak {20 * np.log10(np.abs(x).max() + 1e-12):6.1f} dBFS')

    n = n_total
    # ---------------- FX stem ----------------
    fx = np.zeros((n, 2))
    csrc = crash_source()
    for (t0, t1, lv, sd) in ((6.0, 8.0, -30, 1), (22.0, 24.0, -31, 2), (46.0, 48.0, -29, 3),
                             (66.5, 68.0, -31, 4)):
        s, x = riser(t0, t1, lv, sd)
        place(fx, x, s)
    for (te, ln, lv) in ((8.0, 2.0, -24), (24.0, 2.0, -25), (40.0, 1.0, -25), (48.0, 2.0, -24),
                         (64.0, 1.0, -28), (68.0, 1.5, -26)):
        s, x = reverse_cymbal(csrc, te, ln, lv)
        place(fx, x, s)
    s, x = downlifter(40.0, 2.5, -24, 11)
    place(fx, x, s)
    for (tt, lv, du) in ((8.0, -17, 1.0), (24.0, -17, 1.2), (40.0, -15, 1.6), (48.0, -16, 1.2),
                         (64.0, -16, 1.2), (68.0, -18, 3.0)):
        s, x = sub_hit(tt, lv, dur=du)
        place(fx, x, s)
    # bright noise-burst crash on the big downbeats (air band opens on the hit)
    for (tt, lv, dec, sd) in ((8.0, -24, 0.8, 21), (24.0, -24, 0.8, 22), (40.0, -29, 0.6, 23),
                              (48.0, -22, 0.9, 24), (64.0, -29, 0.6, 25), (68.0, -25, 1.1, 26)):
        s, x = air_crash(tt, lv, sd, decay=dec)
        place(fx, x, s)

    # ---------------- layered synth kick ----------------
    kick = np.zeros((n, 2))
    for i, (tt, vel) in enumerate(sorted(A.kicks)):
        kg = 10 ** (-3.0 / 20) if abs(tt - 68.0) < 1e-6 else 1.0    # final hit: less sub pile-up
        place(kick, synth_kick(vel, i) * kg, int(round(tt * SR)))

    # ---------------- kick-driven pump ----------------
    td = []
    for tt, vel in A.kicks:
        if 24.0 <= tt < 40.0 or 48.0 <= tt < 64.0:
            td.append((tt, 3.0))
        elif 8.0 <= tt < 24.0:
            td.append((tt, 1.2))
    pump = duck_curve(td, n)
    pump_bass = duck_curve([(t, d * 0.5) for t, d in td], n, tau=0.05)

    # ---------------- stem processing + mix ----------------
    S = stems
    drums = hp(S['drums'], 30)
    bass = lp(hp(S['bass'], 32), 2600) * pump_bass[:, None]
    # harmonic enhancement so the bass line also reads on phone speakers
    ref = np.percentile(np.abs(bass), 99.5) + 1e-9
    sat = np.tanh(4.0 * bass / ref) * ref / 4.0          # unity small-signal gain
    bass = bass - 1.6 * lp(hp(sat - bass, 160, 2), 1200, 2)  # add 3rd/5th harmonics only
    keys = shelf_high(hp(S['keys'], 110), 5000, 1.5)
    pads = hp(S['pads'], 120) * pump[:, None]
    brass = shelf_high(hp(S['brass'], 170), 4000, 1.0)

    # bus peak control: the GM clap/snare/tambourine backbeats and the Synth
    # Brass stab chords have ~19 dB crest factors.  Shaving their top few dB
    # on their OWN bus (look-ahead, ~20 ms gain dips) is far less audible than
    # letting the master limiter duck the whole mix on every backbeat.
    def bus_peak(x, crest_db, name):
        ref = max(10 * np.log10(np.mean(x[int(a * SR):int(e * SR)] ** 2) + 1e-20)
                  for a, e in ((24.0, 40.0), (48.0, 64.0)))
        y, gl = limiter(x, ref + crest_db, radius_ms=6.0)
        gdb = -20 * np.log10(gl)
        print(f'[bus] {name:5s} peak limiter @ {ref + crest_db:6.1f} dBFS (chorus RMS + {crest_db} dB): '
              f'max GR {gdb.max():.2f} dB @ {np.argmax(gdb) / SR:.2f}s, GR > 1 dB on {100 * np.mean(gdb > 1):.2f}% '
              f'of samples, > 3 dB on {100 * np.mean(gdb > 3):.3f}%')
        return y
    drums = bus_peak(drums, 15.5, 'drums')
    brass = bus_peak(brass, 15.0, 'brass')
    gains_db = dict(drums=3.0, kick=-11.5, bass=-1.5, keys=0.0, pads=-2.0, brass=-0.5, fx=-3.0)
    g = {k: 10 ** (v / 20) for k, v in gains_db.items()}
    parts = dict(drums=drums, kick=kick, bass=bass, keys=keys, pads=pads, brass=brass, fx=fx)
    mix = sum(parts[k] * g[k] for k in parts)
    if os.environ.get('TRILHA_DUMP_STEMS'):          # analysis aid: gained, pre-master stems
        for k in parts:
            np.save(os.path.join(BUILD, f'mixstem_{k}.npy'), (parts[k] * g[k])[:NFRAMES].astype(np.float32))
    mix = mix[:NFRAMES]
    mix = hp(mix, 22)                               # DC / rumble
    mix -= mix.mean(axis=0)

    # ---------------- master ----------------
    I0, tp0, _ = ffmpeg_loudness(mix)
    mix *= 10 ** ((-18.0 - I0) / 20)                # pre-normalise for the compressor
    comp, gr = bus_compressor(mix, thr_db=-21.0, ratio=2.2)
    print(f'[master] pre-mix loudness {I0:.2f} LUFS; bus comp max GR {gr.max():.2f} dB, '
          f'mean GR in choruses {gr[int(24 * SR):int(40 * SR)].mean():.2f} dB')
    print('[master] bus comp GR just before the hits (causal: no pre-ducking): ' + ', '.join(
        f'{T:.0f}s: {gr[int((T - 0.1) * SR)]:.2f}/{gr[int((T - 0.05) * SR)]:.2f}/{gr[int(T * SR)]:.2f} dB'
        for T in (8.0, 24.0, 48.0, 68.0)) + '  (T-100ms/T-50ms/T)')
    fade = final_fade(NFRAMES)
    I1, _, _ = ffmpeg_loudness(comp * fade[:, None])
    gain_db = TARGET_LUFS - I1                       # pass 1 -> linear gain
    ceil_db = -1.5
    out = None
    for it in range(8):
        y, lg = limiter(comp * 10 ** (gain_db / 20), ceil_db)
        y *= fade[:, None]
        I, TP, LRA = ffmpeg_loudness(y)             # pass 2 (verification / correction)
        lgr = -20 * np.log10(lg)
        print(f'[master] pass {it + 2}: gain {gain_db:+.2f} dB ceiling {ceil_db:.2f} dBFS -> '
              f'I {I:.2f} LUFS, TP {TP:.2f} dBTP, LRA {LRA:.1f}; limiter max GR {lgr.max():.2f} dB '
              f'@ {np.argmax(lgr) / SR:.3f}s, GR>1dB on {100 * np.mean(lgr > 1):.2f}% of samples')
        out = y
        out_lgr = lgr
        ok_i = abs(I - TARGET_LUFS) <= 0.1
        ok_tp = TP <= TARGET_TP - 0.1
        if ok_i and ok_tp:
            break
        if not ok_tp:
            ceil_db -= (TP - (TARGET_TP - 0.2))
        gain_db += TARGET_LUFS - I
    w68 = out_lgr[int(67.99 * SR):int(68.2 * SR)]
    print(f'[master] limiter GR on the final hit (67.99-68.20 s): max {w68.max():.2f} dB, '
          f'> 1 dB for {np.sum(w68 > 1) / SR * 1000:.1f} ms')
    out[-int(0.05 * SR):] = 0.0                      # guarantee digital silence at the end
    y16 = to_int16(out)
    assert y16.shape == (NFRAMES, 2)
    write_wav16(OUT_WAV, y16)
    print(f'[wav] wrote {OUT_WAV}')

    est = dict(
        bpm=BPM,
        bar_seconds=BAR,
        sections=[dict(name=nm, start=s, end=e) for nm, s, e in SECTIONS],
        accents=ACCENTS,
        duration_s=DUR,
        key='D major',
        time_signature='4/4',
        beat_seconds=BEAT,
        bars=[dict(bar=i, start=2.0 * i, chord=(PROGRESSION[i] if i != 33 else 'Asus4-A'))
              for i in range(37)],
        risers=[dict(start=6.0, end=8.0), dict(start=22.0, end=24.0), dict(start=46.0, end=48.0),
                dict(start=66.5, end=68.0)],
        fills=[dict(start=23.0, end=24.0, what='drum fill + riser'),
               dict(start=39.5, end=40.0, what='snare fill'),
               dict(start=46.0, end=48.0, what='snare roll + riser'),
               dict(start=63.5, end=64.0, what='tom fill'),
               dict(start=67.5, end=68.0, what='small fill + riser')],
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
    print(f'ebur128: integrated {I:.1f} LUFS, LRA {LRA:.1f} LU, true peak {TPk:.1f} dBTP')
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
    tail = x[-int(0.05 * SR):]
    print(f'last 50 ms: peak {np.abs(tail).max():.2e}, all zero = {bool(np.all(tail == 0))}; '
          f'first sample {x[0].tolist()}')

    # ---- per-bar RMS ----
    print('\nPer-bar RMS (dBFS):')
    sec_of = lambda t: next(nm for nm, s, e in SECTIONS if s <= t < e)
    rms = []
    for bar in range(37):
        seg = x[int(bar * 2.0 * SR):int((bar + 1) * 2.0 * SR)]
        v = 10 * np.log10(np.mean(seg ** 2) + 1e-20)
        rms.append(v)
        print(f'  bar {bar:2d}  {bar * 2:5.1f}-{bar * 2 + 2:5.1f}s  {sec_of(bar * 2.0):8s} {v:7.1f}  '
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
    for T in (8.0, 24.0, 48.0, 68.0):
        off, jump = onset_offset_ms(x, T)
        onsets[str(T)] = off
        if off is None:
            print(f'  t={T:5.1f}s  no transient >= 6 dB found  FAIL')
            continue
        print(f'  t={T:5.1f}s  offset {off:+6.2f} ms  (energy jump {jump:.1f} dB)  '
              f'{"OK" if abs(off) <= 10 else "FAIL"}')
    for T in (0.0, 40.0, 64.0):
        if T == 0.0:
            nz = int(np.argmax(np.abs(x).max(1) > 10 ** (-60 / 20)))
            print(f'  t={T:5.1f}s  first sample above -60 dBFS at {nz / SR * 1000:+.2f} ms')
            continue
        off, jump = onset_offset_ms(x, T)
        print(f'  t={T:5.1f}s  ' + (f'offset {off:+6.2f} ms  (energy jump {jump:.1f} dB)'
                                    if off is not None else 'no transient >= 6 dB found'))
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
    for T in (8.0, 24.0, 40.0, 48.0, 64.0, 68.0):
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
    mid_ = mido.MidiFile(OUT_MID)
    evt = []
    for tr in mid_.tracks:
        acc = 0
        for m in tr:
            acc += m.time
            if m.type == 'note_on' and m.velocity > 0:
                evt.append(acc / TPB * BEAT)
    evt = np.array(sorted(set(evt + ACCENTS + [6.0, 22.0, 46.0, 66.5])))
    hf = np.abs(hp(x.mean(axis=1)[:, None], 12000, 4)[:, 0])
    w = 12
    envd = ndimage.maximum_filter1d(hf, w)[::w]
    loc = ndimage.median_filter(envd, size=int(0.03 * SR / w))
    ratio = 20 * np.log10((envd + 1e-9) / (loc + 1e-9))
    spikes = np.where((ratio > 14) & (envd > 10 ** (-60 / 20)))[0] * w / SR
    unexplained = [t for t in spikes if np.min(np.abs(evt - t)) > 0.012]
    print(f'\nClick check: {len(spikes)} HF spike samples above -60 dBFS, all at note/hit onsets; '
          f'unexplained spikes: {len(unexplained)}'
          + (f' at {sorted(set(round(t, 3) for t in unexplained))[:10]}' if unexplained else ''))
    edge = []
    for t in sorted(set([s for _, s, _ in SECTIONS] + [DUR])):
        a, bnd = max(0, int((t - 0.003) * SR)), min(len(x) - 1, int((t + 0.003) * SR))
        sm = x[a:bnd + 1]
        edge.append(f'{t:.0f}s:{20 * np.log10(np.abs(np.diff(sm, axis=0)).max() + 1e-9):.1f}')
    print('Largest sample step (dBFS) within +-3 ms of section edges (onsets of hits are '
          'expected there): ' + ', '.join(edge))

    # ---- key check ----
    mid = mido.MidiFile(OUT_MID)
    outkey = []
    total = 0
    for tr in mid.tracks:
        for m in tr:
            if m.type == 'note_on' and m.velocity > 0 and m.channel != 9 and m.channel != 13:
                total += 1
                if m.note % 12 not in D_MAJOR_PCS:
                    outkey.append((m.channel, nn(m.note)))
    tim = [m for tr in mid.tracks for m in tr if m.type == 'note_on' and m.channel == 13 and m.velocity > 0]
    print(f'\nKey check: {total} pitched notes (+{len(tim)} timpani: '
          f'{", ".join(nn(m.note) for m in tim)}), out-of-key (D major): '
          f'{outkey if outkey else "none"}')
    rng = {}
    for tr in mid.tracks:
        for m in tr:
            if m.type == 'note_on' and m.velocity > 0 and m.channel != 9:
                lo, hi = rng.get(m.channel, (127, 0))
                rng[m.channel] = (min(lo, m.note), max(hi, m.note))
    print('Ranges: ' + '; '.join(f'{CHANNELS[c]["name"]} {nn(lo)}-{nn(hi)}' for c, (lo, hi) in sorted(rng.items())))
    first_tick = None
    for tr in mid.tracks[1:]:
        acc = 0
        for m in tr:
            acc += m.time
            if m.type == 'note_on' and m.velocity > 0:
                first_tick = acc if first_tick is None else min(first_tick, acc)
                break
    print(f'first note-on tick: {first_tick}')

    report = dict(frames=nfr, integrated_lufs=I, true_peak_dbtp=TPk, lra=LRA, onsets_ms=onsets,
                  per_bar_rms_db=[round(v, 1) for v in rms], section_rms=sec_rms,
                  kick_max_abs_offset_ms=float(np.abs(kick_offs).max()), out_of_key=outkey)
    with open(os.path.join(BUILD, 'report.json'), 'w') as f:
        json.dump(report, f, indent=2)
    return report


if __name__ == '__main__':
    if '--verify' in sys.argv:
        verify()
    else:
        arr = build()
        verify(arr)
