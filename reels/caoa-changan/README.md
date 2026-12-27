# CAOA Changan: duas histórias, uma só estrada

Documentário curto de 3min52 (1920x1080, 30 fps, H.264/AAC, -14 LUFS) sobre a história da CAOA Changan,
com narração em português do Brasil, trilha original, animações e efeitos.

Vídeo independente, sem vínculo com a CAOA ou a Changan. Narração, trilha e cenas geradas com IA
(avisado na tela). Os carros são imagens ilustrativas, não fotos dos modelos reais.

## Conceito
Duas linhas de luz: âmbar é a CAOA, azul é a Changan. Correm separadas, se cruzam em 2019, viram uma marca
em 2025 e terminam como as faixas de uma mesma estrada. O carro que nunca foi entregue em 1979 se desfaz em
partículas na abertura e se reconstrói em Campina Grande, 47 anos depois.

## Arquivos
| Arquivo | O que faz |
|---|---|
| `caoa-changan.srt` | Legendas sincronizadas (subir junto com o vídeo) |
| `web/engine.js` | Motor WebGL2: profundidade, transições, partículas, brilho, onda de choque, VHS, grão |
| `web/film.js`, `web/film.html`, `web/lib.js` | Cenas, textos, linha do tempo e gráficos |
| `render.cjs` | Renderiza os quadros: `node render.cjs <worker> <total> 0-232` |
| `sfx.py`, `master.sh` | Efeitos sonoros sintetizados, mixagem e masterização |
| `srt.py` | Gera a legenda a partir do roteiro e dos tempos em `audio/tl.json` |
| `depth.py` | Mapa de profundidade das imagens (efeito 3D) |
| `mux.sh` | Junta quadros e som: `./mux.sh saida.mp4 19 medium` |

Não estão no repositório, por tamanho: imagens (`web/i`), clipes (`web/clips`), fontes (`web/f`),
`web/gsap.min.js`, narração, trilha e o vídeo final. As mídias geradas ficam na biblioteca Higgsfield, por exemplo:

| Mídia | Job |
|---|---|
| Trilha | `d5ea38e4-bf36-458e-915e-ed16d1bd8521` |
| Avatr 11 (ilustrativa) | `f6b6b406-92b0-402e-b3cb-fade1c12ebcd` |
| UNI-T saindo da fábrica, imagem e clipe | `697cfedb-e60e-44e7-b4e7-7907b318d4be`, `745b9684-b32e-491c-a842-ba6f2c321759` |
| CS75 na estrada, imagem e clipe | `d5975d62-03d9-43f5-b013-fe023b24389f`, `afd664d8-e17e-44b0-af5a-f179dd2535cb` |
| CS55 plug-in flex | `517b3304-1f25-4408-9833-dbe4b2d0b1dd` |

## Fontes principais
Dados consultados até dezembro de 2026, em trechos de busca (as páginas não puderam ser abertas uma a uma).
Antes de uso comercial, vale reconferir na fonte.

| Fato | Fonte |
|---|---|
| Ford Landau, 1979, Campina Grande; Renault, Subaru, Hyundai | https://caoa.com.br/historia |
| Fábrica de Anápolis, 2007 | https://caoa.com.br/fabrica/fabrica-de-anapolis |
| Oficina de canhões, 1862 | http://cpc.people.com.cn/n/2012/1121/c87228-19644889.html |
| Mudança para Chongqing, mais de 4.300 t | https://www.chinanews.com.cn/cul/2012/11-22/4348916.shtml |
| Primeiros veículos Changan, 1984 | https://finance.sina.com.cn/roll/2024-11-19/doc-incwqvpq2883113.shtml |
| Chana no Brasil, 2006 | https://exame.com/marketing/chana-motors-muda-nome-para-changan/ |
| Conversas em Chongqing, 2019 | https://www.autodata.com.br/noticias/2025/11/24/caoa-produz-o-ultimo-hr-e-encerra-etapa-hyundai-em-anapolis/97309/ |
| Morte do fundador, 14/08/2021 | https://www.infomoney.com.br/negocios/morre-carlos-alberto-de-oliveira-andrade-fundador-do-grupo-caoa/ |
| Acordo no Salão do Automóvel, 20/11/2025 | https://www.autodata.com.br/noticias/2025/11/20/caoa-e-changan-selam-parceria/97271/ |
| Avatr 11: 585 cv, 0 a 100 em 3,9 s | https://avatr.caoachangan.com.br/novos/avatr-11 |
| R$ 5 bilhões, 42 para 209 robôs, 26/03/2026 | https://www.autodata.com.br/noticias/2026/03/26/com-changan-caoa-investe-mais-r-5-bilhoes/101369/ |
| Loja em Campina Grande, maio de 2026 | https://blogdomiltonfigueiredo.com.br/noticias/geral/caoa-inaugura-concessionaria-da-changan-em-campina-grande |
| CS55 plug-in flex | https://mecanicaonline.com.br/2026/09/caoa-changan-cs55-estreia-phev-flex-de-286-cv-por-r-189-990/ |
| 11.335 emplacamentos, jan. a nov. de 2026 | https://www.fenabrave.org.br/portal/files/2026_11_02.pdf |
| Metas para 2027 | https://www.autodata.com.br/noticias/2026/11/11/caoa-changan-prepara-oito-lancamentos-e-expansao-no-brasil-em-2027/139965/ |
