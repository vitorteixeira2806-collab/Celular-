"""Trilha original sintetizada (numpy/scipy), 44,1 kHz estéreo, 120 BPM, Lá menor.
Acordes (1 por compasso): Am7 – Fmaj7 – C – G. Sincronizada com timeline.py.
"""
import os
import subprocess
import wave

import numpy as np
from scipy import signal

import timeline as T

SR = 44100
N = int(T.DUR * SR)
RNG = np.random.default_rng(120)

CHORDS = [  # (baixo, notas do pad, notas do arpejo)
    (33, [57, 60, 64, 67], [69, 72, 76, 79]),   # Am7
    (29, [53, 57, 60, 64], [65, 69, 72, 76]),   # Fmaj7
    (36, [48, 60, 64, 67], [67, 72, 76, 79]),   # C
    (31, [55, 59, 62, 67], [67, 71, 74, 79]),   # G
]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tt(n):
    return np.arange(n) / SR


def stereo():
    return np.zeros((2, N), np.float64)


def add(buf, x, t0, gain=1.0, pan=0.0):
    """Soma o sinal mono/estéreo x em buf a partir de t0 (pan -1..1)."""
    i0 = int(round(t0 * SR))
    if i0 >= N:
        return
    if x.ndim == 1:
        lg, rg = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        x = np.vstack([x * lg * np.sqrt(2), x * rg * np.sqrt(2)])
    n = min(x.shape[1], N - i0)
    if i0 < 0:
        x = x[:, -i0:]
        n = min(x.shape[1], N)
        i0 = 0
    buf[:, i0:i0 + n] += gain * x[:, :n]


def lp(x, fc, order=2):
    sos = signal.butter(order, fc, "low", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=-1)


def hp(x, fc, order=2):
    sos = signal.butter(order, fc, "high", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=-1)


def bp(x, f1, f2, order=2):
    sos = signal.butter(order, [f1, f2], "band", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=-1)


def sweep_filter(x, kind, f_start, f_end, block=512):
    """Filtro com corte variando exponencialmente ao longo do sinal."""
    out = np.zeros_like(x)
    zi = None
    nb = int(np.ceil(len(x) / block))
    for b in range(nb):
        frac = b / max(nb - 1, 1)
        fc = f_start * (f_end / f_start) ** frac
        if kind == "band":
            sos = signal.butter(2, [fc * 0.6, min(fc * 1.6, SR / 2 - 100)], "band", fs=SR, output="sos")
        else:
            sos = signal.butter(2, fc, kind, fs=SR, output="sos")
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        seg = x[b * block:(b + 1) * block]
        out[b * block:(b + 1) * block], zi = signal.sosfilt(sos, seg, zi=zi)
    return out


def in_break(t):
    return T.BREAK[0] <= t < T.BREAK[1]


def chord_at(t):
    return CHORDS[int(t // T.BAR) % 4]


# ------------------------------------------------------------------ instrumentos
def saw(f, n, phase=0.0):
    ph = (phase + f * tt(n)) % 1.0
    return 2 * ph - 1


def pad_layer(cutoff):
    """Pad de saws desafinadas, um acorde por compasso, com crossfade."""
    out = stereo()
    bars = int(T.DUR // T.BAR)
    seg = int((T.BAR + 0.5) * SR)
    env = np.ones(seg)
    a, r = int(0.2 * SR), int(0.6 * SR)
    env[:a] = np.linspace(0, 1, a) ** 1.5
    env[-r:] = np.linspace(1, 0, r) ** 2
    for b in range(bars):
        _, notes, _ = CHORDS[b % 4]
        lr = []
        for ch in range(2):
            x = np.zeros(seg)
            for m in notes:
                for c in (-9, -3, 4, 10):
                    det = c + (3 if ch else -3)
                    x += saw(hz(m) * 2 ** (det / 1200), seg, RNG.random())
            lr.append(x)
        x = np.vstack(lr) * env / (len(notes) * 4)
        add(out, x, b * T.BAR - 0.1 if b else 0)
    return lp(out, cutoff, 2)


def pluck(f, dur, bright):
    n = int(dur * SR)
    t = tt(n)
    x = np.zeros(n)
    kmax = 14 if bright else 4
    for k in range(1, kmax + 1):
        if f * k > 12000:
            break
        decay = 5 + k * (2.2 if bright else 7)
        x += np.sin(2 * np.pi * f * k * t + RNG.random()) * np.exp(-t * decay) / k
    att = np.minimum(t / 0.003, 1)
    return x * att


def kick():
    n = int(0.5 * SR)
    t = tt(n)
    f = 46 + (156 - 46) * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.30)
    click = hp(RNG.standard_normal(n), 2500) * np.exp(-t / 0.004) * 0.25
    return np.tanh(1.6 * (body + click))


def hat(dur=0.05, vel=1.0):
    n = int(0.12 * SR)
    t = tt(n)
    x = hp(RNG.standard_normal(n), 7500, 4) * np.exp(-t / dur)
    return x * vel


def clap():
    n = int(0.4 * SR)
    t = tt(n)
    noise = bp(RNG.standard_normal(n), 900, 2600)
    env = np.zeros(n)
    for k, d in enumerate((0, 0.009, 0.018)):
        i = int(d * SR)
        env[i:] += np.exp(-(t[: n - i]) / (0.006 if k < 2 else 0.13))
    return noise * env


def bass_note(f, dur):
    n = int(dur * SR)
    t = tt(n)
    x = saw(f, n) * 0.6 + np.sin(2 * np.pi * f * t) * 0.9
    x = lp(x, 520)
    env = np.minimum(t / 0.005, 1) * np.exp(-t / 0.35)
    env[-int(0.02 * SR):] *= np.linspace(1, 0, int(0.02 * SR))
    return x * env


def impact():
    n = int(2.2 * SR)
    t = tt(n)
    f = 38 + 30 * np.exp(-t / 0.15)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.7)
    hit = lp(RNG.standard_normal(n), 1800) * np.exp(-t / 0.12) * 0.6
    return np.tanh(1.4 * (boom + hit))


def riser(dur):
    n = int(dur * SR)
    t = tt(n)
    x = sweep_filter(RNG.standard_normal(n), "band", 350, 7000)
    env = (t / dur) ** 2.2
    return x * env


def whoosh(dur=0.55):
    n = int((dur + 0.08) * SR)
    t = tt(n)
    x = sweep_filter(RNG.standard_normal(n), "band", 300, 3600)
    env = np.where(t < dur, (t / dur) ** 2.5, np.exp(-(t - dur) / 0.02))
    return x * env


def key_click():
    n = int(0.012 * SR)
    t = tt(n)
    x = bp(RNG.standard_normal(n), 2200, 6500) * np.exp(-t / 0.0022)
    x += np.sin(2 * np.pi * 1900 * t) * np.exp(-t / 0.002) * 0.4
    return x


def ding():
    n = int(2.0 * SR)
    t = tt(n)
    f = 1760.0  # Lá 6
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.9)
         + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.25)
         + 0.12 * np.sin(2 * np.pi * f * 5.40 * t) * np.exp(-t / 0.08)
         + 0.25 * np.sin(2 * np.pi * f * 1.5 * t) * np.exp(-t / 0.6))
    return x * np.minimum(t / 0.002, 1)


def reverb(x, rt=2.0):
    n = int(rt * 1.3 * SR)
    t = tt(n)
    ir = np.vstack([lp(RNG.standard_normal(n), 6000) for _ in range(2)])
    ir *= np.exp(-t * 6.91 / rt)
    pre = int(0.02 * SR)
    ir = np.concatenate([np.zeros((2, pre)), ir], axis=1)
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
    y = np.vstack([signal.fftconvolve(x[c], ir[c])[:N] for c in range(2)])
    return y


# ------------------------------------------------------------------ arranjo
def compose():
    t_all = tt(N)
    kick_times = [b * T.BEAT for b in range(int(T.DUR / T.BEAT))
                  if b * T.BEAT >= T.INTRO_END and not in_break(b * T.BEAT) and b * T.BEAT < 35.5]

    drums, bassb, music_b, fx, send = stereo(), stereo(), stereo(), stereo(), stereo()

    # pad: filtro fechado na intro/groove, aberto na quebra
    closed, opened = pad_layer(1100), pad_layer(3800)
    w = np.clip((t_all - 21.6) / 0.6, 0, 1) * np.clip((26.2 - t_all) / 0.3, 0, 1)
    pad = closed * (1 - w) + opened * w
    pad_gain = np.where(t_all < T.INTRO_END, 2.8, 0.75) + 1.7 * w
    music_b += pad * pad_gain * 0.55
    send += pad * pad_gain * 0.25

    # arpejo pluck em colcheias a partir de 2 s (abafado até 4 s)
    for k in range(int((T.DUR - T.PLUCK_IN) / (T.BEAT / 2))):
        t0 = T.PLUCK_IN + k * T.BEAT / 2
        if t0 >= T.DUR - 0.2:
            break
        _, _, arp = chord_at(t0)
        pat = [0, 1, 2, 3, 2, 1, 3, 2]
        step = int(round(t0 / (T.BEAT / 2))) % 8
        m = arp[pat[step]] - (12 if step in (0, 4) else 0)
        bright = t0 >= T.INTRO_END
        vel = (0.9 if step % 2 == 0 else 0.6) * (0.75 if not bright else 1.0)
        x = pluck(hz(m), 0.45, bright) * vel
        pan = -0.35 if step % 2 == 0 else 0.35
        add(music_b, x, t0, 0.20 * (2.4 if t0 < T.INTRO_END else 1.6 if in_break(t0) else 1.0), pan)
        add(send, x, t0, 0.16, pan)

    # bumbo
    kk = kick()
    for kt in kick_times:
        add(drums, kk, kt, 0.62)

    # chimbal no contratempo; 16 avos leves a partir de 10 s
    for b in range(int(T.DUR / T.BEAT)):
        t0 = b * T.BEAT
        if t0 < T.INTRO_END or t0 >= 35.5:
            continue
        brk = in_break(t0)
        if not brk or t0 >= 24.0:
            add(drums, hat(0.045, 0.5 if brk else 1.0), t0 + T.BEAT / 2, 0.16, 0.25)
        if t0 >= T.FULL_HATS and not brk:
            for s in (0.125, 0.375):
                add(drums, hat(0.02, 0.45), t0 + s, 0.10, -0.2)
    # clap nos tempos 2 e 4 a partir de 10 s
    cl = clap()
    for b in range(int(T.DUR / T.BEAT)):
        t0 = b * T.BEAT
        if t0 >= T.FULL_HATS and b % 2 == 1 and not in_break(t0) and t0 < 35.5:
            add(drums, cl, t0, 0.32)
            add(send, cl, t0, 0.18)

    # baixo no contratempo
    for b in range(int(T.DUR / T.BEAT)):
        t0 = b * T.BEAT + T.BEAT / 2
        if t0 < T.INTRO_END or in_break(t0) or t0 >= 35.5:
            continue
        root, _, _ = chord_at(t0)
        add(bassb, bass_note(hz(root + 12), 0.24), t0, 0.55)

    # sidechain: o bumbo abaixa baixo e pad
    duck = np.ones(N)
    for kt in kick_times:
        i0 = int(kt * SR)
        n = min(int(0.4 * SR), N - i0)
        duck[i0:i0 + n] = np.minimum(duck[i0:i0 + n], 1 - 0.85 * np.exp(-tt(n) / 0.08))
    bassb *= duck
    music_b *= 0.55 + 0.45 * duck

    # efeitos
    for a, b in T.RISERS:
        x = riser(b - a)
        add(fx, x, a, 0.30)
        add(send, x, a, 0.10)
    im = impact()
    for it in T.IMPACTS:
        add(fx, im, it, 0.7)
        add(send, im, it, 0.30)
    for i, wt in enumerate(T.WHOOSH):
        x = whoosh()
        dur = 0.55
        st = np.vstack([x * np.linspace(1.2, 0.5, len(x)), x * np.linspace(0.5, 1.2, len(x))])
        add(fx, st, wt - dur, 0.55)
        add(send, st, wt - dur, 0.12)
    kc = key_click()
    for kt, li, n in T.KEYS:
        v = 0.7 + 0.6 * RNG.random()
        add(fx, kc * v, kt, 0.16, RNG.uniform(-0.3, 0.3))
    dg = ding()
    for dt in T.DINGS:
        add(fx, dg, dt, 0.22)
        add(send, dg, dt, 0.20)

    wet = reverb(send, 2.0)
    mix = drums + bassb + music_b + fx + wet * 0.55

    # fade final 34–36 s
    g = np.ones(N)
    a, b = T.FADE
    i0 = int(a * SR)
    g[i0:] = np.cos(np.linspace(0, np.pi / 2, N - i0)) ** 1.5
    return mix * g


def true_peak(x):
    up = signal.resample_poly(x, 4, 1, axis=-1)
    return np.abs(up).max()


def master(mix, target=-13.5):
    import pyloudnorm as pyln
    meter = pyln.Meter(SR)
    x = hp(mix, 28, 2)
    x /= np.abs(x).max()
    ceiling = 10 ** (-1.0 / 20)

    def render(drive):
        y = np.tanh(x * drive)
        y *= ceiling / true_peak(y) * 0.995
        return y

    lo, hi = 0.5, 8.0
    for _ in range(18):
        mid = (lo + hi) / 2
        y = render(mid)
        l = meter.integrated_loudness(y.T)
        if l < target:
            lo = mid
        else:
            hi = mid
    y = render((lo + hi) / 2)
    l = meter.integrated_loudness(y.T)
    print(f"master: drive {(lo + hi) / 2:.2f}, {l:.1f} LUFS, pico real {20 * np.log10(true_peak(y)):.2f} dBTP")
    return y


def write_wav(path, y):
    pcm = (np.clip(y, -1, 1) * 32767).astype("<i2").T.copy()
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main(path, outdir):
    y = master(compose())
    write_wav(path, y)
    print("trilha:", path)
    spec = os.path.join(outdir, "trilha_espectrograma.png")
    wavp = os.path.join(outdir, "trilha_waveform.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-lavfi",
                    "showspectrumpic=s=1440x512:legend=1:fscale=log:scale=log", spec], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-lavfi",
                    "showwavespic=s=1800x400:split_channels=1:colors=0x2E6BFF|0x34C778", "-frames:v", "1", wavp],
                   check=True)
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    print(r[r.rfind("Summary:"):])
    print(spec, wavp)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "out")
    os.makedirs(out, exist_ok=True)
    main(os.path.join(out, "trilha.wav"), out)
