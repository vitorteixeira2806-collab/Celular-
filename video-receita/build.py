"""Pipeline: stills + folha de contato, trilha + espectrograma, render por cena em
paralelo, concat e mux. Uso:
    python3 build.py stills        # quadros de conferência + folha de contato
    python3 build.py music         # trilha.wav + espectrograma/waveform
    python3 build.py render        # render final -> engrenza-receita-github.mp4
    python3 build.py check         # ffprobe + frames extraídos do arquivo final
"""
import os
import subprocess
import sys
import time
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

import timeline as T

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
FINAL = os.path.join(HERE, "engrenza-receita-github.mp4")
STILL_TIMES = [2.5, 8.5, 14.5, 20.8, 24.5, 29.0, 33.5]


def stills(times=STILL_TIMES, tag="still"):
    from video import frame, check_margins
    d = os.path.join(OUT, "stills")
    os.makedirs(d, exist_ok=True)
    paths = []
    for t in times:
        t0 = time.time()
        arr = frame(t)
        p = os.path.join(d, f"{tag}_{t:05.2f}.png")
        Image.fromarray(arr).save(p)
        bad = check_margins(t)
        print(f"{t:5.2f}s  {time.time() - t0:.2f}s/quadro  margem: {'OK' if not bad else bad}")
        paths.append(p)
    contact(paths, times, os.path.join(OUT, f"{tag}_contato.png"))
    return paths


def contact(paths, times, out):
    tw, th = 360, 640
    cols = min(len(paths), 4)
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + 20) + 20, rows * (th + 60) + 20), (30, 30, 30))
    dr = ImageDraw.Draw(sheet)
    for i, (p, t) in enumerate(zip(paths, times)):
        im = Image.open(p).resize((tw, th), Image.LANCZOS)
        x = 20 + (i % cols) * (tw + 20)
        y = 20 + (i // cols) * (th + 60)
        sheet.paste(im, (x, y))
        dr.text((x, y + th + 10), f"{t:.2f}s", fill=(220, 220, 220))
    sheet.save(out)
    print("folha de contato:", out)


def ffmpeg_cmd(path):
    return ["ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{T.W}x{T.H}", "-r", str(T.FPS), "-i", "-",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-r", str(T.FPS), "-movflags", "+faststart", path]


def render_scene(i):
    from video import frame
    a, b = T.SCENES[i]
    n0, n1 = int(round(a * T.FPS)), int(round(b * T.FPS))
    final = os.path.join(OUT, f"s{i + 1}.mp4")
    tmp = os.path.join(OUT, f"s{i + 1}.tmp.mp4")
    t0 = time.time()
    proc = subprocess.Popen(ffmpeg_cmd(tmp), stdin=subprocess.PIPE)
    for n in range(n0, n1):
        proc.stdin.write(frame(n / T.FPS, n).tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg falhou na cena {i + 1} (código {rc})")
    os.replace(tmp, final)
    print(f"cena {i + 1}: {n1 - n0} quadros em {time.time() - t0:.0f}s", flush=True)
    return final


def render():
    os.makedirs(OUT, exist_ok=True)
    wav = os.path.join(OUT, "trilha.wav")
    if not os.path.exists(wav):
        music()
    with Pool(os.cpu_count()) as pool:
        parts = pool.map(render_scene, range(len(T.SCENES)), chunksize=1)
    lst = os.path.join(OUT, "concat.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    video = os.path.join(OUT, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", video], check=True)
    tmp = FINAL + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-map", "0:v", "-map", "1:a",
                    "-t", str(T.DUR), "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, FINAL)
    print("pronto:", FINAL)


def music():
    import music as mu
    mu.main(os.path.join(OUT, "trilha.wav"), OUT)


def check():
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_name,width,height,r_frame_rate,pix_fmt,bit_rate,sample_rate,channels:format=duration,size",
                          "-of", "default=nw=1", FINAL], capture_output=True, text=True).stdout
    print(out)
    d = os.path.join(OUT, "final_frames")
    os.makedirs(d, exist_ok=True)
    times = [1.5, 7.2, 14.2, 19.5, 23.6, 28.5, 32.8, 35.8]
    paths = []
    for t in times:
        p = os.path.join(d, f"final_{t:05.2f}.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", FINAL,
                        "-frames:v", "1", p], check=True)
        paths.append(p)
    contact(paths, times, os.path.join(OUT, "final_contato.png"))
    r = subprocess.run(["ffmpeg", "-nostats", "-i", FINAL, "-map", "0:a", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    print(r[r.rfind("Summary:"):])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stills"
    if cmd == "stills":
        ts = [float(x) for x in sys.argv[2:]] or STILL_TIMES
        stills(ts, "still" if len(sys.argv) <= 2 else "extra")
    else:
        {"music": music, "render": render, "check": check}[cmd]()
