// Rota do avião: curva suave (Catmull-Rom -> Bézier cúbicas) por pontos de
// passagem, amostrada uma vez com tabela de comprimento de arco, para que o
// avião e o rastro andem com velocidade uniforme ao longo da curva.

export type Ponto = {x: number; y: number};

type Segmento = [Ponto, Ponto, Ponto, Ponto];

const bezier = (s: Segmento, t: number): Ponto => {
  const u = 1 - t;
  const a = u * u * u;
  const b = 3 * u * u * t;
  const c = 3 * u * t * t;
  const d = t * t * t;
  return {
    x: a * s[0].x + b * s[1].x + c * s[2].x + d * s[3].x,
    y: a * s[0].y + b * s[1].y + c * s[2].y + d * s[3].y,
  };
};

const catmullRom = (pts: Ponto[]): Segmento[] => {
  const segs: Segmento[] = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)];
    const p1 = pts[i];
    const p2 = pts[i + 1];
    const p3 = pts[Math.min(pts.length - 1, i + 2)];
    segs.push([
      p1,
      {x: p1.x + (p2.x - p0.x) / 6, y: p1.y + (p2.y - p0.y) / 6},
      {x: p2.x - (p3.x - p1.x) / 6, y: p2.y - (p3.y - p1.y) / 6},
      p2,
    ]);
  }
  return segs;
};

export type Rota = {
  comprimento: number;
  /** Ponto e ângulo (graus, 0 = direita) a uma distância s do início. */
  ponto: (s: number) => Ponto & {ang: number};
};

export const criarRota = (pontos: Ponto[], amostrasPorSegmento = 80): Rota => {
  const segs = catmullRom(pontos);
  const xs: number[] = [];
  const ys: number[] = [];
  segs.forEach((s, i) => {
    for (let k = i === 0 ? 0 : 1; k <= amostrasPorSegmento; k++) {
      const p = bezier(s, k / amostrasPorSegmento);
      xs.push(p.x);
      ys.push(p.y);
    }
  });
  const acum: number[] = [0];
  for (let i = 1; i < xs.length; i++) {
    acum.push(acum[i - 1] + Math.hypot(xs[i] - xs[i - 1], ys[i] - ys[i - 1]));
  }
  const comprimento = acum[acum.length - 1];
  const n = xs.length;

  const indice = (s: number) => {
    // busca binária no comprimento acumulado
    let lo = 0;
    let hi = n - 1;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (acum[mid] <= s) lo = mid;
      else hi = mid;
    }
    return lo;
  };

  const ponto = (sBruto: number) => {
    const s = Math.max(0, Math.min(comprimento, sBruto));
    const i = Math.min(n - 2, indice(s));
    const trecho = acum[i + 1] - acum[i] || 1;
    const f = (s - acum[i]) / trecho;
    const x = xs[i] + (xs[i + 1] - xs[i]) * f;
    const y = ys[i] + (ys[i + 1] - ys[i]) * f;
    // tangente suavizada (olha alguns pontos para frente e para trás)
    const a = Math.max(0, i - 3);
    const b = Math.min(n - 1, i + 4);
    const ang = (Math.atan2(ys[b] - ys[a], xs[b] - xs[a]) * 180) / Math.PI;
    return {x, y, ang};
  };

  return {comprimento, ponto};
};
