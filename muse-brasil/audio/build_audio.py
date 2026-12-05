#!/usr/bin/env python3
"""Gera todo o áudio do vídeo, sem nenhum arquivo de terceiros:

  * música original a 120 BPM (uma batida a cada 15 quadros, cortes de cena na batida);
  * efeitos leves: pop, whoosh e ding;
  * narração em pt-BR com voz neural local (Piper, voz pt_BR "cadu").

A música fica 30% abaixo da narração: loudness integrado da música =
loudness da narração + 20*log10(0,7) ≈ -3,1 dB.

Uso (de dentro de muse-brasil/):
    python3 -m venv .venv-audio && .venv-audio/bin/pip install -r audio/requirements.txt
    .venv-audio/bin/python audio/build_audio.py

Saídas: public/audio/*.wav e src/audio.gerado.json (lido pelo Video.tsx).
"""
from __future__ import annotations

import argparse
import json
import urllib.request
import warnings
import wave
from math import gcd
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
from scipy.signal import butter, resample_poly, sosfilt
from scipy.ndimage import minimum_filter1d, uniform_filter1d

warnings.filterwarnings("ignore")

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "public" / "audio"
SR = 48000
FPS = 30
BPM = 120
BATIDA = 60 / BPM  # 0,5 s
SEMI = BATIDA / 4  # semicolcheia
TOTAL = 35.0

LUFS_NARRACAO = -16.0
LUFS_MUSICA = LUFS_NARRACAO + 20 * np.log10(0.7)  # 30% abaixo

VOZ_PADRAO = "pt_BR-cadu-medium"
URL_VOZ = "https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/{nome}/medium/{arquivo}"

# Grafia só para a voz sintética pronunciar certo (o texto na tela não muda).
PRONUNCIA = [
    ("Muse", "Miúz"),
    ("chatbot", "tchetibót"),
    ("OK", "ôkêi"),
    ("IA", "i-á"),
    ("WhatsApp", "Uótsap"),
    ("iOS", "ai-ó-és"),
    ("Android", "Andróid"),
]

# Quadro local em que cada fala começa (padrão 4). A cena 2 começa no corte e a 3
# um pouco depois, para a fala da cena 2 caber sem acelerar demais a voz.
INICIO_FALA = {1: 3, 2: 1, 3: 8, 8: 2}
RESPIRO = 6  # quadros mínimos de silêncio entre uma fala e a próxima

RNG = np.random.default_rng(20261203)


# --------------------------------------------------------------------------- util

def n(seg: float) -> int:
    return int(round(seg * SR))


def tempo(t: float) -> np.ndarray:
    return np.arange(n(t)) / SR


def passa_faixa(x, lo, hi, ordem=2):
    sos = butter(ordem, [lo, hi], btype="bandpass", fs=SR, output="sos")
    return sosfilt(sos, x)


def passa_alta(x, fc, ordem=2):
    return sosfilt(butter(ordem, fc, btype="highpass", fs=SR, output="sos"), x)


def passa_baixa(x, fc, ordem=2):
    return sosfilt(butter(ordem, fc, btype="lowpass", fs=SR, output="sos"), x)


def ruido(t: float) -> np.ndarray:
    return RNG.uniform(-1, 1, n(t))


def misturar(buf: np.ndarray, som: np.ndarray, t0: float, ganho=1.0, pan=0.0):
    """Soma um som mono num buffer estéreo (2, N) a partir de t0 segundos."""
    i0 = n(t0)
    if i0 >= buf.shape[1]:
        return
    som = som[: buf.shape[1] - i0]
    esq = np.cos((pan + 1) * np.pi / 4)
    dir_ = np.sin((pan + 1) * np.pi / 4)
    buf[0, i0 : i0 + len(som)] += som * ganho * esq * np.sqrt(2)
    buf[1, i0 : i0 + len(som)] += som * ganho * dir_ * np.sqrt(2)


def salvar_wav(caminho: Path, x: np.ndarray):
    """x: mono (N,) ou estéreo (2, N), float -1..1 -> WAV 16 bits 48 kHz."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    if x.ndim == 1:
        dados = x[:, None]
    else:
        dados = x.T
    dados = np.clip(dados, -1, 1)
    pcm = (dados * 32767).astype("<i2")
    with wave.open(str(caminho), "wb") as w:
        w.setnchannels(pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def loudness(x: np.ndarray) -> float:
    medidor = pyln.Meter(SR)
    dados = x.T if x.ndim == 2 else x
    return medidor.integrated_loudness(dados)


def nota(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


# ------------------------------------------------------------------ instrumentos

def bumbo():
    t = tempo(0.4)
    f = 48 + 110 * np.exp(-t / 0.035)
    fase = 2 * np.pi * np.cumsum(f) / SR
    corpo = np.sin(fase) * np.exp(-t / 0.20)
    clique = passa_alta(ruido(0.4), 2000) * np.exp(-t / 0.004) * 0.35
    return np.tanh((corpo + clique) * 1.4)


def palma():
    t = tempo(0.3)
    r = passa_faixa(ruido(0.3), 900, 3200)
    env = np.zeros_like(t)
    for atraso in (0.0, 0.011, 0.022):
        env += np.where(t >= atraso, np.exp(-(t - atraso) / 0.012), 0) * 0.55
    env += np.where(t >= 0.03, np.exp(-(t - 0.03) / 0.09), 0) * 0.6
    return r * env


def chocalho(forte=False):
    t = tempo(0.09)
    r = passa_alta(ruido(0.09), 6500)
    env = np.minimum(t / 0.006, 1) * np.exp(-t / (0.03 if forte else 0.02))
    return r * env * (1.0 if forte else 0.6)


def tamborim():
    t = tempo(0.12)
    tom = np.sin(2 * np.pi * 980 * t) * 0.6 + np.sin(2 * np.pi * 1530 * t) * 0.25
    r = passa_faixa(ruido(0.12), 2000, 6000) * 0.5
    return (tom + r) * np.exp(-t / 0.028)


def agogo(agudo=True):
    t = tempo(0.45)
    f = 1046.5 if agudo else 784.0
    s = (
        np.sin(2 * np.pi * f * t)
        + 0.45 * np.sin(2 * np.pi * f * 2.42 * t) * np.exp(-t / 0.05)
        + 0.2 * np.sin(2 * np.pi * f * 3.9 * t) * np.exp(-t / 0.03)
    )
    return s * np.exp(-t / 0.13) * np.minimum(t / 0.002, 1)


def baixo(f: float, dur: float):
    t = tempo(dur + 0.05)
    s = np.zeros_like(t)
    for k in range(1, 9):
        s += np.sin(2 * np.pi * f * k * t) / k * (0.72 ** (k - 1))
    s += 0.8 * np.sin(2 * np.pi * f * t)
    env = np.minimum(t / 0.006, 1) * np.where(t < dur, np.exp(-t / 0.5), np.exp(-dur / 0.5) * np.exp(-(t - dur) / 0.015))
    return np.tanh(s * env * 0.9)


def teclado(freqs, dur: float):
    """Piano elétrico leve (stabs no contratempo)."""
    t = tempo(dur + 0.25)
    s = np.zeros_like(t)
    for f in freqs:
        s += (
            np.sin(2 * np.pi * f * t)
            + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.12)
            + 0.12 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.06)
        )
    env = np.minimum(t / 0.004, 1) * np.where(t < dur, np.exp(-t / 0.35), np.exp(-dur / 0.35) * np.exp(-(t - dur) / 0.06))
    return s * env / len(freqs)


def prato(dur=1.6):
    t = tempo(dur)
    r = passa_alta(ruido(dur), 5000)
    return r * np.exp(-t / (dur / 3.5)) * np.minimum(t / 0.003, 1)


# ------------------------------------------------------------------------ música

# Ré maior, I–V–vi–IV (D A Bm G), um acorde por compasso (2 s).
ACORDES = [
    ([62, 66, 69], 38),  # D: D4 F#4 A4 / baixo D2
    ([61, 64, 69], 33),  # A: C#4 E4 A4 / baixo A1
    ([62, 66, 71], 35),  # Bm: D4 F#4 B4 / baixo B1
    ([62, 67, 71], 31),  # G: D4 G4 B4 / baixo G1
]


def musica() -> np.ndarray:
    buf = np.zeros((2, n(TOTAL + 1.0)))
    k_bumbo, k_palma, k_tamb = bumbo(), palma(), tamborim()
    k_agogo_a, k_agogo_g = agogo(True), agogo(False)
    k_choc_f, k_choc = chocalho(True), chocalho(False)

    FINAL = 33.0  # depois daqui: acorde final soando, tela parada
    passos = int(FINAL / SEMI)

    # padrões de 16 semicolcheias (um compasso)
    tamborim_pad = [0, 3, 6, 8, 10, 13]
    agogo_pad = {0: True, 3: True, 6: False, 8: True, 10: False, 11: True, 14: False}
    baixo_pad = [(0, 0, 3), (3, 0, 2), (6, 7, 2), (8, 12, 2), (11, 0, 2), (14, 7, 2)]  # (passo, intervalo, duração)
    teclado_pad = [2, 6, 10, 14]

    for p in range(passos):
        t = p * SEMI
        compasso = p // 16
        s = p % 16
        notas, raiz = ACORDES[compasso % 4]
        if s % 4 == 0:
            misturar(buf, k_bumbo, t, 0.95)
        if s in (4, 12):
            misturar(buf, k_palma, t, 0.55, pan=0.05)
        misturar(buf, k_choc_f if s % 4 == 2 else k_choc, t, 0.16, pan=0.45)
        if s in tamborim_pad:
            misturar(buf, k_tamb, t, 0.16, pan=-0.35)
        if s in agogo_pad:
            misturar(buf, k_agogo_a if agogo_pad[s] else k_agogo_g, t, 0.07, pan=0.3)
        for (ps, intervalo, dur) in baixo_pad:
            if s == ps:
                misturar(buf, baixo(nota(raiz + intervalo), dur * SEMI * 0.9), t, 0.42)
        if s in teclado_pad:
            misturar(buf, teclado([nota(m) for m in notas], SEMI * 1.3), t, 0.22, pan=-0.15)

    # Batidas de abertura e de chegada nos cortes mais importantes.
    misturar(buf, prato(1.4), 0.0, 0.10, pan=0.2)
    misturar(buf, prato(1.4), 31.0, 0.10, pan=-0.2)  # cena final

    # Final: acorde de Ré sustentado + bumbo e prato em 33 s, decaindo até 35 s.
    misturar(buf, k_bumbo, FINAL, 1.0)
    misturar(buf, prato(2.0), FINAL, 0.12)
    misturar(buf, baixo(nota(38), 1.6), FINAL, 0.45)
    longo = teclado([nota(m) for m in (62, 66, 69, 74)], 1.7)
    misturar(buf, longo, FINAL, 0.34, pan=-0.1)

    buf = buf[:, : n(TOTAL)]
    # fade-out suave nos últimos 0,6 s
    fade = np.ones(buf.shape[1])
    fade[-n(0.6):] = np.linspace(1, 0, n(0.6)) ** 2
    buf *= fade
    # leve compressão de pico
    buf = np.tanh(buf * 1.1) / 1.1
    return buf


# ------------------------------------------------------------------------ efeitos

def sfx_pop() -> np.ndarray:
    t = tempo(0.14)
    f = 260 + 650 * np.exp(-t / 0.018)
    fase = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(fase) * np.exp(-t / 0.035) * np.minimum(t / 0.0015, 1)
    s += passa_alta(ruido(0.14), 3000) * np.exp(-t / 0.003) * 0.25
    return s / np.max(np.abs(s)) * 0.32


def sfx_whoosh() -> np.ndarray:
    """Pico em ~0,2 s (6 quadros): colocado 6 quadros antes do corte, o pico cai no corte."""
    dur = 0.55
    t = tempo(dur)
    base = ruido(dur)
    grave = passa_faixa(base, 250, 900)
    agudo = passa_faixa(base, 1500, 6000)
    mix = np.clip(t / 0.22, 0, 1)
    s = grave * (1 - mix) + agudo * mix * 0.8
    env = np.where(t < 0.2, (t / 0.2) ** 2, np.exp(-(t - 0.2) / 0.09))
    s = s * env
    return s / np.max(np.abs(s)) * 0.24


def sfx_ding() -> np.ndarray:
    t = tempo(1.0)
    f = 1318.5  # Mi6
    s = (
        np.sin(2 * np.pi * f * t)
        + 0.3 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.25)
        + 0.12 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t / 0.12)
    )
    s *= np.exp(-t / 0.32) * np.minimum(t / 0.0015, 1)
    return s / np.max(np.abs(s)) * 0.26


# ----------------------------------------------------------------------- narração

def garantir_voz(pasta: Path, voz: str) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    nome = voz.split("-")[1]
    for arq in (f"{voz}.onnx", f"{voz}.onnx.json"):
        destino = pasta / arq
        if not destino.exists():
            url = URL_VOZ.format(nome=nome, arquivo=arq)
            print(f"baixando {url}")
            urllib.request.urlretrieve(url, destino)
    return pasta / f"{voz}.onnx"


def para_fala(texto: str) -> str:
    import re

    for de, para in PRONUNCIA:
        texto = re.sub(rf"\b{re.escape(de)}\b", para, texto)
    return texto


def preparar(x: np.ndarray, sr: int) -> np.ndarray:
    """Reamostra para 48 kHz, corta o silêncio das pontas e faz micro fades."""
    g = gcd(SR, sr)
    if sr != SR:
        x = resample_poly(x, SR // g, sr // g)
    # corta silêncio das pontas (limiar -45 dBFS) e deixa 25 ms / 60 ms de respiro
    lim = 10 ** (-45 / 20)
    idx = np.where(np.abs(x) > lim)[0]
    if len(idx):
        x = x[max(0, idx[0] - n(0.025)) : idx[-1] + n(0.06)]
    f = min(n(0.01), len(x) // 2)
    x[:f] *= np.linspace(0, 1, f)
    x[-f:] *= np.linspace(1, 0, f)
    return x


def limitar_pico(x: np.ndarray, teto: float, janela_s: float = 0.005) -> np.ndarray:
    """Limitador de pico com lookahead: o ganho de cada amostra é o mínimo exigido em ±janela,
    suavizado; como a média só usa valores já <= ao ganho do pico, o teto é garantido."""
    w = n(janela_s)
    g = np.minimum(1.0, teto / np.maximum(np.abs(x), 1e-12))
    g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1, mode="nearest"), w + 1, mode="nearest")
    return x * g


def ler_wav(caminho: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(caminho), "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        larg = w.getsampwidth()
        bruto = w.readframes(w.getnframes())
    if larg == 2:
        x = np.frombuffer(bruto, dtype=np.int16).astype(np.float64) / 32768
    elif larg == 4:
        x = np.frombuffer(bruto, dtype=np.int32).astype(np.float64) / 2147483648
    else:
        raise ValueError(f"{caminho}: {8 * larg} bits não suportado")
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x, sr


def sintetizar(voice, texto: str, length_scale: float) -> np.ndarray:
    import io

    from piper_tts import SynthesisConfig

    mem = io.BytesIO()
    with wave.open(mem, "wb") as w:
        voice.synthesize_wav(
            texto,
            w,
            syn_config=SynthesisConfig(length_scale=length_scale, noise_scale=0.6, noise_w_scale=0.7, sentence_silence=0.08),
        )
    mem.seek(0)
    with wave.open(mem, "rb") as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    return preparar(x, sr)


def janelas(cenas: dict, ids: list[int]) -> dict[int, tuple[int, int]]:
    """Para cada cena: (quadro global em que a fala começa, último quadro em que pode terminar)."""
    out = {}
    for i in ids:
        c = cenas[i]
        ini = c["inicio"] + INICIO_FALA.get(i, 4)
        fim_cena = c["inicio"] + c["duracao"]
        prox = [k for k in ids if k > i]
        if prox:
            p = cenas[prox[0]]
            fim_max = min(fim_cena + 3, p["inicio"] + INICIO_FALA.get(p["id"], 4) - RESPIRO)
        else:
            fim_max = fim_cena - 2
        out[i] = (ini, fim_max)
    return out


def posicionar(cenas: dict, ids: list[int], duracoes: dict[int, float]) -> dict[int, int]:
    """Começo (quadro local) de cada fala. Em ordem: cada fala começa no seu ponto
    ideal ou, se a anterior ainda estiver tocando, logo depois dela (RESPIRO). Uma
    fala longa pode adiantar até o corte da própria cena para não invadir a próxima."""
    jan = janelas(cenas, ids)
    inicio_local = {}
    fim_anterior = -10**9
    for i in ids:
        c = cenas[i]
        q = int(np.ceil(duracoes[i] * FPS))
        ini, fim_max = jan[i]
        # adianta (até o corte da cena, ou até onde a anterior deixa) se não couber
        if ini + q > fim_max:
            ini = max(c["inicio"], fim_max - q)
        ini = max(ini, fim_anterior + RESPIRO)
        fim = ini + q
        limite = (c["inicio"] + c["duracao"] + 12) if i != ids[-1] else (c["inicio"] + c["duracao"] - 2)
        if fim > limite:
            print(f"  AVISO cena {i}: fala termina no quadro {fim} (limite {limite})")
        inicio_local[i] = ini - c["inicio"]
        fim_anterior = fim
    return inicio_local


def narracao(pasta_vozes: Path, voz: str, falas: Path | None) -> list[dict]:
    linhas = json.loads((RAIZ / "src" / "narracao.json").read_text(encoding="utf-8"))
    cenas = {c["id"]: c for c in json.loads((RAIZ / "src" / "cenas.json").read_text(encoding="utf-8"))}
    ids = sorted(cenas)
    jan = janelas(cenas, ids)
    clipes: dict[int, np.ndarray] = {}
    info: dict[int, dict] = {}

    if falas is not None:
        # Falas já geradas por outro motor de voz (uma por cena: c1.wav … c8.wav).
        manifesto = {}
        if (falas / "manifest.json").exists():
            manifesto = json.loads((falas / "manifest.json").read_text(encoding="utf-8"))
        motor = f"{manifesto.get('engine', falas.name)} / {manifesto.get('voice', '?')}"
        for linha in linhas:
            k = linha["cena"]
            x, sr = ler_wav(falas / f"c{k}.wav")
            clipes[k] = preparar(x, sr)
            info[k] = {"motor": motor, "textoFalado": linha["texto"]}
    else:
        from piper_tts import PiperVoice

        voice = PiperVoice.load(str(garantir_voz(pasta_vozes, voz)))
        for linha in linhas:
            k = linha["cena"]
            ini, fim_max = jan[k]
            orcamento = (fim_max - ini) / FPS
            texto_fala = para_fala(linha["texto"])
            ls = 0.86
            while True:
                x = sintetizar(voice, texto_fala, ls)
                if len(x) / SR <= orcamento or ls <= 0.74:
                    break
                ls = round(ls - 0.02, 3)
            clipes[k] = x
            info[k] = {"motor": f"piper / {voz}", "lengthScale": ls, "textoFalado": texto_fala}

    duracoes = {k: len(x) / SR for k, x in clipes.items()}
    inicios = posicionar(cenas, ids, duracoes)
    meta = []
    for linha in linhas:
        k = linha["cena"]
        x = clipes[k]
        lufs = loudness(x)
        x = x * 10 ** ((LUFS_NARRACAO - lufs) / 20)
        # Limitador de pico com lookahead (5 ms): segura só os picos acima de 0,89 em vez de
        # baixar a fala inteira, para todas as falas ficarem no mesmo volume (-16 LUFS).
        x = limitar_pico(x, 0.89)
        arq = f"audio/narracao-c{k}.wav"
        salvar_wav(RAIZ / "public" / arq, x)
        dur = duracoes[k]
        meta.append(
            {
                "cena": k,
                "arquivo": arq,
                "inicioLocal": inicios[k],
                "quadros": int(np.ceil(dur * FPS)),
                "segundos": round(dur, 3),
                **info[k],
            }
        )
        print(f"  cena {k}: {dur:.2f}s, começa no quadro local {inicios[k]} — {linha['texto']}")
    return meta


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vozes", default=str(RAIZ / "audio" / "vozes"))
    ap.add_argument("--voz", default=VOZ_PADRAO)
    ap.add_argument(
        "--falas",
        default=None,
        help="pasta com c1.wav … c8.wav já gerados por outro motor de voz (em vez do Piper)",
    )
    a = ap.parse_args()

    SAIDA.mkdir(parents=True, exist_ok=True)

    print("narração…")
    meta_narr = narracao(Path(a.vozes), a.voz, Path(a.falas).resolve() if a.falas else None)

    print("música…")
    m = musica()
    lufs_m = loudness(m)
    m *= 10 ** ((LUFS_MUSICA - lufs_m) / 20)
    pico = np.max(np.abs(m))
    if pico > 0.7:
        print(f"  pico da música {pico:.2f} -> limitado a 0.7")
        m = np.tanh(m / 0.7 * 1.0) * 0.7
    salvar_wav(SAIDA / "musica.wav", m)
    print(f"  música: {loudness(m):.1f} LUFS (alvo {LUFS_MUSICA:.1f}), narração alvo {LUFS_NARRACAO:.1f} LUFS")

    print("efeitos…")
    salvar_wav(SAIDA / "pop.wav", sfx_pop())
    salvar_wav(SAIDA / "whoosh.wav", sfx_whoosh())
    salvar_wav(SAIDA / "ding.wav", sfx_ding())

    gerado = {
        "aviso": "Arquivo gerado por audio/build_audio.py. Não edite à mão.",
        "bpm": BPM,
        "lufsNarracao": LUFS_NARRACAO,
        "lufsMusica": round(float(LUFS_MUSICA), 2),
        "musica": "audio/musica.wav",
        "sfx": {"pop": "audio/pop.wav", "whoosh": "audio/whoosh.wav", "ding": "audio/ding.wav"},
        "narracao": meta_narr,
    }
    (RAIZ / "src" / "audio.gerado.json").write_text(json.dumps(gerado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("ok: public/audio/ e src/audio.gerado.json")


if __name__ == "__main__":
    main()
