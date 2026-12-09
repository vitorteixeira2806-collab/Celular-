# Revisão — Engrenza: Receita Federal abre o código (versão HyperFrames)

## Decisões criativas
- Refeito em HyperFrames (HTML + GSAP), com a mesma locução, trilha e linha do tempo da
  versão Python (`../video-propaganda/tl.py`), agora alinhada palavra a palavra pelo Whisper.
- Direção (skills Impeccable + Taste + regras do HyperFrames): um campo de cor chapado e forte
  por cena (laranja, escuro, papel, amarelo, verde-terminal, vermelho → escuro com âmbar, azul,
  escuro), tipografia grande em Space Grotesk; JetBrains Mono só no que é código (repositório,
  terminal) ou impresso (recibo). Sem rótulos acima de títulos, sem numeração decorativa, sem fios,
  marcas de corte, gradientes ou brilho de enfeite.
- A ideia vem do assunto: o cartão do repositório, o texto real da licença MIT, as siglas
  CBS/IBS/IS em tamanho de pôster, o terminal digitando os 3 repositórios, "mesmo item, mesmo
  resultado" como dois recibos idênticos, a engrenagem (Engrenza) como o motor de cálculo.
- Uma entrada diferente por cena e transições com causa: a faixa "Inédito." vira o fundo escuro;
  whip vertical; inundação de cor (amarelo sobe); zoom através do "IS"; corte com mergulho;
  inundação circular a partir da engrenagem; íris azul; nome letra a letra só na assinatura.
- Zona segura dos apps verticais respeitada (x 120–888, 780 abaixo de y 840; y 288–1248);
  legendas acima de y 1248; o quadro 0 já é a capa com a manchete.

## O que foi medido
- `hyperframes check`: 0 erros de lint, runtime, layout, contraste, movimento e áudio.
- Avisos mantidos de propósito:
  - `composition_file_too_large` / `timeline_track_too_dense` em `caps.html`: as legendas ficam
    num host único (regra das legendas do HyperFrames).
  - `line_unread` na descrição do IS (1,56 s contra 1,72 s): a legenda repete a informação e
    estender mais empurraria a transição de zoom.
- O som foi medido (−14 LUFS, pico real −2,5 dBTP, voz ≥ 7,5 dB acima da música), não ouvido.

## Mais fraco / próximo passo
- Cena dos recibos: as barras são abstratas (não há valores reais para mostrar sem inventar).
- A pausa de 0,45 s antes da logo (silêncio dramático) deixa um quadro escuro proposital.

## Rodada 2: "mais animado, mais efeitos e cores" (pedido do cliente)
O pedido explícito vence as regras de contenção da Taste/Impeccable (a própria Impeccable:
"the brief wins"). Adicionado, tudo determinístico:
- câmera viva: soquinho a cada batida (120 BPM) nas partes com ritmo, mais forte no 1º tempo
  do compasso; tremida amortecida em cada pancada (técnica do componente `camera-shake`);
- formas coloridas por cena (círculos, quadrados, anéis, triângulo, faixas, barras do logo)
  entrando com mola, girando ou pulsando por compasso, sempre fora das áreas de texto;
- palavra gigante tom sobre tom deslizando ao fundo (técnica do `mk-emphasis-type`);
- confete multicolorido em "De graça", no check e na logo (técnica do `confetti`);
- flashes coloridos nas pancadas;
- cortina de faixas rosa/amarelo/ciano em três cortes (camada `wipes`);
- legenda com a palavra ativa trocando de cor a cada palavra.
Os componentes originais do catálogo ficaram em `../video-hf-ref/registry-components/`
como referência (puxam GSAP de CDN, por isso não entram no render).
Avisos novos mantidos: textos saem 1–5 px da borda segura só nos quadros do soquinho de câmera.
