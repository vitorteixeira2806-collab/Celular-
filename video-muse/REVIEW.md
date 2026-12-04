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
