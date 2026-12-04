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
