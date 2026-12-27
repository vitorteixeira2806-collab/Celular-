# CAOA Changan: duas histórias, uma só estrada

Documentário curto de 3min52 (1920x1080, 30 fps, H.264/AAC, -14 LUFS) sobre a história da CAOA Changan,
com narração em português do Brasil, trilha original, animações e efeitos.

Vídeo independente, sem vínculo com a CAOA ou a Changan. Narração, trilha e cenas históricas geradas com IA
(avisado na tela). Avatr 11, UNI-T, CS75 e CS55 aparecem em **fotos reais**, recortadas e postas num palco de
estúdio (o que foi editado está em "Fotos dos carros"). Dados até dezembro de 2026.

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
| `stage.py`, `cut.py` | Fotos reais: recorte do carro (BiRefNet, licença MIT) e montagem do palco |
| `depth.py` | Mapa de profundidade das imagens (efeito 3D) |
| `mux.sh` | Junta quadros e som: `./mux.sh saida.mp4 19 medium` |

Não estão no repositório, por tamanho: as demais imagens (`web/i`; só as cinco cenas de carro estão), clipes (`web/clips`), fontes (`web/f`),
`web/gsap.min.js`, narração, trilha e o vídeo final. As mídias geradas ficam na biblioteca Higgsfield, por exemplo:

| Mídia | Job |
|---|---|
| Trilha | `d5ea38e4-bf36-458e-915e-ed16d1bd8521` |

## Fotos dos carros
Todas do Wikimedia Commons, feitas no exterior; detalhes podem variar no carro vendido no Brasil. O UNI-T é o
reestilizado de 2023, com a frente mais próxima da brasileira entre as fotos encontradas. O CS55 é um CS55 Plus
exposto na Polônia, sem indicação da motorização.

O carro é o da foto. São edição: fundo, luz, sombra, reflexo, LEDs acesos, placa do Avatr coberta, vidros do
UNI-T e do CS75 escurecidos e a roda dianteira do CS55, que estava atrás de um totem de feira e foi refeita com a
roda traseira da mesma foto.

| Carro | Foto | Autor | Licença |
|---|---|---|---|
| Avatr 11 | [Moscow, Avatr 11 white, July 2026 01](https://commons.wikimedia.org/wiki/File:Moscow,_Avatr_11_white,_July_2026_01.jpg) | Retired electrician | CC0 |
| UNI-T (dois enquadramentos) | [2023 Chang'an UNI-T, front 8.17.23](https://commons.wikimedia.org/wiki/File:2023_Chang%27an_UNI-T,_front_8.17.23.jpg) | Kevauto | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| CS75 | [Changan CS75 Plus IV 001](https://commons.wikimedia.org/wiki/File:Changan_CS75_Plus_IV_001.jpg) | JustAnotherCarDesigner | CC0 |
| CS55 | [Changan CS55 Plus front Poznań Motor Show 2026](https://commons.wikimedia.org/wiki/File:Changan_CS55_Plus_front_Pozna%C5%84_Motor_Show_2026.jpg) | Peżot | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |

As fotos do UNI-T e do CS55 exigem crédito e link da licença, e as cenas adaptadas delas (`web/i/r2_*`, `r4_*` e
`r5_*`) ficam sob a mesma CC BY-SA 4.0. O vídeo já traz crédito e endereço da licença; na descrição, usar:

> Fotos editadas, do Wikimedia Commons. UNI-T: Kevauto (https://commons.wikimedia.org/wiki/File:2023_Chang%27an_UNI-T,_front_8.17.23.jpg).
> CS55: Peżot (https://commons.wikimedia.org/wiki/File:Changan_CS55_Plus_front_Pozna%C5%84_Motor_Show_2026.jpg).
> Ambas CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/); as cenas adaptadas seguem a mesma licença.
> Avatr 11: Retired electrician; CS75: JustAnotherCarDesigner; ambas CC0.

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
