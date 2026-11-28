"""Pipeline do anúncio. Uso:
    python3 build.py stills [t ...]   # quadros + folha de contato + checagem de margem
    python3 build.py audio            # trilha + locução + efeitos -> out/mix.wav
    python3 build.py render           # vídeo final + legendas .srt
    python3 build.py check            # ffprobe, frames do final, loudness
"""
import os
import subprocess
import sys
import time
from multiprocessing import Pool

from PIL import Image, ImageDraw

import tl

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
FINAL = os.path.join(HERE, "engrenza-propaganda-receita.mp4")
SRT = os.path.join(HERE, "engrenza-propaganda-receita.srt")
STILLS = [2.2, tl.SLAM["inedito"] + 0.35, tl.GITHUB_T + 0.6, tl.SLAM["gratis"] + 0.3, tl.SLAM["tile3"] + 0.6,
          tl.SLAM["is"] + 0.4, tl.TYPE_T[2] + 1.6, tl.SLAM["strike"] + 0.2, tl.SISTEMA_T + 0.8,
          tl.SLAM["check"] + 0.3, tl.SLAM["logo"] + 0.6, tl.BUTTON_T + 0.8]


def contact(paths, times, out, cols=4):
    tw, th = 300, 533
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + 16) + 16, rows * (th + 40) + 16), (30, 30, 30))
    dr = ImageDraw.Draw(sheet)
    for i, (p, t) in enumerate(zip(paths, times)):
        x, y = 16 + (i % cols) * (tw + 16), 16 + (i // cols) * (th + 40)
        sheet.paste(Image.open(p).resize((tw, th), Image.LANCZOS), (x, y))
        dr.text((x, y + th + 8), f"{t:.2f}s", fill=(220, 220, 220))
    sheet.save(out)
    print("folha:", out)


def stills(times):
    from scenes import frame
    d = os.path.join(OUT, "stills")
    os.makedirs(d, exist_ok=True)
    paths = []
    for t in times:
        t0 = time.time()
        log = []
        arr = frame(t, log=log)
        bad = [(s, round(a), round(b)) for s, a, b in log if a < 95.5 or b > 984.5]
        p = os.path.join(d, f"s_{t:05.2f}.png")
        Image.fromarray(arr).save(p)
        print(f"{t:6.2f}s {time.time() - t0:.2f}s  margem: {'OK' if not bad else bad}")
        paths.append(p)
    contact(paths, times, os.path.join(OUT, "contato.png"))


NCHUNK = 8


def render_chunk(k):
    from scenes import frame
    N = int(round(tl.DUR * tl.FPS))
    n0, n1 = k * N // NCHUNK, (k + 1) * N // NCHUNK
    final = os.path.join(OUT, f"c{k}.mp4")
    tmp = os.path.join(OUT, f"c{k}.tmp.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{tl.W}x{tl.H}", "-r", str(tl.FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
           "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart", tmp]
    t0 = time.time()
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(n0, n1):
        p.stdin.write(frame(n / tl.FPS, n).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError(f"ffmpeg falhou no trecho {k}")
    os.replace(tmp, final)
    print(f"trecho {k}: {n1 - n0} quadros em {time.time() - t0:.0f}s", flush=True)
    return final


def srt():
    from scenes import CHUNKS

    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    with open(SRT, "w", encoding="utf-8") as f:
        for i, (a, b, words) in enumerate(CHUNKS, 1):
            f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{' '.join(w[1] for w in words)}\n\n")
    print("legendas:", SRT)


def render():
    os.makedirs(OUT, exist_ok=True)
    mix = os.path.join(OUT, "mix.wav")
    if not os.path.exists(mix):
        audio()
    with Pool(os.cpu_count()) as pool:
        parts = pool.map(render_chunk, range(NCHUNK), chunksize=1)
    lst = os.path.join(OUT, "concat.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)
    video = os.path.join(OUT, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", video], check=True)
    tmp = FINAL + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", mix, "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-map", "0:v", "-map", "1:a", "-t", str(tl.DUR),
                    "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, FINAL)
    srt()
    print("pronto:", FINAL)


def audio():
    import score
    score.main(os.path.join(OUT, "mix.wav"), OUT)


def check():
    print(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                          "stream=codec_name,width,height,r_frame_rate,nb_read_frames,sample_rate,channels:format=duration,size",
                          "-of", "default=nw=1", FINAL], capture_output=True, text=True).stdout)
    d = os.path.join(OUT, "final")
    os.makedirs(d, exist_ok=True)
    times = [round(t, 2) for t in STILLS]
    paths = []
    for t in times:
        p = os.path.join(d, f"f_{t:05.2f}.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", FINAL, "-frames:v", "1", p],
                       check=True)
        paths.append(p)
    contact(paths, times, os.path.join(OUT, "final_contato.png"))
    r = subprocess.run(["ffmpeg", "-nostats", "-i", FINAL, "-map", "0:a", "-af", "ebur128=peak=true", "-f",
                        "null", "-"], capture_output=True, text=True).stderr
    print(r[r.rfind("Summary:"):])


def check_voice():
    """Acha cada fala dentro do áudio do MP4 final (correlação cruzada): confirma
    presença, atraso em relação ao previsto e se a fala inteira está lá."""
    import wave
    import numpy as np
    from scipy import signal
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", FINAL, "-map", "0:a", "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True).stdout
    mix = np.frombuffer(raw, "<i2").astype(np.float64) / 32768
    sr = 16000
    ok = True
    for i, t0 in enumerate(tl.VO_START):
        with wave.open(os.path.join(HERE, "vo", f"vo{i}.wav")) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
        x = signal.resample_poly(x, 160, 441)
        a = int((t0 - 0.5) * sr)
        seg = mix[a:a + len(x) + sr]
        c = signal.correlate(seg, x, mode="valid", method="fft")
        k = int(np.argmax(np.abs(c)))
        norm = np.sqrt((x ** 2).sum() * (seg[k:k + len(x)] ** 2).sum()) + 1e-12
        rho = abs(c[k]) / norm
        delay = (a + k) / sr - t0
        tail = seg[k + len(x) - sr // 4:k + len(x)]
        good = rho > 0.5 and abs(delay) < 0.02 and len(tail) == sr // 4
        ok &= good
        print(f"fala {i}: correlação {rho:.2f}  atraso {delay * 1000:+.0f} ms  "
              f"{'OK' if good else 'VERIFICAR'}")
    print("locução no arquivo final:", "tudo certo" if ok else "há problemas")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stills"
    if cmd == "stills":
        stills([float(x) for x in sys.argv[2:]] or STILLS)
    else:
        {"audio": audio, "render": render, "check": check, "srt": srt, "voz": check_voice}[cmd]()
