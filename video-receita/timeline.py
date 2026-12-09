"""Linha do tempo única, usada pelo vídeo (video.py) e pela trilha (music.py).

120 BPM: 1 tempo = 0,5 s, 1 compasso = 2 s. Todos os cortes caem em compasso.
"""

FPS = 30
DUR = 36.0
W, H = 1080, 1920
BPM = 120
BEAT = 60.0 / BPM          # 0,5 s
BAR = 4 * BEAT             # 2 s

# (início, fim) de cada cena, em segundos
SCENES = [(0, 4), (4, 10), (10, 16), (16, 22), (22, 26), (26, 30), (30, 36)]
CUTS = [4, 10, 16, 22, 26, 30]
EXIT = 0.32                # saída nos últimos 0,32 s de cada cena

# Trilha
INTRO_END = 4.0            # 0-4: só pad + pluck abafado
PLUCK_IN = 2.0
RISERS = [(2.0, 4.0), (24.0, 26.0)]
IMPACTS = [4.0, 26.0]
FULL_HATS = 10.0           # 16 avos + clap a partir daqui
BREAK = (22.0, 26.0)       # sem bumbo e sem baixo
FADE = (34.0, 36.0)
WHOOSH = [10.0, 16.0, 22.0, 30.0]

# Cena 2: selos, um por batida
PILL_TIMES = [6.0, 6.5, 7.0]

# Cena 3: linhas dos tributos, uma por segundo; barra azul salta a cada batida
ROW_TIMES = [11.0, 12.0, 13.0]
BAR_JUMP_START = 14.0

# Cena 4: digitação no terminal
TYPE_START = 16.7
TYPE_GAP = 1.55
TYPE_DUR = 0.75
REPOS = [
    ("01", "calculadora-rtc-regime-regular", "// empresas do regime regular"),
    ("02", "calculadora-rtc-simples-nacional", "// empresas do Simples Nacional"),
    ("03", "calculadora-rtc-gerador-danfse", "// gera o DANFSe, a nota de serviço"),
]


def line_start(i):
    return TYPE_START + i * TYPE_GAP


def keystrokes():
    """[(tempo, linha, nº de caracteres visíveis depois da tecla)]"""
    out = []
    for i, (_, name, _) in enumerate(REPOS):
        n = len(name)
        for k in range(n):
            out.append((line_start(i) + k * TYPE_DUR / n, i, k + 1))
    return out


KEYS = keystrokes()


def typed_chars(i, t):
    """Quantos caracteres da linha i estão visíveis no tempo t."""
    c = 0
    for kt, li, n in KEYS:
        if li == i and kt <= t + 1e-9:
            c = n
    return c


# Cena 6: check verde
CHECK_T = 27.7
# Cena 7: botão da assinatura
BUTTON_T = 32.0
DINGS = [CHECK_T, BUTTON_T]
FADE_BLACK = 0.6
