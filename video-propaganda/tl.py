"""Linha do tempo do anúncio: cenas, locução, palavras temporizadas (legendas)
e eventos de efeito (pancadas, whooshes, flares). Usada por vídeo, trilha e SRT."""
import re

FPS = 30
W, H = 1080, 1920
BPM = 120
BEAT = 0.5
BAR = 2.0

SCENES = [0.0, 4.5, 10.5, 16.5, 23.0, 32.0, 40.5, 47.0]
DUR = 56.0
VO_START = [0.8, 4.85, 10.85, 16.85, 23.35, 32.35, 40.85, 47.6]

# Falas: (texto exibido, início, fim) relativos ao início do clipe. Os intervalos
# vieram da análise de energia de cada arquivo (pausas = pontuação).
VO_LINES = [
    [("A Receita Federal acaba de fazer algo", 0.10, 2.28), ("inédito.", 2.37, 3.08)],
    [("Abriu o código da calculadora da reforma tributária.", 0.07, 3.25),
     ("No GitHub.", 3.39, 4.10), ("De graça.", 4.31, 4.92)],
    [("Código aberto,", 0.08, 0.98), ("licença MIT,", 1.17, 2.56),
     ("pronto para qualquer desenvolvedor.", 2.73, 4.51)],
    [("Ela calcula os novos tributos:", 0.06, 1.82), ("CBS,", 1.92, 3.01), ("IBS", 3.19, 3.85),
     ("e o Imposto Seletivo.", 4.00, 5.21)],
    [("São três repositórios:", 0.07, 1.62), ("um para o regime regular,", 1.76, 3.07),
     ("um para o Simples Nacional,", 3.33, 4.77),
     ("e um que gera o documento da nota de serviço.", 5.15, 7.52)],
    [("Mas atenção:", 0.08, 0.84), ("não é um aplicativo.", 0.99, 2.30),
     ("É o motor oficial de cálculo,", 2.46, 4.10),
     ("feito para rodar dentro do sistema da sua empresa.", 4.10, 7.19)],
    [("Rode junto do seu ERP", 0.04, 1.92), ("e confira.", 2.17, 2.88), ("Mesmo item,", 3.14, 4.02),
     ("mesmo resultado.", 4.30, 5.42)],
    [("Engrenza.", 0.05, 0.84), ("Tecnologia aplicada à indústria,", 1.06, 3.20),
     ("sem enrolação.", 3.40, 4.30), ("Siga para mais.", 4.58, 5.59)],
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

SLAM = {  # pancadas visuais (som de impacto + tremida + aberração cromática)
    "inedito": word_t(0, "inédito."),
    "gratis": L(1, 2),
    "tile1": L(2, 0), "tile2": L(2, 1), "tile3": L(2, 2),
    "cbs": L(3, 1), "ibs": L(3, 2), "is": word_t(3, "Imposto"),
    "strike": word_t(5, "aplicativo.") + 0.3,
    "gear": L(5, 2),
    "check": phrase_t(6, 3)[1] - 0.25,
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
FLARES = [0.25, 4.5, 47.45]
WHOOSH = [4.5, 10.5, 16.5, 23.0, 40.5]       # cortes com whoosh (32 e 47 têm braam)
BRAAMS = [0.0, 32.0]
DINGS = [SLAM["check"]]
FLASH = [0.25, 4.5, 32.0, 34.75, 47.6]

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
