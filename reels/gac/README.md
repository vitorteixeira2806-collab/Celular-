# GAC: de um franco a 30 milhões

Clipe documental vertical de 1min57 (1080x1920, 30 fps, H.264/AAC, -14 LUFS) sobre a história da GAC
(Guangzhou Automobile Group, 广汽集团), com música original cantada, narração em português do Brasil,
animações e efeitos especiais. Feito para Reels, TikTok e Shorts.

Existe também a **versão horizontal** (1920x1080), para YouTube, notebook e TV: mesma música, narração, dados e tempos,
com todas as cenas remontadas para a tela larga. Fica em `horizontal/`.

Vídeo independente, sem vínculo com a GAC. Narração, música e cenas ilustrativas geradas com IA (avisado na
tela). Os carros são **fotos reais** recortadas e postas num palco de estúdio. Dados até dezembro de 2026.

## Conceito
Uma linha só atravessa o filme: é o batimento cardíaco da empresa. Ela para em 1997, explode na virada da
música, vira onda sonora, rota de voo e arco da China ao Brasil, cai com o prejuízo de 2025 e se remonta no
fim. A moeda de 1 franco da abertura vira 30 milhões de veículos no encerramento. Tudo cai na grade de 120 BPM.

## Arquivos
| Arquivo | O que faz |
|---|---|
| `gac-historia-vertical.srt` | Legendas das duas versões, que têm os mesmos tempos (o vídeo já tem legenda na tela; use só se quiser subir separado) |
| `web/film.js`, `web/film.html` | Cenas, textos, coração 3D, moeda, globo, mapa, contadores e legenda palavra a palavra |
| `web/engine.js`, `web/lib.js` | Motor WebGL2: profundidade, transições, brilho, onda de choque, grão |
| `web/a/*.json` | Tempos das legendas, energia da música quadro a quadro, mapa e créditos |
| `render.cjs`, `shot.cjs` | Renderiza os quadros (`node render.cjs <worker> <total> 0-117`) e tira provas |
| `audio/mix.py`, `audio/synth.py` | Reedita a música na batida, encaixa a voz e sintetiza os efeitos |
| `tools/stage_v.py`, `tools/plates.py`, `tools/cut.py`, `tools/depth.py` | Fotos reais: recorte, palco vertical, profundidade |
| `tools/leg.py` | Casa o texto da narração com o tempo de cada palavra |
| `fin.sh`, `wpp.sh` | Exportação final e cópia leve para WhatsApp |
| `horizontal/cenas_h.js`, `horizontal/build.py` | Cenas da tela larga. `build.py` troca esses blocos no filme vertical e gera `horizontal/web/film.js` |
| `horizontal/tools/` | Palco largo dos carros, fundos, profundidade e limpeza da imagem do robô |
| `horizontal/prova.sh`, `horizontal/render.cjs`, `horizontal/fin.sh`, `horizontal/wpp.sh` | Provas, quadros e exportação da versão horizontal |

Não estão no repositório, por tamanho: imagens (`web/i`), fontes (`web/f`), `web/gsap.min.js`, narração, música e
o vídeo. Os scripts usam caminhos da máquina onde foram feitos.

## Texto para postar
> Por quanto a Peugeot vendeu a parte dela numa fábrica na China? Um franco. 🪙
> No meio daquela crise nasceu a GAC, um grupo que chegou a 30 milhões de veículos (contando os da Honda e da
> Toyota) e que, em dezembro, teve o primeiro carro montado em Goiás, ainda em pré-série.
> Você teria um GAC na garagem?
>
> Vídeo independente, sem vínculo com a marca. Narração, música e cenas ilustrativas feitas com IA.
>
> Fotos reais editadas (Wikimedia Commons): Peugeot 505, Navigator84; Cantão, Tim Wu; Trumpchi GA5, Dinkun Chen;
> Aion Y Plus, LuvsMG481; Hyptec SSR, Peżot; GOVY AirCab, Alexander Migl; Aion ES, Ethan Llamas; Hyptec HT,
> Y.Leclercq; GS4 (foto do Emkoo, nome dele em outros mercados), User3204. Todas CC BY-SA 4.0
> (creativecommons.org/licenses/by-sa/4.0). Aion V: Poprace, CC0.
>
> #GAC #Aion #carroeletrico #carrochines #historiadoscarros

## Fotos
Todas do Wikimedia Commons, feitas no exterior; detalhes podem variar no carro vendido no Brasil. O GS4 vendido
aqui é o Emkoo de outros mercados, por isso a foto é de um Emkoo. São edição: fundo, luz, sombra, reflexo e
placas cobertas. O carro voador sobre Cantão é uma montagem de duas fotos. As cenas adaptadas de fotos
CC BY-SA 4.0 seguem a mesma licença.

| Assunto | Autor | Licença |
|---|---|---|
| [Peugeot 505 na China (abertura)](https://commons.wikimedia.org/wiki/File:Peugeot_505_01_China_2016-04-11.jpg) | Navigator84 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [Cantão à noite, com a Torre](https://commons.wikimedia.org/wiki/File:Canton_Tower_at_Night_20230722.jpg) | Tim Wu | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [Trumpchi GA5](https://commons.wikimedia.org/wiki/File:GAC_TRUMPCHI_GA5.jpg) | Dinkun Chen | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [Aion Y Plus](https://commons.wikimedia.org/wiki/File:2023_GAC_AION_Y_Plus_front.jpg) | LuvsMG481 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [Hyptec SSR](https://commons.wikimedia.org/wiki/File:Hyptec_SSR_front_Pozna%C5%84_Motor_Show_2026.jpg) | Peżot | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [GOVY AirCab](https://commons.wikimedia.org/wiki/File:GAC_GOVY_AirCab_IAA_2025_DSC_1429.jpg) | Alexander Migl | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [Aion V](https://commons.wikimedia.org/wiki/File:Aion_V_II_MY2025_IMG01.jpg) | Poprace | CC0 |
| [Aion ES](https://commons.wikimedia.org/wiki/File:GAC_Aion_ES_Suave_Silver.jpg) | Ethan Llamas | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [Hyptec HT](https://commons.wikimedia.org/wiki/File:GAC_Aion_Hyptec_HT_-_01.jpg) | Y.Leclercq | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [GS4 (Emkoo)](https://commons.wikimedia.org/wiki/File:2022_GAC_Trumpchi_Emkoo.jpg) | User3204 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |

## Fontes principais
Cada frase passou por uma segunda checagem independente. Ressalvas importantes:

- **1 franco:** valor simbólico pelos 22% da Peugeot; além dele, o lado chinês quitou mercadorias devidas à empresa.
- **30 milhões e 2.505.000:** totais do grupo, com os carros das sociedades com Honda e Toyota.
- **18.749 emplacamentos:** soma nossa, 3.636 em 2025 (AUTOO) + 15.113 de janeiro a novembro de 2026.
- **1998 e 1999:** a sociedade com a Honda é de 1998; os 10.000 Accord são de 1999, primeiro ano de produção.
- **Aion UT:** a cena da fábrica é ilustração; o carro de 04/12/2026 é de pré-série, montado na HPE.
- **0 a 100 em 1,9 s:** dado da marca, para as versões de topo do SSR.
- **2025:** o grupo seguiu no vermelho em 2026, então o filme não diz que a crise acabou.
- **GOVY:** criada e incubada dentro da GAC, que desde setembro de 2026 não é mais a maior acionista.
- **Robô:** a imagem é ilustração; o GoMate Mini real é diferente e trabalha em rondas e inspeções.

| Assunto | Fonte |
|---|---|
| 1 franco | http://paper.ce.cn/jjrb/html/2009-02/12/content_52205.htm |
| Dívida em 1997 | http://auto.sina.com.cn/news/2008-09-02/1744406628.shtml |
| Criação do grupo | https://www1.hkexnews.hk/listedco/listconews/sehk/2010/0618/02238_826833/e112.pdf |
| Ônibus de 1954 | https://www.gac.com.cn/cn/about/brand |
| Sociedade com a Honda | https://global.honda/en/newsroom/worldnews/1998/c980507.html |
| Primeiro Accord | https://global.honda/en/newsroom/worldnews/1999/c990326.html |
| Toyota | https://global.toyota/en/detail/273351 |
| Trumpchi | https://www.autohome.com.cn/news/201009/138116.html |
| Divisão elétrica | https://en.wikipedia.org/wiki/GAC_Aion |
| 1 milhão de Aion | https://cnevpost.com/2023/12/28/gac-aion-1-millionth-vehicle-off-line/ |
| Hyptec SSR | https://cnevpost.com/2023/10/09/gac-aion-officially-launches-hyper-ssr/ |
| Recorde de drift | https://www.guinnessworldrecords.com/world-records/702060-fastest-drift-by-an-electric-car |
| GoMate Mini | https://autonews.gasgoo.com/articles/news/wrc-2026-gac-gomate-mini-makes-public-debut-with-tri-folding-design-2090637686170992641 |
| GOVY AirCab | https://www.stdaily.com/web/gdxw/2026-03/20/content_489394.html |
| Controle da GOVY | https://www.nbd.com.cn/articles/2026-09-24/4591457.html |
| Prejuízo de 2025 | https://www.caixinglobal.com/2026-03-30/gac-posts-first-annual-loss-since-2010-102428995.html |
| Recorde de 2023 | https://autonews.gasgoo.com/articles/market-industry/gac-group-surpasses-25-million-unit-mark-in-both-annual-auto-output-sales-in-2023-70030458 |
| Exportação em 2026 | https://auto.ifeng.com/c/8yaPXZM6ShD |
| Estreia no Brasil | https://www.prnewswire.com/br/comunicados-para-a-imprensa/o-plano-de-acao-brasil-lancado-oficialmente-com-cinco-modelos-principais-estreando-simultaneamente-o-gac-inaugura-um-novo-capitulo-na-america-latina-302465408.html |
| Emplacamentos em 2025 | https://www.autoo.com.br/emplacamentos/marcas-mais-vendidas/2025/ |
| Emplacamentos em 2026 | https://revistahg.com.br/2026/12/06/montadoras-chinesas-avancam-no-brasil-byd-e-gwm-mais-que-dobram-vendas/ |
| Primeiro GAC montado no Brasil | https://smabc.org.br/gac-monta-primeiro-carro-no-brasil-e-deve-iniciar-producao-nacional-em-2027/ |
| 30 milhões | https://www.gacgroup.com/en/news/article/the-30-millionth-complete-vehicle-rolls-off-the-line--witness-gac-s-landmark-milestone-alongside-global-customers-365 |
