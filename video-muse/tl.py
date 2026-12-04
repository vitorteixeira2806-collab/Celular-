"""Linha do tempo do vídeo do Muse (30 s, 120 BPM: 1 tempo = 0,5 s). Usada pela
imagem (gen.py) e pelo som (score.py)."""
FPS, W, H = 30, 1080, 1920
BPM, BEAT, BAR = 120, 0.5, 2.0
S = [0.0, 3.0, 6.5, 11.5, 15.5, 19.5, 23.0, 27.0, 30.0]   # 8 cenas
DUR = S[-1]

# pancadas visuais (tremida de câmera + som de impacto/pop)
HITS = {
    "pill": 0.6, "brasil": 1.2,
    "agente": 4.6, "faz": 5.4,
    "ok": 10.15,
    "booked": 13.9,
    "fechado": 17.4,
    "vinte": 19.9,
    "pt": 23.2, "gratis": 24.75,
    "mark": 27.0,
}
CHIPS = [23.65, 23.85, 24.05, 24.25]     # WhatsApp, iOS, Android, muse.ai
PILL_ROWS = 3
WHOOSH = S[1:8]
RISER = (25.8, 27.0)
