# Revisão — "O Muse chegou ao Brasil"

## Decisões
- Gancho no quadro 0: a arte oficial da Meta (mascote do Muse em Ipanema com a bandeira) e a
  manchete em "adesivos" brancos (contraste garantido sobre o morro).
- Produto real, nunca mockup: as telas são os vídeos oficiais de demonstração da Meta, recortados
  no celular; a cena de compra aproxima no momento do "Allow" (aprovação do usuário).
- Ordem: o que é (agente, não chatbot) → 3 provas reais (compra com aprovação, viagem, formulário
  + continua com o app fechado) → Brasil (+20 parceiros, português, WhatsApp/iOS/Android/muse.ai,
  grátis no dia a dia, 18+) → Engrenza.
- Transições com causa: whip, o azul do "M" vira o mundo da cena seguinte, faixas coloridas (2x),
  mergulho no escuro antes da marca. Câmera no tempo da música e tremida nas pancadas.
- Som: trilha sintetizada a 120 BPM (sem catálogo de música disponível aqui), whooshes alternados
  nos cortes, pops nos selos/chips, um único riser → impacto na marca. Sem "ding".

## Medido
- `hyperframes check`: 0 erros; avisos mantidos: as faixas de nomes dos parceiros atravessam as
  bordas de propósito (letreiro em movimento) e o início dos vídeos é local à cena.
- Arquivo: 1080×1920, 900 quadros, 30,0 s, −14 LUFS, pico −2,6 dBFS. Som medido, não ouvido.

## Limites
- As telas do app estão em inglês (são as demos oficiais dos EUA); o texto em português do vídeo
  explica cada uma. Preços dos planos pagos no Brasil não foram divulgados, então não aparecem.

## Rodada 2: voz natural
- Locução natural em PT-BR, sem acelerar a voz: o vídeo passou de 30 s para 37 s.
- Whisper confirmou as 8 falas; "IA" sai como "i-á" e "Engrenza" com o "En" anasalado
  (o Whisper escreve "Iada"/"e há"/"Ingrenza", jeito brasileiro de falar, não erro).
- Arquivo final: 1110 quadros, 37,0 s, −14 LUFS, pico −2,5 dB; as 8 falas encontradas no MP4
  no tempo previsto (desvio ≤ 1 ms). Aviso mantido: a frase "Antes de pagar…" fica 3,1 s na tela
  (a voz diz o mesmo ao mesmo tempo).

## Rodada 3: mais fluido e natural
- Voz: um take só, do começo ao fim, no lugar de 8 falas coladas. A entonação não "reinicia" a cada
  frase e não há buracos entre as falas. Os cortes de cena caem nas pausas reais da fala (Whisper +
  medição de silêncio), no quadro exato.
- Câmera calma: sem tremidas e sem os "soquinhos" de escala no tempo da música.
- As três demos usam o mesmo celular, parado no mesmo lugar; só a tela, o texto e a cor mudam. A nova
  cor se abre num círculo a partir do celular (azul → amarelo → rosa → escuro dos parceiros), e o
  mesmo gesto leva ao creme de "Em português" e ao escuro da assinatura. As cortinas de faixas saíram.
- Textos saem com desfoque suave (0,2 s) em vez de sumir no corte.
- Trilha mais leve sob a voz: sem palmas e sem semicolcheias de chimbal até a assinatura, arpejo mais
  baixo, só dois acentos graves (Brasil e "ele faz") e um sopro suave em cada troca de cor.
- `hyperframes check`: 0 erros; 1 aviso mantido (início do vídeo da 1ª demo é local à cena).
- Arquivo: 1080×1920, 1056 quadros, 35,2 s, −14 LUFS, pico real −2,5 dB; voz encontrada no MP4 com
  atraso 0 ms (correlação 0,70). Som medido, não ouvido.

## Rodada 4 (v2): correções do briefing
- Telas do celular redesenhadas em código, em português e em reais (as demos oficiais eram em
  inglês e em dólar), com "Tela ilustrativa" embaixo. Texto sempre como camada real.
- "+20": conta de 0 a 20 em 1 s e para; nomes em grade, inteiros, parados por ~1,6 s.
- ENGRENZA entra como palavra inteira; CTA "Baixe grátis em muse.ai"; paleta do briefing.
- Legendas pt-BR em `legendas.srt` (grafia corrigida: Muse, IA, Engrenza).

## Rodada 5 (v3 animada): o que mudou em cada cena (listado antes do render)
Geral: fonte Inter ExtraBold (títulos) e Inter Regular (apoio); paleta azul #0064E0, amarelo
#FFD900, rosa #FF2E7E, verde #00E5A0, claro #F7F7F5, escuro #0B0B1A. Títulos entram palavra por
palavra com mola, no tempo da batida. Troca de cena: zoom 1,05x + desfoque, 12 quadros, com whoosh.
Formas do fundo flutuam devagar em todas as cenas. Sons: pop, whoosh, ding nos checks, carimbo,
tique de digitação, confete. Respiro de 0,8 s na voz depois de "ele faz" para todo texto ficar
legível 1,2 s. Duração: 36,0 s.
1. Praia: palavras entram como adesivos com sombra; pincel amarelo passa atrás de "Brasil.";
   raios de sol girando, grãos de areia subindo; selo sobe de baixo. A foto oficial é uma imagem
   só (o mascote não é recortado), então ela entra com mola e aproxima devagar; mascote, bola e
   bandeira não se mexem separadamente.
2. O "M" se desenha; "Não é só um chatbot." em cinza é riscado de rosa e some; "É um agente:" entra
   em azul com zoom; a caixa "você pede, ele faz." gira -2° e dá um pulinho no "faz".
3. Celular entra inclinado em 3D e endireita com mola; preços deslizam um por um; selo verde do
   menor preço solta confete; "✓ com o seu OK" com brilho e duas balançadas; "Aprovado" pulsa verde.
4. Aviãozinho voa em arco com rastro pontilhado; formas do fundo em parallax; cada item do roteiro
   ganha check como carimbo. (Sem fundo do Japão: o roteiro agora é Salvador, sem foto disponível.)
5. Formulário digita sozinho, uma palavra inteira por vez, com cursor piscando; vira um check verde
   gigante; app fecha e a notificação chega na tela de bloqueio; ao lado do texto, celular desliga
   e engrenagens seguem girando.
6. "+20" com mola e brilho azul; nomes vêm em duas correntes de sentidos opostos e param na grade
   (inteiros, sem corte); confete quando chega em 20; parado ~1,6 s no fim.
7. Pills entram em cascata com quique, depois flutuam e giram de leve; "dia a dia." ganha destaque
   amarelo em pincel que pulsa suave (o texto não pisca).
8. Confete caindo de cima; ENGRENZA entra com zoom e um brilho passa da esquerda para a direita;
   botão "Baixe grátis em muse.ai" pulsa e uma seta aponta para ele; últimos 2 s parados.
