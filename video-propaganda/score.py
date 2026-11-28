"""Trilha de cinema original (numpy/scipy) + locução + efeitos, mixados e masterizados.
120 BPM, Lá menor. Tudo sincronizado com tl.py."""
import os
import subprocess
import sys
import wave

import numpy as np
from scipy import signal

import tl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "video-receita"))
import music as M  # noqa: E402  (instrumentos sintetizados: pluck, kick, hat, clap, etc.)
from music import SR, hz, tt, lp, hp, bp, saw, sweep_filter  # noqa: E402

N = int(tl.DUR * SR)
RNG = np.random.default_rng(56)
CHORDS = M.CHORDS


def stereo():
    return np.zeros((2, N))


def add(buf, x, t0, gain=1.0, pan=0.0):
    i0 = int(round(t0 * SR))
    if x.ndim == 1:
        lg, rg = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        x = np.vstack([x * lg * np.sqrt(2), x * rg * np.sqrt(2)])
    if i0 < 0:
        x = x[:, -i0:]
        i0 = 0
    n = min(x.shape[1], N - i0)
    if n > 0:
        buf[:, i0:i0 + n] += gain * x[:, :n]


def chord_at(t):
    return CHORDS[int(t // tl.BAR) % 4]


# ------------------------------------------------------------- instrumentos novos
def braam(dur=3.2, root=33):
    n = int(dur * SR)
    t = tt(n)
    x = np.zeros((2, n))
    for ch in range(2):
        for m, g in ((root, 1.0), (root + 12, 0.8), (root + 19, 0.5), (root + 24, 0.25)):
            for c in (-12, -4, 5, 13):
                x[ch] += g * saw(hz(m) * 2 ** ((c + (4 if ch else -4)) / 1200), n, RNG.random())
    env = np.minimum(t / 0.06, 1) * np.exp(-t / 1.4)
    # filtro abrindo e fechando (o "rugido" do braam)
    y = np.vstack([sweep_filter(x[c] * env, "low", 2600, 260) for c in range(2)])
    return np.tanh(y * 0.5) * 0.8


def sub_drop(dur=1.6):
    n = int(dur * SR)
    t = tt(n)
    f = 30 + 60 * np.exp(-t / 0.35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.6) * np.minimum(t / 0.004, 1)


def hit():
    """Pancada curta (pancadas de texto): corpo grave + estalo."""
    n = int(1.2 * SR)
    t = tt(n)
    f = 55 + 90 * np.exp(-t / 0.05)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.28)
    crack = bp(RNG.standard_normal(n), 900, 5000) * np.exp(-t / 0.035) * 0.7
    return np.tanh(1.8 * (body + crack))


def tom(f0=95):
    n = int(0.8 * SR)
    t = tt(n)
    f = f0 * (0.7 + 0.3 * np.exp(-t / 0.08))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.32)
    skin = lp(RNG.standard_normal(n), 2500) * np.exp(-t / 0.05) * 0.4
    return np.tanh(1.5 * (body + skin))


def pulse_note(f, dur=0.11, cutoff=900):
    n = int(dur * SR)
    t = tt(n)
    x = saw(f, n) + 0.5 * saw(f * 1.005, n)
    x = lp(x, cutoff)
    env = np.minimum(t / 0.003, 1) * np.exp(-t / 0.07)
    return x * env


def tick():
    n = int(0.03 * SR)
    t = tt(n)
    return hp(RNG.standard_normal(n), 5000) * np.exp(-t / 0.004) + np.sin(2 * np.pi * 3200 * t) * np.exp(-t / 0.006) * 0.5


def shimmer(dur=1.2):
    n = int(dur * SR)
    t = tt(n)
    x = sweep_filter(RNG.standard_normal(n), "band", 9000, 2500)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    return x * env


def reverb(x, rt=2.2):
    n = int(rt * 1.3 * SR)
    t = tt(n)
    ir = np.vstack([lp(RNG.standard_normal(n), 5500) for _ in range(2)]) * np.exp(-t * 6.91 / rt)
    ir = np.concatenate([np.zeros((2, int(0.025 * SR))), ir], axis=1)
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
    return np.vstack([signal.fftconvolve(x[c], ir[c])[:N] for c in range(2)])


# ------------------------------------------------------------- seções
S = tl.SCENES
G = tl.SLAM["gear"]
LOGO = tl.SLAM["logo"]


def groove_on(t):
    return (S[1] <= t < S[5]) or (G <= t < S[7])


def kick_rest(t):
    return S[7] - 2.0 <= t < S[7]


def music_bus():
    t_all = tt(N)
    drums, bass, synth, fx, send = stereo(), stereo(), stereo(), stereo(), stereo()

    # pad/drone o vídeo todo: fechado no groove, aberto na tensão e no final
    closed = pad(1000)
    opened = pad(3400)
    w = np.zeros(N)
    w += np.clip((t_all - (S[5] - 0.2)) / 0.3, 0, 1) * np.clip((G + 0.1 - t_all) / 0.2, 0, 1)
    w += np.clip((t_all - (LOGO - 0.2)) / 0.4, 0, 1)
    w = np.clip(w, 0, 1)
    pd = closed * (1 - w) + opened * w
    gain = np.where(t_all < S[1], 1.25, 0.7) + 0.9 * w
    synth += pd * gain * 0.42
    send += pd * gain * 0.22

    kk = M.kick()
    hat = M.hat
    for b in range(int(tl.DUR / tl.BEAT)):
        t0 = b * tl.BEAT
        if groove_on(t0) and not kick_rest(t0):
            add(drums, kk, t0, 0.62)
        if groove_on(t0):
            add(drums, hat(0.045, 1.0), t0 + 0.25, 0.14, 0.25)
            if t0 >= S[2]:
                for s in (0.125, 0.375):
                    add(drums, hat(0.02, 0.5), t0 + s, 0.09, -0.2)
        if 1.5 <= t0 < S[1]:
            add(drums, hat(0.03, 0.6), t0 + 0.25, 0.10, 0.2)
        # clap nos tempos 2 e 4 nas seções mais cheias
        if b % 2 == 1 and ((S[2] <= t0 < S[4]) or (G <= t0 < S[7] - 2.0)):
            add(drums, M.clap(), t0, 0.28)
            add(send, M.clap(), t0, 0.12)
    # pulso de baixo em 16 avos (assinatura de trailer), filtro abre por seção
    for k in range(int(tl.DUR / 0.125)):
        t0 = k * 0.125
        if not groove_on(t0) or kick_rest(t0):
            continue
        root, _, _ = chord_at(t0)
        cut = 700 if t0 < S[3] else 1100 if t0 < S[5] else 1500
        acc = 1.0 if k % 4 == 2 else 0.6
        add(bass, pulse_note(hz(root + 12), cutoff=cut) * acc, t0, 0.30)
    # arpejo pluck nas cenas do terminal, da prática e no final
    for k in range(int(tl.DUR / 0.25)):
        t0 = k * 0.25
        if not ((S[4] <= t0 < S[5]) or (S[6] <= t0 < S[7]) or (LOGO <= t0 < tl.DUR - 4)):
            continue
        _, _, arp = chord_at(t0)
        step = k % 8
        m = arp[[0, 1, 2, 3, 2, 1, 3, 2][step]]
        sparse = t0 >= LOGO
        if sparse and step % 2:
            continue
        x = M.pluck(hz(m), 0.5, True) * (0.9 if step % 2 == 0 else 0.6)
        pan = -0.3 if step % 2 == 0 else 0.3
        add(synth, x, t0, 0.16 if not sparse else 0.12, pan)
        add(send, x, t0, 0.14, pan)
    # tensão (azul): tique em 16 avos
    for k in range(int((G - S[5]) / 0.125)):
        add(fx, tick(), S[5] + k * 0.125, 0.07 if k % 4 else 0.12, 0.3)
    # sidechain do bumbo
    duck = np.ones(N)
    for b in range(int(tl.DUR / tl.BEAT)):
        t0 = b * tl.BEAT
        if groove_on(t0):
            i0 = int(t0 * SR)
            n = min(int(0.35 * SR), N - i0)
            duck[i0:i0 + n] = np.minimum(duck[i0:i0 + n], 1 - 0.7 * np.exp(-tt(n) / 0.08))
    bass *= duck
    synth *= 0.6 + 0.4 * duck

    # efeitos de cinema
    for bt in tl.BRAAMS + [tl.SLAM["logo"]]:
        add(fx, braam(3.4 if bt != tl.SLAM["logo"] else 4.5), bt, 0.55)
        add(fx, sub_drop(), bt, 0.55)
        add(send, braam(3.0), bt, 0.15)
    for name, ts in tl.SLAM.items():
        if name in ("logo",):
            continue
        g = 0.35 if name == "check" else 0.62
        add(fx, hit(), ts, g)
        add(send, hit(), ts, 0.25)
        if name in ("cbs", "ibs", "is", "gear"):
            add(fx, sub_drop(1.0), ts, 0.35)
    for c in (S[1], S[2], S[3], S[4], S[6]):
        add(fx, tom(80), c, 0.5)
        add(send, tom(80), c, 0.2)
    # rufo de toms antes de 10,5 e de 16,5
    for c in (S[2], S[3]):
        for k, d in enumerate((0.375, 0.25, 0.125)):
            add(fx, tom(110 + 20 * k), c - d, 0.28 + 0.08 * k, (-0.4, 0, 0.4)[k])
    for a, b in ((S[1] - 1.5, S[1]), (S[5] - 1.5, S[5]), (G - 1.2, G), (S[7] - 1.8, S[7])):
        x = M.riser(b - a)
        add(fx, x, a, 0.34)
        add(send, x, a, 0.12)
    for wt in tl.WHOOSH:
        x = M.whoosh(0.5)
        st = np.vstack([x * np.linspace(1.2, 0.4, len(x)), x * np.linspace(0.4, 1.2, len(x))])
        add(fx, st, wt - 0.5, 0.5)
        add(send, st, wt - 0.5, 0.12)
    for ft in tl.FLARES:
        add(fx, shimmer(), ft - 0.1, 0.10)
        add(send, shimmer(), ft - 0.1, 0.10)
    kc = M.key_click()
    for kt, li, n in tl.KEYS:
        add(fx, kc * (0.7 + 0.6 * RNG.random()), kt, 0.16, RNG.uniform(-0.3, 0.3))
    for dt in tl.DINGS:
        add(fx, M.ding(), dt, 0.22)
        add(send, M.ding(), dt, 0.22)

    wet = reverb(send)
    mix = drums + bass + synth + fx + wet * 0.5
    # buraco de silêncio antes da assinatura (47,0–47,6)
    g = np.ones(N)
    a, b = int((S[7] - 0.05) * SR), int((LOGO - 0.02) * SR)
    g[a:b] = np.linspace(1, 0.08, b - a) ** 2
    mix[:, a:b] *= g[a:b]
    return mix


def pad(cutoff):
    out = stereo()
    seg = int((tl.BAR + 0.5) * SR)
    env = np.ones(seg)
    a, r = int(0.2 * SR), int(0.6 * SR)
    env[:a] = np.linspace(0, 1, a) ** 1.5
    env[-r:] = np.linspace(1, 0, r) ** 2
    for b in range(int(tl.DUR // tl.BAR)):
        _, notes, _ = CHORDS[b % 4]
        lr = []
        for ch in range(2):
            x = np.zeros(seg)
            for m in notes:
                for c in (-9, -3, 4, 10):
                    x += saw(hz(m) * 2 ** ((c + (3 if ch else -3)) / 1200), seg, RNG.random())
            lr.append(x)
        add(out, np.vstack(lr) * env / (len(notes) * 4), b * tl.BAR - 0.1 if b else 0)
    return lp(out, cutoff, 2)


# ------------------------------------------------------------- locução
def load_wav(path):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
        if w.getnchannels() == 2:
            x = x.reshape(-1, 2).mean(axis=1)
    return x


def voice_bus():
    import pyloudnorm as pyln
    meter = pyln.Meter(SR)
    vo = stereo()
    for i, t0 in enumerate(tl.VO_START):
        wav = os.path.join(HERE, "vo", f"vo{i}.wav")
        if not os.path.exists(wav):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav[:-4] + ".mp3", "-ac", "1",
                            "-ar", str(SR), wav], check=True)
        x = load_wav(wav)
        x = hp(x, 85, 2)
        # leve presença (2–5 kHz) e compressão suave
        x = x + 0.25 * bp(x, 2500, 5000)
        env = np.sqrt(signal.lfilter([0.002], [1, -0.998], x * x))
        x = x / (1 + 2.5 * np.clip(env - 0.05, 0, None))
        loud = meter.integrated_loudness(x)
        x *= 10 ** ((-16.0 - loud) / 20)
        add(vo, x, t0, 1.0)
    return vo


def envelope(x, att=0.02, rel=0.35):
    """Envelope da voz (0..1) para abaixar a música enquanto há fala."""
    a = np.abs(x).max(axis=0)
    win = int(0.05 * SR)
    a = signal.convolve(a, np.ones(win) / win, mode="same")
    peak = a.max() + 1e-9
    a = np.clip(a / (peak * 0.25), 0, 1)
    # segura e solta devagar
    rel_n = int(rel * SR)
    held = signal.convolve(a, np.ones(rel_n) / rel_n, mode="full")[:len(a)]
    return np.clip(np.maximum(a, held * 1.5), 0, 1)


def master(mix, target=-14.0):
    import pyloudnorm as pyln
    meter = pyln.Meter(SR)
    x = hp(mix, 28, 2)
    x /= np.abs(x).max()
    ceiling = 10 ** (-2.5 / 20)   # folga para o AAC (que adiciona ~2 dB de pico real)

    def tp(y):
        return np.abs(signal.resample_poly(y, 4, 1, axis=-1)).max()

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
    print(f"master: drive {(lo + hi) / 2:.2f}, {meter.integrated_loudness(y.T):.1f} LUFS, "
          f"pico real {20 * np.log10(tp(y)):.2f} dBTP")
    return y


def main(path, outdir):
    mus = music_bus()
    vo = voice_bus()
    duck = envelope(vo)
    mus_l = np.abs(mus).max()
    mus *= 0.5 / mus_l          # música ~6 dB abaixo do pico da voz antes do ducking
    vo *= 1.0 / np.abs(vo).max()
    mix = mus * (1 - 0.68 * duck) + vo * 0.95
    # fade final
    i0 = int((tl.DUR - 1.4) * SR)
    mix[:, i0:] *= np.cos(np.linspace(0, np.pi / 2, N - i0)) ** 1.5
    y = master(mix)
    M.write_wav(path, y)
    print("mix:", path)
    spec = os.path.join(outdir, "espectrograma.png")
    wavp = os.path.join(outdir, "waveform.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-lavfi",
                    "showspectrumpic=s=1600x480:legend=1:fscale=log:scale=log", spec], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-lavfi",
                    "showwavespic=s=1800x360:split_channels=1:colors=0x2E6BFF|0x34C778", "-frames:v", "1",
                    wavp], check=True)
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    print(r[r.rfind("Summary:"):])


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    main(os.path.join(HERE, "out", "mix.wav"), os.path.join(HERE, "out"))
