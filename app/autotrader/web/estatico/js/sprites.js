// Sprites desenhados por calculo, nao por imagem: nada para baixar, nada para faltar no
// instalador, e qualquer cor sai de graca. O robo e uma esfera iluminada de verdade: cada
// pixel pega o tom pela curvatura, com a luz fixa no cenario.
//
// Por que nenhuma direcao e espelhada: se a gente espelhasse a vista da direita para fazer a
// da esquerda, a luz viraria junto e o robo apareceria iluminado do lado errado ao andar.
// Entao cada direcao e desenhada de novo, com a luz parada. E o que o Habbo faz.
(function () {
  "use strict";

  const L = 38, A = 56;                 // tamanho do sprite, em pixels de desenho
  const CX = 19;
  const Y_CAB = 21, RCX = 14.0, RCY = 12.0;
  const Y_COR = 39, RBX = 8.5, RBY = 7.5;
  const Y_PE = 48;

  const LUZ = (function () {
    const v = [-0.54, -0.74, 0.38];
    const n = Math.hypot(v[0], v[1], v[2]);
    return [v[0] / n, v[1] / n, v[2] / n];
  })();

  // por direcao: visor dx, encolhimento, mostra rosto, orelha esq, orelha dir, antena dx
  const DIRS = [
    [0, 0, true, true, true, 0], [4, 3, true, true, false, 2],
    [8, 8, true, false, false, 4], [11, 13, false, false, false, 3],
    [0, 0, false, false, false, 0], [-11, 13, false, false, false, -3],
    [-8, 8, true, false, false, -4], [-4, 3, true, false, true, -2],
  ];
  const BOB = [0, -1, 0, -1], PE_A = [0, 2, 0, -2], PE_B = [0, -2, 0, 2];

  function hx(s) {
    const n = parseInt(s.slice(1), 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  function mix(c, f) {
    return f >= 0
      ? c.map(v => Math.round(v + (255 - v) * f))
      : c.map(v => Math.round(v * (1 + f)));
  }
  function tons(c) {
    return [mix(c, -0.52), mix(c, -0.30), mix(c, -0.12), c, mix(c, 0.22), mix(c, 0.44)];
  }

  // grade com profundidade: quem tem z maior fica por cima, como o pintor faria
  function Grade() { this.cor = new Array(L * A).fill(null); this.z = new Float32Array(L * A).fill(-1e9); }
  Grade.prototype.por = function (x, y, c, z) {
    x = x | 0; y = y | 0;
    if (x < 0 || x >= L || y < 0 || y >= A || !c) return;
    const i = y * L + x;
    if (z >= this.z[i]) { this.cor[i] = c; this.z[i] = z; }
  };
  Grade.prototype.tem = function (x, y) {
    return x >= 0 && x < L && y >= 0 && y < A && this.cor[y * L + x] !== null;
  };

  function elipsoide(g, cx, cy, rx, ry, pal, z) {
    for (let y = Math.floor(cy - ry); y <= Math.ceil(cy + ry); y++) {
      for (let x = Math.floor(cx - rx); x <= Math.ceil(cx + rx); x++) {
        const dx = (x - cx + 0.5) / rx, dy = (y - cy + 0.5) / ry;
        const q = dx * dx + dy * dy;
        if (q > 1.0) continue;
        const nz = Math.sqrt(Math.max(0, 1 - q));
        let lam = dx * LUZ[0] + dy * LUZ[1] + nz * LUZ[2];
        lam = Math.max(0, Math.min(0.999, (lam + 0.12) / 0.78));
        g.por(x, y, pal[Math.floor(lam * pal.length)], z);
      }
    }
  }

  // red corta os cantos; com lado de 3 ou menos fica em 0, senao a forma vira uma cruz
  function bloco(g, x0, y0, w, h, cor, z, red) {
    red = red || 0;
    if (w <= 3 || h <= 3) red = 0;
    for (let y = y0; y < y0 + h; y++) {
      const d = Math.min(y - y0, y0 + h - 1 - y), c = Math.max(0, red - d);
      for (let x = x0 + c; x < x0 + w - c; x++) g.por(x, y, cor, z);
    }
  }

  function desenharRobo(corHex, direcao, quadro, estado) {
    const g = new Grade();
    const base = hx(corHex);
    const P = tons(base), met = tons(hx("#8a98bc")), metE = tons(hx("#5d6a8c"));
    const aceso = !estado || estado.aceso !== false;
    // desligado: o robo fica apagado e os olhos somem. E a leitura mais rapida do estado.
    const olho = aceso ? mix(base, 0.70) : mix(base, -0.45);
    const led = estado && estado.led ? hx(estado.led) : [255, 108, 96];
    const fundoEscuro = mix(base, -0.78);
    const vidro = [11, 14, 22];
    const d = DIRS[((direcao % 8) + 8) % 8];
    const vdx = d[0], enc = d[1], rosto = d[2], orE = d[3], orD = d[4], adx = d[5];
    const q = ((quadro % 4) + 4) % 4;
    const bob = BOB[q], pa = PE_A[q], pb = PE_B[q];

    for (let y = A - 6; y < A - 1; y++)                      // sombra no chao, nao sobe com o bob
      for (let x = 0; x < L; x++)
        if (Math.abs(x - CX) / 11 + Math.abs(y - (A - 3.5)) / 2.5 <= 1) g.por(x, y, [18, 21, 34], -1);

    elipsoide(g, 14 + pa, Y_PE + bob, 4.0, 2.6, metE, 1);    // pes
    elipsoide(g, 24 + pb, Y_PE - 2 + bob, 4.0, 2.6, metE, 1);
    bloco(g, 11 + pa, Y_PE + 1 + bob, 6, 1, [26, 31, 46], 1.1);
    bloco(g, 21 + pb, Y_PE - 1 + bob, 6, 1, [26, 31, 46], 1.1);

    elipsoide(g, 10 - (pa >> 1), Y_COR - 1 + bob, 3.0, 4.2, P, 1.5);   // bracos
    elipsoide(g, 28 - (pb >> 1), Y_COR - 3 + bob, 3.0, 4.2, P, 1.5);

    elipsoide(g, CX, Y_COR + bob, RBX, RBY, P, 2);           // corpo
    [[11, Y_COR - 3], [27, Y_COR - 5]].forEach(function (j) {          // juntas do ombro
      bloco(g, j[0], j[1] + bob, 3, 3, metE[1], 2.15);
      g.por(j[0] + 1, j[1] + 1 + bob, met[4], 2.16);
    });
    for (let x = 11; x < 28; x++) {                          // faixa de acento
      const t = (x - CX) / RBX;
      if (Math.abs(t) >= 1) continue;
      const y = Y_COR + 4 + bob - Math.floor(2.4 * Math.sqrt(1 - t * t));
      if (g.tem(x, y)) g.por(x, y, mix(base, -0.44), 2.45);
    }

    if (rosto) {                                             // tela do peito
      bloco(g, 15, Y_COR - 3 + bob, 8, 6, fundoEscuro, 2.3, 2);
      bloco(g, 16, Y_COR - 2 + bob, 6, 4, [32, 40, 58], 2.35, 1);
      const sobe = estado && estado.perdendo ? [2, 1, 1, 0] : [0, 1, 1, 2];
      for (let i = 0; i < 4; i++) {
        g.por(17 + i, Y_COR + bob - sobe[i], olho, 2.4);
        g.por(17 + i, Y_COR + 1 + bob - sobe[i], mix(olho, -0.45), 2.39);
      }
      if (aceso) g.por(22, Y_COR - 2 + bob, led, 2.43);
    } else {
      bloco(g, 15, Y_COR - 2 + bob, 8, 7, metE[2], 2.3, 2);  // de costas: mochila
      bloco(g, 17, Y_COR + bob, 4, 1, met[4], 2.35);
      bloco(g, 17, Y_COR + 2 + bob, 4, 1, met[4], 2.35);
    }

    bloco(g, 15, Y_CAB + 9 + bob, 8, 3, met[1], 2.5);        // colarinho com parafusos
    bloco(g, 16, Y_CAB + 9 + bob, 6, 1, met[4], 2.55);
    g.por(15, Y_CAB + 10 + bob, met[5], 2.56);
    g.por(22, Y_CAB + 10 + bob, met[5], 2.56);

    elipsoide(g, CX, Y_CAB + bob, RCX, RCY, P, 3);           // cabeca
    [[11, -7], [12, -7], [13, -7], [11, -6], [12, -6], [12, -8]].forEach(function (p) {
      if (g.tem(p[0], Y_CAB + p[1] + bob)) g.por(p[0], Y_CAB + p[1] + bob, P[5], 3.2);
    });
    const gx = vdx <= 0 ? 27 : 9;                            // grelha de ventilacao
    for (let i = 0; i < 3; i++) bloco(g, gx, Y_CAB + 5 + bob + i * 2, 4, 1, mix(base, -0.62), 3.3);
    if (orE) {
      elipsoide(g, 7, Y_CAB + 1 + bob, 3.2, 4.2, met, 2.9);
      bloco(g, 6, Y_CAB + bob, 3, 3, [30, 36, 52], 2.95);
      g.por(7, Y_CAB + 1 + bob, olho, 2.96);
    }
    if (orD) {
      elipsoide(g, 31, Y_CAB + 1 + bob, 3.2, 4.2, met, 2.9);
      bloco(g, 30, Y_CAB + bob, 3, 3, [30, 36, 52], 2.95);
      g.por(31, Y_CAB + 1 + bob, olho, 2.96);
    }

    if (rosto) {
      const lv = 22 - enc, off = vdx + (enc >> 1);
      bloco(g, 8 + off, Y_CAB - 2 + bob, lv, 11, fundoEscuro, 3.4, 4);
      bloco(g, 9 + off, Y_CAB - 1 + bob, lv - 2, 9, vidro, 3.45, 3);
      bloco(g, 10 + off, Y_CAB + bob, Math.max(2, 7 - enc), 2, [30, 38, 56], 3.5, 1);
      if (enc < 6) {
        bloco(g, 12 + vdx, Y_CAB + 2 + bob, 5, 4, olho, 3.6, 1);
        bloco(g, 21 + vdx - enc, Y_CAB + 2 + bob, 5, 4, olho, 3.6, 1);
      } else {
        bloco(g, 15 + vdx, Y_CAB + 2 + bob, 5, 4, olho, 3.6, 1);
      }
    } else {
      bloco(g, 13, Y_CAB + 1 + bob, 12, 5, mix(base, -0.42), 3.4, 2);
      for (let i = 0; i < 3; i++) bloco(g, 15 + i * 3, Y_CAB + 2 + bob, 2, 3, mix(base, -0.62), 3.45);
    }

    const topo = Y_CAB - Math.floor(RCY) + bob;              // antena
    bloco(g, CX - 2, topo + 1, 5, 2, met[1], 3.9);
    g.por(CX - 1, topo + 1, met[4], 3.95);
    for (let i = 0; i < 6; i++) g.por(CX + Math.floor(adx * i / 6), topo - i, metE[3], 4);
    const bx = CX + adx;
    bloco(g, bx - 1, topo - 7, 2, 2, aceso ? mix(base, 0.30) : mix(base, -0.5), 4.1);
    if (aceso) g.por(bx - 1, topo - 7, mix(base, 0.62), 4.13);

    // Contorno. A foto dos pixels cheios vem ANTES de desenhar qualquer borda: se a gente
    // olhasse a grade viva, cada pixel de contorno viraria pixel cheio e geraria o proximo,
    // em cascata, ate pintar o sprite inteiro de escuro.
    const cheios = new Uint8Array(L * A);
    for (let i = 0; i < L * A; i++) if (g.cor[i] !== null) cheios[i] = 1;
    const vizinhos = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    for (let y = 0; y < A; y++) {
      for (let x = 0; x < L; x++) {
        if (!cheios[y * L + x]) continue;
        for (let k = 0; k < 4; k++) {
          const nx = x + vizinhos[k][0], ny = y + vizinhos[k][1];
          if (nx < 0 || nx >= L || ny < 0 || ny >= A) continue;
          if (cheios[ny * L + nx]) continue;
          g.por(nx, ny, (vizinhos[k][0] < 0 || vizinhos[k][1] < 0) ? [22, 26, 40] : [12, 14, 22], -0.5);
        }
      }
    }
    return g;
  }

  const cache = new Map();

  function robo(corHex, direcao, quadro, estado) {
    const chave = corHex + "|" + direcao + "|" + quadro + "|" +
                  (estado ? (estado.aceso === false ? "0" : "1") + (estado.perdendo ? "p" : "g") +
                            (estado.led || "") : "1g");
    if (cache.has(chave)) return cache.get(chave);
    const g = desenharRobo(corHex, direcao, quadro, estado);
    const cv = document.createElement("canvas");
    cv.width = L; cv.height = A;
    const ctx = cv.getContext("2d");
    const img = ctx.createImageData(L, A);
    for (let i = 0; i < L * A; i++) {
      const c = g.cor[i];
      if (!c) continue;
      img.data[i * 4] = c[0]; img.data[i * 4 + 1] = c[1];
      img.data[i * 4 + 2] = c[2]; img.data[i * 4 + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    cache.set(chave, cv);
    return cv;
  }

  window.SPRITES = { robo: robo, LARG: L, ALT: A, hx: hx, mix: mix, tons: tons, cache: cache };
})();
