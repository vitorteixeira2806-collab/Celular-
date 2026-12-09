"""Legendas em pt-BR (.srt) a partir dos tempos de palavra do Whisper (vo_single/take.json).
O texto de cada legenda é escrito à mão (o Whisper erra "Muse", "IA" e "Engrenza");
o número ao lado é quantas palavras do Whisper ela cobre."""
import os
import tl

CUES = [("O Muse, o agente de IA da Meta,", 8), ("chegou ao Brasil.", 3),
        ("E ele não é só um chatbot:", 7), ("você pede e ele faz.", 5),
        ("Ele compara preços e faz compras,", 6), ("mas sempre pede a sua aprovação", 6), ("antes de pagar.", 3),
        ("Planeja viagens:", 2), ("voo, hotel, roteiro e até o jantar.", 7),
        ("Preenche formulários", 2), ("e continua trabalhando", 3), ("mesmo com o app fechado.", 5),
        ("No Brasil, já são", 4), ("mais de 20 parceiros.", 4),
        ("Funciona em português,", 3), ("no WhatsApp, no celular e no site.", 7), ("E é grátis para o dia a dia.", 6),
        ("Siga a Engrenza", 3), ("para mais IA aplicada ao seu negócio.", 8)]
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
