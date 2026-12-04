import narracao from './narracao.json';

// TODOS os textos que aparecem no vídeo, em pt-BR, num lugar só.
// Regra: nenhuma cena escreve texto visível fora deste arquivo.
// Não traduza, não reescreva e não acrescente texto em inglês.

export const TEXTOS = {
  cena1: {
    titulo: 'O Muse chegou ao Brasil.',
    palavraDestaque: 'Brasil.',
    pilula: 'Novo agente de IA da Meta',
  },
  cena2: {
    logo: 'Muse',
    frase1: 'Não é só um chatbot.',
    frase2: 'É um agente:',
    caixa: 'você pede, ele faz.',
  },
  cena3: {
    titulo: 'Compara preços e compra.',
    apoio: 'Antes de pagar ou mandar um e-mail, ele pede a sua aprovação.',
    // O "✓" é desenhado em SVG (a Inter não tem esse glifo); o texto é "com o seu OK".
    selo: '✓ com o seu OK',
    seloTexto: 'com o seu OK',
  },
  cena4: {
    titulo: 'Planeja viagens.',
    apoio: 'Voo, hotel, roteiro e até reserva do jantar.',
  },
  cena5: {
    titulo: 'Preenche formulários.',
    apoio: 'E segue trabalhando mesmo com o app fechado.',
  },
  cena6: {
    contadorPrefixo: '+',
    contadorFinal: 20,
    contadorRotulo: 'parceiros no Brasil',
    titulo: '+20 parceiros no Brasil',
    apoio: 'E mais marcas em breve.',
    // Nomes escritos como texto (sem reproduzir logotipos de terceiros).
    marcas: [
      'Shopee',
      'Renner',
      'Boticário',
      'Natura',
      'Avon',
      'Carrefour',
      'Magalu',
      'Decolar',
      'CVC',
      'Localiza',
      'Movida',
      'Kavak',
      'Ticketmaster',
    ],
  },
  cena7: {
    titulo: 'Em português.',
    pilulas: ['WhatsApp', 'iOS', 'Android', 'muse.ai'],
    apoio1: 'Grátis para o dia a dia.',
    apoio2: 'Para maiores de 18 anos.',
    apoio: 'Grátis para o dia a dia. Para maiores de 18 anos.',
  },
  cena8: {
    marca: 'ENGRENZA',
    chamada: 'Siga a Engrenza: IA aplicada ao seu negócio.',
    cta: 'Baixe grátis em muse.ai',
    fonte: 'Fonte e imagens: Meta, dez/2026.',
  },
} as const;

// Textos das telas de celular (interface do app, tudo em pt-BR, preços em R$).
// Lojas e pessoas são fictícias de propósito: nada de preço inventado atribuído
// a uma loja real.
export const TELAS = {
  app: {
    nome: 'Muse',
    hora: '9:41',
  },
  cena3: {
    status: 'Comparando preços…',
    pedido: 'Acha um fone sem fio até R$ 300?',
    produto: 'Fone sem fio',
    ofertas: [
      {loja: 'Loja Sol', preco: 'R$ 289,90'},
      {loja: 'Loja Mar', preco: 'R$ 264,90'},
      {loja: 'Loja Céu', preco: 'R$ 239,90'},
    ],
    indiceMaisBarato: 2,
    seloMaisBarato: 'Mais barato',
    pergunta: 'Comprar na Loja Céu por R$ 239,90?',
    aprovar: 'Aprovar',
    recusar: 'Agora não',
  },
  cena4: {
    status: 'Planejando sua viagem…',
    destino: 'Rio – Salvador',
    datas: '12 a 14 de dezembro',
    itens: [
      {titulo: 'Voo', detalhe: 'Sexta, 8h10, ida e volta'},
      {titulo: 'Hotel', detalhe: '2 noites no Rio Vermelho'},
      {titulo: 'Roteiro', detalhe: 'Pelourinho e Farol da Barra'},
      {titulo: 'Jantar', detalhe: 'Sexta, 20h, mesa para 2'},
    ],
  },
  cena5: {
    status: 'Preenchendo para você…',
    formulario: 'Cadastro',
    campos: [
      {rotulo: 'Nome completo', valor: 'Ana Souza'},
      {rotulo: 'E-mail', valor: 'ana.souza@exemplo.com'},
      {rotulo: 'Cidade', valor: 'Rio de Janeiro'},
      {rotulo: 'Nascimento', valor: '12/03/1994'},
    ],
    enviar: 'Enviar',
    enviado: 'Enviado!',
    notificacao: 'Muse: formulário enviado.',
  },
} as const;

// Narração em pt-BR (voz sintética): o texto falado fica em narracao.json,
// lido também pelo gerador de áudio (audio/build_audio.py).
export const NARRACAO = narracao as ReadonlyArray<{cena: number; texto: string}>;
