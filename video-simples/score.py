"""Trilha original (numpy/scipy) do vídeo "Simples Nacional 2027": 100 BPM, groove leve e limpo,
sincronizada com tl.py. Usa os instrumentos sintetizados de ../video-receita/music.py."""
import os
import sys

import numpy as np

import tl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "video-receita"))
import music as M  # noqa: E402
from music import SR, hz, tt, lp, hp, bp  # noqa: E402

N = int(tl.DUR * SR)
RNG = np.random.default_rng(30)


def stereo():
    return np.zeros((2, N))


def add(buf, x, t0, gain=1.0, pan=0.0):
    i0 = int(round(t0 * SR))
    if x.ndim == 1:
        lg, rg = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        x = np.vstack([x * lg * np.sqrt(2), x * rg * np.sqrt(2)])
    n = min(x.shape[1], N - i0)
    if n > 0:
        buf[:, i0:i0 + n] += gain * x[:, :n]


def chord(t):
    return M.CHORDS[int(t // tl.BAR) % 4]


def pad():
    out = stereo()
    seg = int((tl.BAR + 0.5) * SR)
    env = np.ones(seg)
    env[:int(0.2 * SR)] = np.linspace(0, 1, int(0.2 * SR))
    env[-int(0.6 * SR):] = np.linspace(1, 0, int(0.6 * SR)) ** 2
    for b in range(int(tl.DUR // tl.BAR)):
        _, notes, _ = M.CHORDS[b % 4]
        lr = []
        for ch in range(2):
            x = np.zeros(seg)
            for m in notes:
                for c in (-9, 4, 10):
                    x += M.saw(hz(m) * 2 ** ((c + (3 if ch else -3)) / 1200), seg, RNG.random())
            lr.append(x)
        add(out, np.vstack(lr) * env / (len(notes) * 3), b * tl.BAR - 0.1 if b else 0)
    return lp(out, 2200, 2)


def pop():
    n = int(0.12 * SR)
    t = tt(n)
    f = 900 * np.exp(-t / 0.03) + 500
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035) + bp(RNG.standard_normal(n), 2000, 6000) * np.exp(-t / 0.006) * 0.3


def ding():
    n = int(0.7 * SR)
    t = tt(n)
    return (np.sin(2 * np.pi * 1760 * t) + 0.6 * np.sin(2 * np.pi * 2637 * t) + 0.25 * np.sin(2 * np.pi * 3520 * t)) * np.exp(-t / 0.18) * 0.6


def stamp():
    n = int(0.3 * SR)
    t = tt(n)
    thud = np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t / 0.04) + 60) / SR) * np.exp(-t / 0.06)
    click = bp(RNG.standard_normal(n), 1500, 5000) * np.exp(-t / 0.008) * 0.6
    return np.tanh(1.5 * (thud + click))


def tick():
    n = int(0.03 * SR)
    return bp(RNG.standard_normal(n), 3000, 7000) * np.exp(-tt(n) / 0.004)


def tap():
    n = int(0.06 * SR)
    t = tt(n)
    return lp(RNG.standard_normal(n), 2500) * np.exp(-t / 0.008) + np.sin(2 * np.pi * 300 * t) * np.exp(-t / 0.015) * 0.6


def swish():
    x = M.whoosh(0.22)
    return x * np.hanning(len(x)) ** 0.5


def burst():
    out = np.zeros(int(0.5 * SR))
    for i in range(7):
        p = pop() * (0.5 + 0.08 * i)
        i0 = int((0.03 * i + 0.004 * (i % 3)) * SR)
        out[i0:i0 + len(p)] += p[: len(out) - i0]
    return out * 0.6


def boing():
    n = int(0.35 * SR)
    t = tt(n)
    f = 260 + 380 * (t / t[-1]) + 30 * np.sin(2 * np.pi * 18 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.14)


def shine():
    n = int(0.6 * SR)
    t = tt(n)
    x = np.zeros(n)
    for i, f in enumerate((3136, 3951, 4699, 5274, 6272)):
        i0 = int(i * 0.07 * SR)
        x[i0:] += np.sin(2 * np.pi * f * t[: n - i0]) * np.exp(-t[: n - i0] / 0.09)
    return x * 0.35


def glass():
    """'Tink' de vidro: dois parciais agudos, curtos, com leve batimento."""
    n = int(0.35 * SR)
    t = tt(n)
    x = (np.sin(2 * np.pi * 2349 * t) + 0.7 * np.sin(2 * np.pi * 3520 * t + 0.4) + 0.35 * np.sin(2 * np.pi * 5274 * t)) * np.exp(-t / 0.07)
    p = pop()
    x[:len(p)] += p * 0.5
    return x * 0.5


def count():
    out = np.zeros(int(0.6 * SR))
    for i in range(8):
        x = tick()
        i0 = int(i * 0.07 * SR)
        out[i0:i0 + len(x)] += x * (0.6 + 0.05 * i)
    return out


def notif():
    n = int(0.5 * SR)
    t = tt(n)
    a = np.sin(2 * np.pi * 1318.5 * t) * np.exp(-t / 0.09)
    b = np.zeros(n)
    i0 = int(0.12 * SR)
    b[i0:] = np.sin(2 * np.pi * 1760 * t[: n - i0]) * np.exp(-t[: n - i0] / 0.14)
    return (a + b) * 0.5


def blob():
    n = int(0.4 * SR)
    t = tt(n)
    f = 180 + 520 * (1 - np.exp(-t / 0.05))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.09) * 0.8


def master(mix, target=-14.0):
    """HPF 28 Hz, saturação suave (tanh) e pico real em −2,5 dBTP (folga para o AAC)."""
    import pyloudnorm as pyln
    from scipy import signal
    meter = pyln.Meter(SR)
    x = hp(mix, 28, 2)
    x /= np.abs(x).max()
    ceiling = 10 ** (-2.5 / 20)
    tp = lambda y: np.abs(signal.resample_poly(y, 4, 1, axis=-1)).max()

    def render(drive):
        y = np.tanh(x * drive)
        return y * ceiling / tp(y) * 0.995
    lo, hi = 0.5, 8.0
    for _ in range(16):
        mid = (lo + hi) / 2
        if meter.integrated_loudness(render(mid).T) < target:
            lo = mid
        else:
            hi = mid
    y = render((lo + hi) / 2)
    print(f"master: {meter.integrated_loudness(y.T):.1f} LUFS, pico real {20 * np.log10(tp(y)):.2f} dBTP")
    return y


def main(path):
    drums, bass, syn, fx, send = stereo(), stereo(), stereo(), stereo(), stereo()
    syn += pad() * 0.35
    MARK = tl.S[7]
    RISER = (MARK - 1.2, MARK)
    end_groove = RISER[0]
    kk = M.kick()
    for b in range(int(tl.DUR / tl.BEAT)):
        t0 = b * tl.BEAT
        if t0 < end_groove or t0 >= MARK:
            if t0 < tl.DUR - 1.5:
                # groove leve sob a voz: bumbo macio + chimbal no contratempo (sem palmas nem semicolcheias)
                add(drums, kk, t0, 0.5)
                add(drums, M.hat(0.045, 1.0), t0 + 0.25, 0.1, 0.25)
                if t0 >= MARK and b % 2 == 1:
                    add(drums, M.clap(), t0, 0.2)
                    add(send, M.clap(), t0, 0.1)
        # baixo no contratempo
        if t0 < end_groove and t0 >= 0.0:
            root, _, _ = chord(t0)
            add(bass, M.bass_note(hz(root + 12), 0.22), t0 + 0.25, 0.5)
    # arpejo brilhante
    for k in range(int(tl.DUR / 0.25)):
        t0 = k * 0.25
        if t0 >= tl.DUR - 1.2:
            break
        _, _, arp = chord(t0)
        step = k % 8
        x = M.pluck(hz(arp[[0, 1, 2, 3, 2, 1, 3, 2][step]]), 0.45, True) * (0.9 if step % 2 == 0 else 0.6)
        add(syn, x, t0, 0.11, -0.3 if step % 2 == 0 else 0.3)
        add(send, x, t0, 0.12)
    duck = np.ones(N)
    for b in range(int(tl.DUR / tl.BEAT)):
        i0 = int(b * tl.BEAT * SR)
        n = min(int(0.35 * SR), N - i0)
        duck[i0:i0 + n] = np.minimum(duck[i0:i0 + n], 1 - 0.7 * np.exp(-tt(n) / 0.08))
    bass *= duck
    syn *= 0.6 + 0.4 * duck
    # efeitos com causa na tela: a lista vem de gen.py (sfx.json), um evento por ação visível
    import json
    ev = json.load(open(os.path.join(HERE, "sfx.json")))
    SND = {"pop": pop, "ding": ding, "stamp": stamp, "tick": tick, "tap": tap, "swish": swish, "burst": burst,
           "boing": boing, "shine": shine, "glass": glass, "count": count, "notif": notif, "blob": blob}
    GAIN = {"pop": 0.3, "ding": 0.22, "stamp": 0.4, "tick": 0.18, "tap": 0.25, "swish": 0.22, "burst": 0.3,
            "boing": 0.22, "shine": 0.16, "whoosh": 0.2, "glass": 0.2, "count": 0.2, "notif": 0.3, "blob": 0.3}
    for n, (t, kd) in enumerate(ev):
        if kd == "whoosh":           # o sopro cresce até o corte
            x = M.whoosh(0.32)
            add(fx, x * np.hanning(len(x)) ** 0.3, t - 0.3, GAIN[kd], (-0.3, 0.3)[n % 2])
        else:
            add(fx, SND[kd](), t + 0.02, GAIN[kd], ((n * 37) % 9 - 4) / 10)
    a, b = RISER
    add(fx, M.riser(b - a), a, 0.3)
    add(fx, M.impact(), MARK + 0.033, 0.8)
    add(send, M.impact(), MARK, 0.3)
    # reverb
    n = int(2.6 * SR)
    ir = np.vstack([lp(RNG.standard_normal(n), 5500) for _ in range(2)]) * np.exp(-tt(n) * 6.91 / 2.0)
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
    from scipy import signal
    wet = np.vstack([signal.fftconvolve(send[c], ir[c])[:N] for c in range(2)])
    mus = drums + bass + syn + fx + wet * 0.45
    # locução normalizada a −16 LUFS, presença leve
    import pyloudnorm as pyln
    import wave as _w
    meter = pyln.Meter(SR)
    vo = stereo()
    # um único take contínuo (entonação natural de ponta a ponta)
    with _w.open(tl.VO_FILE) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
    x = hp(x, 85, 2)
    x = x + 0.2 * bp(x, 2500, 5000)
    x *= 10 ** ((-16.0 - meter.integrated_loudness(x)) / 20)
    for a, b, dst in tl.VO_SEGMENTS:     # um take só, com os respiros de tl.GAPS
        seg = x[int(a * SR): (int(b * SR) if b is not None else len(x))].copy()
        f = int(0.01 * SR)
        seg[:f] *= np.linspace(0, 1, f)
        seg[-f:] *= np.linspace(1, 0, f)
        add(vo, seg, tl.VO_START + dst, 1.0)
    # ducking: a música abaixa enquanto há voz (envelope suave)
    env = np.abs(vo).max(axis=0)
    win = int(0.05 * SR)
    env = np.convolve(env, np.ones(win) / win, mode="same")
    env = np.clip(env / (env.max() * 0.25 + 1e-9), 0, 1)
    rel = int(0.35 * SR)
    held = np.convolve(env, np.ones(rel) / rel, mode="full")[:len(env)]
    duck_v = np.clip(np.maximum(env, held * 1.5), 0, 1)
    mus *= 0.5 / np.abs(mus).max()
    vo *= 1.0 / np.abs(vo).max()
    mix = mus * (1 - 0.7 * duck_v) + vo * 0.95
    g = np.ones(N)
    i0 = int((tl.DUR - 1.2) * SR)
    g[i0:] = np.cos(np.linspace(0, np.pi / 2, N - i0)) ** 1.5
    mix *= g
    y = master(mix)
    M.write_wav(path, y)
    print("trilha:", path)


if __name__ == "__main__":
    main(os.path.join(HERE, "assets", "music.wav"))
