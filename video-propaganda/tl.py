"""Linha do tempo do anúncio: cenas, locução, palavras temporizadas (legendas)
e eventos de efeito (pancadas, whooshes, flares). Usada por vídeo, trilha e SRT."""
import re

FPS = 30
W, H = 1080, 1920
BPM = 120
BEAT = 0.5
BAR = 2.0

SCENES = [0.0, 5.0, 11.5, 17.5, 25.0, 35.0, 44.5, 51.0]
DUR = 60.0
VO_START = [0.5, 5.3, 11.8, 17.8, 25.3, 35.3, 44.8, 51.6]

# Falas: (texto exibido, início, fim) relativos ao início do clipe. Os intervalos
# vieram da análise de energia de cada arquivo (pausas = pontuação).
VO_LINES = [
    [("A Receita Federal acabou de fazer uma coisa", 0.34, 2.95), ("inédita!", 3.05, 3.89)],
    [("Ela abriu o código da calculadora da reforma tributária.", 0.04, 3.22),
     ("No GitHub.", 3.70, 4.43), ("E de graça!", 4.89, 5.55)],
    [("É código aberto,", 0.20, 1.25), ("licença MIT,", 1.59, 2.80),
     ("e qualquer desenvolvedor pode usar.", 3.23, 5.22)],
    [("Ela calcula os novos tributos:", 0.18, 2.03), ("a CBS,", 2.49, 3.48), ("o IBS", 3.89, 4.84),
     ("e o Imposto Seletivo.", 5.13, 6.53)],
    [("São três repositórios:", 0.12, 1.93), ("um pro regime regular,", 2.35, 3.86),
     ("um pro Simples Nacional,", 4.37, 5.99),
     ("e um que gera o documento da nota de serviço.", 6.41, 9.25)],
    [("Mas atenção:", 0.23, 1.18), ("não é um aplicativo!", 1.58, 3.01),
     ("É o motor oficial de cálculo,", 3.46, 5.41),
     ("feito pra rodar dentro do sistema da sua empresa.", 5.77, 8.80)],
    [("Rode junto do seu ERP", 0.21, 2.15), ("e confira:", 2.29, 3.11), ("mesmo item,", 3.48, 4.32),
     ("mesmo resultado.", 4.32, 5.58)],
    [("Engrenza.", 0.05, 0.58), ("Tecnologia aplicada à indústria,", 0.88, 2.56),
     ("sem enrolação.", 2.72, 3.64), ("Segue a gente pra mais!", 3.99, 5.35)],
]
# como cada sigla foi falada (para pesar a duração das palavras)
SPOKEN = {"MIT": "ême í tê", "CBS": "cê bê ésse", "IBS": "í bê ésse", "ERP": "ê érre pê",
          "GitHub": "guit rab"}


def syllables(word):
    core = re.sub(r"[^\wÀ-ÿ]", "", word)
    sp = SPOKEN.get(core, word).lower()
    return max(len(re.findall(r"[aeiouáéíóúâêôãõàü]+", sp)), 1)


def build_words():
    """[(linha, palavra exibida, início, fim)] em tempo absoluto."""
    out = []
    for li, phrases in enumerate(VO_LINES):
        for text, a, b in phrases:
            ws = text.split()
            wts = [syllables(w) + 0.6 for w in ws]
            tot = sum(wts)
            t = a
            for w, k in zip(ws, wts):
                d = (b - a) * k / tot
                out.append((li, w, VO_START[li] + t, VO_START[li] + t + d))
                t += d
    return out


WORDS = build_words()


def word_t(line, word, nth=0, end=False):
    """Tempo absoluto da palavra (comparação sem pontuação)."""
    clean = lambda s: re.sub(r"[^\wÀ-ÿ]", "", s).lower()
    hits = [w for w in WORDS if w[0] == line and clean(w[1]) == clean(word)]
    w = hits[nth]
    return w[3] if end else w[2]


def phrase_t(line, k):
    text, a, b = VO_LINES[line][k]
    return VO_START[line] + a, VO_START[line] + b


# --------------------------------------------------------------- legendas
CAP_MAXW = 860


def build_chunks(measure):
    """Agrupa palavras em blocos curtos (até ~3 palavras / largura máx) sem cruzar
    frases. measure(texto) -> largura em px."""
    chunks = []
    for li, phrases in enumerate(VO_LINES):
        ws = [w for w in WORDS if w[0] == li]
        k = 0
        for text, a, b in phrases:
            n = len(text.split())
            pw = ws[k:k + n]
            k += n
            cur = []
            for w in pw:
                trial = cur + [w]
                if cur and (len(trial) > 3 or measure(" ".join(x[1] for x in trial)) > CAP_MAXW):
                    chunks.append(cur)
                    cur = [w]
                else:
                    cur = trial
            if cur:
                chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        t0 = c[0][2] - 0.06
        t1 = c[-1][3] + 0.30
        if i + 1 < len(chunks):
            t1 = min(t1, chunks[i + 1][0][2] - 0.06)
        out.append((t0, t1, c))
    return out


# --------------------------------------------------------------- eventos
L = lambda line, k: phrase_t(line, k)[0]

SLAM = {  # pancadas visuais (som de impacto + tremida + onda de choque)
    "inedito": word_t(0, "inédita!"),
    "gratis": L(1, 2),
    "tile1": L(2, 0), "tile2": L(2, 1), "tile3": L(2, 2),
    "cbs": L(3, 1), "ibs": L(3, 2), "is": word_t(3, "Imposto"),
    "strike": word_t(5, "aplicativo!") + 0.35,
    "gear": L(5, 2),
    "check": phrase_t(6, 3)[1] - 0.3,
    "logo": VO_START[7],
}
GITHUB_T = L(1, 1)
NAO_T = L(5, 1)
SISTEMA_T = word_t(5, "dentro")
TYPE_T = [L(4, 1), L(4, 2), L(4, 3)]
TYPE_DUR = 0.75
ITEM_T = L(6, 2)
RESULT_T = L(6, 3)
TAG_T = L(7, 1)
BUTTON_T = L(7, 3)
FLARES = [0.15, SCENES[1], SCENES[7] + 0.45]
WHOOSH = [SCENES[k] for k in (1, 2, 3, 4, 6)]  # cortes com whoosh (F e H têm braam)
BRAAMS = [0.0, SCENES[5]]
DINGS = [SLAM["check"]]
FLASH = [0.15, SCENES[1], SCENES[5], SLAM["gear"], VO_START[7]]
CONFETTI = [SLAM["gratis"], SLAM["check"], VO_START[7] + 0.3]

REPOS = [
    ("01", "calculadora-rtc-regime-regular", "// empresas do regime regular"),
    ("02", "calculadora-rtc-simples-nacional", "// empresas do Simples Nacional"),
    ("03", "calculadora-rtc-gerador-danfse", "// gera o DANFSe, a nota de serviço"),
]


def keystrokes():
    out = []
    for i, (_, name, _) in enumerate(REPOS):
        n = len(name)
        for k in range(n):
            out.append((TYPE_T[i] + k * TYPE_DUR / n, i, k + 1))
    return out


KEYS = keystrokes()


def typed(i, t):
    c = 0
    for kt, li, n in KEYS:
        if li == i and kt <= t:
            c = n
    return c


def scene_at(t):
    i = 0
    for k, s in enumerate(SCENES):
        if t >= s:
            i = k
    return i


if __name__ == "__main__":
    for w in WORDS:
        print(f"{w[0]} {w[2]:6.2f}-{w[3]:6.2f} {w[1]}")
    print(SLAM)
