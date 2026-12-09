"""Legendas em pt-BR (.srt) a partir dos tempos de palavra do Whisper (vo/take.json).
O texto de cada legenda é escrito à mão (o Whisper erra "Engrenza", "CBS" e "6x1");
o número ao lado é quantas palavras do Whisper ela cobre."""
import os
import tl

CUES = [("Quem está no Simples Nacional,", 5), ("calma: o Simples não acabou.", 5),
        ("A guia única e o limite", 6), ("de R$ 4,8 milhões por ano continuam.", 6),
        ("Mas três mudanças chegam", 4), ("em menos de um mês.", 5),
        ("Um: no dia 16 de dezembro,", 6), ("começa o fim da escala 6x1.", 8),
        ("A jornada cai de 44 para 42 horas,", 8), ("com duas folgas por semana", 5), ("e sem reduzir o salário.", 5),
        ("Dois: em 1º de janeiro,", 5), ("PIS e Cofins viram um imposto só:", 7), ("a CBS.", 3),
        ("No Simples, a sua guia não muda.", 7), ("Mas a empresa que compra de você", 7), ("abate menos crédito.", 3),
        ("Três: o imposto passa a ser cobrado", 7), ("quando a nota é emitida.", 5),
        ("Vendeu em dez vezes?", 4), ("Paga o imposto inteiro", 4), ("no mês da venda.", 4),
        ("Siga a Engrenza", 3), ("e prepare a sua empresa para 2027.", 7)]
assert sum(n for _, n in CUES) == len(tl.WORDS), (sum(n for _, n in CUES), len(tl.WORDS))


def ts(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main(path):
    out, i = [], 0
    spans = []
    for text, n in CUES:
        spans.append((tl.VO_START + tl.WORDS[i]["start"], tl.VO_START + tl.WORDS[i + n - 1]["end"], text))
        i += n
    for j, (a, b, text) in enumerate(spans):
        nxt = spans[j + 1][0] if j + 1 < len(spans) else tl.DUR
        b = min(max(b + 0.25, a + 1.0), nxt - 0.04)
        out.append(f"{j + 1}\n{ts(a)} --> {ts(b)}\n{text}\n")
    open(path, "w", encoding="utf-8").write("\n".join(out))
    print("legendas:", path, len(spans))


if __name__ == "__main__":
    main(os.path.join(tl.HERE, "legendas.srt"))
