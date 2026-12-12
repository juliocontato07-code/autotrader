// O escritorio: visao isometrica estatica, pixel art, estilo Habbo.
// Dez baias. Cada robo criado ocupa uma. No monitor de cada mesa aparece o saldo daquele robo;
// na tela da parede, o total de todos.
(function () {
  "use strict";

  // Resolucao interna alta e sprite desenhado em 2x: assim o texto fica pequeno perto dos moveis,
  // em vez de cobrir a mesa inteira. O CSS estica sem suavizar.
  const LARG = 960, ALT = 540;
  const ESC = 2;                  // cada pixel de sprite vira 2x2
  const TW = 64, TH = 32;         // tile isometrico 2:1
  const COLS = 13, ROWS = 11;
  const OX = 456, OY = 86;       // canto de cima do piso
  const PAREDE = 76;

  // dez baias: quatro colunas por tres fileiras, menos duas
  const BAIAS = [];
  [0, 5, 10].forEach(function (gy) {
    [0, 4, 8, 12].forEach(function (gx) {
      if (BAIAS.length < 10) BAIAS.push({ gx: gx, gy: gy });
    });
  });

  const CORES_ROBO = ["#5bc8ff", "#4ad97a", "#ffd166", "#8b7cff", "#ff8ac4",
                      "#ff9a52", "#59e3d4", "#c9d64f", "#ff6f91", "#9aa7ff"];

  function iso(gx, gy) {
    return { x: OX + (gx - gy) * (TW / 2), y: OY + (gx + gy) * (TH / 2) };
  }

  function tile(ctx, cx, cy, cor, borda) {
    for (let l = 0; l < TH; l += 2) {
      const meio = l < TH / 2 ? l : TH - 1 - l;
      const largura = (meio + 1) * 8;
      const x = Math.round(cx - largura / 2);
      ctx.fillStyle = cor;
      ctx.fillRect(x, cy + l, largura, 2);
      ctx.fillStyle = borda;
      ctx.fillRect(x, cy + l, 2, 2);
      ctx.fillRect(x + largura - 2, cy + l, 2, 2);
    }
  }

  function piso(ctx) {
    for (let gy = ROWS - 1; gy >= 0; gy--) {
      for (let gx = 0; gx < COLS; gx++) {
        const p = iso(gx, gy);
        const claro = (gx + gy) % 2 === 0;
        tile(ctx, p.x, p.y, claro ? "#42536e" : "#394963", claro ? "#33415a" : "#2d3a50");
      }
    }
  }

  // duas paredes, cada uma uma faixa inclinada de 1px por coluna: nada de serrilhado
  function paredes(ctx) {
    const larguraDir = COLS * (TW / 2);
    const larguraEsq = ROWS * (TW / 2);
    for (let i = 0; i < larguraDir; i += 2) {
      const x = OX + i;
      const base = OY + 2 * Math.floor(i / 4) + TH / 2;
      ctx.fillStyle = (i % 64 === 62) ? "#1b2433" : "#2b3851";
      ctx.fillRect(x, base - PAREDE, 2, PAREDE);
      ctx.fillStyle = "#35476a";
      ctx.fillRect(x, base - PAREDE, 2, 4);
      ctx.fillStyle = "#1d2636";
      ctx.fillRect(x, base - 8, 2, 8);
    }
    for (let i = 0; i < larguraEsq; i += 2) {
      const x = OX - i - 2;
      const base = OY + 2 * Math.floor(i / 4) + TH / 2;
      ctx.fillStyle = "#223049";
      ctx.fillRect(x, base - PAREDE, 2, PAREDE);
      ctx.fillStyle = "#2c3c5c";
      ctx.fillRect(x, base - PAREDE, 2, 4);
      ctx.fillStyle = "#18202e";
      ctx.fillRect(x, base - 8, 2, 8);
    }
  }

  function texto(ctx, s, x, y, cor, tamanho) {
    ctx.font = (tamanho || 6) + "px ui-monospace, Consolas, monospace";
    ctx.textBaseline = "top";
    ctx.fillStyle = cor;
    ctx.fillText(s, Math.round(x), Math.round(y));
  }

  function larguraTexto(ctx, s, tamanho) {
    ctx.font = (tamanho || 6) + "px ui-monospace, Consolas, monospace";
    return ctx.measureText(s).width;
  }

  function dinheiro(v) {
    const n = Number(v);
    if (!isFinite(n)) return "--";
    if (Math.abs(n) >= 1000000) return (n / 1000000).toFixed(1) + "M";
    if (Math.abs(n) >= 100000) return (n / 1000).toFixed(1) + "k";
    return n.toFixed(2);
  }

  // tela grande na parede da direita
  function telaDaParede(ctx, total, lucro, moeda) {
    const x = 524, y = 28, w = 348, h = 84;
    ctx.fillStyle = "#0f1420";
    ctx.fillRect(x - 6, y - 6, w + 12, h + 12);
    ctx.fillStyle = "#39506f";
    ctx.fillRect(x - 6, y - 6, w + 12, 2);
    ctx.fillStyle = "#07120e";
    ctx.fillRect(x, y, w, h);
    ctx.fillStyle = "#12291f";
    for (let l = 2; l < h; l += 4) ctx.fillRect(x, y + l, w, 2);
    texto(ctx, "TOTAL DOS ROBOS", x + 14, y + 10, "#3f8f60", 13);
    texto(ctx, dinheiro(total) + (moeda ? " " + moeda : ""), x + 14, y + 30, "#8cf7b4", 28);
    const cor = lucro >= 0 ? "#4ad97a" : "#ff5e5b";
    texto(ctx, (lucro >= 0 ? "+" : "") + dinheiro(lucro), x + 14, y + 63, cor, 14);
  }

  // quadro na parede da esquerda, so enfeite
  function quadro(ctx) {
    const x = 132, y = 40, w = 108, h = 68;
    ctx.fillStyle = "#131a28";
    ctx.fillRect(x - 4, y - 4, w + 8, h + 8);
    ctx.fillStyle = "#0d1522";
    ctx.fillRect(x, y, w, h);
    // graficozinho
    ctx.fillStyle = "#2b6b4a";
    let yy = y + h - 12;
    for (let i = 0; i < w - 12; i += 6) {
      const alt = 6 + ((i * 7) % 34);
      ctx.fillRect(x + 6 + i, yy - alt, 4, alt);
    }
    ctx.fillStyle = "#4ad97a";
    for (let i = 0; i < w - 12; i += 2) {
      const v = y + h - 16 - 2 * Math.round(10 * Math.sin(i / 14) + i / 12);
      ctx.fillRect(x + 6 + i, v, 2, 2);
    }
  }

  function vaso(ctx, gx, gy) {
    const p = iso(gx, gy);
    const x = Math.round(p.x - 10), y = Math.round(p.y - 40);
    ctx.fillStyle = "#1f3a28";
    ctx.fillRect(x + 4, y, 14, 6);
    ctx.fillRect(x, y + 6, 22, 8);
    ctx.fillRect(x + 2, y + 14, 18, 6);
    ctx.fillStyle = "#2b5a3b";
    ctx.fillRect(x + 6, y + 2, 10, 4);
    ctx.fillStyle = "#7a4a2c";
    ctx.fillRect(x + 6, y + 20, 10, 14);
    ctx.fillStyle = "#5c3620";
    ctx.fillRect(x + 6, y + 20, 10, 2);
  }

  function baia(ctx, slot, robo, destaque) {
    const p = iso(slot.gx, slot.gy);
    const mesa = SPRITES.MESA, tm = SPRITES.tamanho(mesa, ESC);
    const mx = Math.round(p.x - tm.w / 2);
    const my = Math.round(p.y + TH / 2 - 42);        // o tampo encosta no chao da baia

    let corTela = "#161c28", corMoldura = "#46536f", corStatus = "#46536f";
    if (robo) {
      if (robo.morto) { corTela = "#3a1414"; corMoldura = "#ff5e5b"; corStatus = "#ff5e5b"; }
      else if (robo.ligado && robo.executor_vivo) { corTela = "#13351f"; corMoldura = "#4ad97a"; corStatus = "#4ad97a"; }
      else if (robo.ligado) { corTela = "#332c12"; corMoldura = "#ffd166"; corStatus = "#ffd166"; }
      else { corTela = "#1a2030"; corMoldura = "#6d80a8"; corStatus = "#6d80a8"; }
    }

    // o robo primeiro: a mesa passa na frente e ele fica sentado atras dela
    if (robo) {
      const spr = SPRITES.ROBO, ts = SPRITES.tamanho(spr, ESC);
      const corpo = CORES_ROBO[(robo.posicao_escritorio || 0) % CORES_ROBO.length];
      const rx = Math.round(p.x - 24 - ts.w / 2);
      const ry = my - ts.h + 26;
      ctx.fillStyle = "#00000044";
      ctx.fillRect(rx + 4, ry + ts.h - 4, ts.w - 8, 4);
      SPRITES.desenhar(ctx, spr, rx, ry, { C: corpo, D: sombrear(corpo, -0.4), E: corStatus }, ESC);
      if (destaque) {
        ctx.fillStyle = "#5bc8ff";
        ctx.fillRect(rx - 6, ry - 8, ts.w + 12, 2);
        ctx.fillRect(rx - 6, ry - 8, 2, 10);
        ctx.fillRect(rx + ts.w + 4, ry - 8, 2, 10);
      }
    }

    SPRITES.desenhar(ctx, mesa, mx, my, { S: corTela, m: corMoldura }, ESC);

    if (!robo) {
      const s = "livre";
      texto(ctx, s, mx + 54 - larguraTexto(ctx, s, 11) / 2, my + 6, "#55657f", 11);
      return;
    }

    // telinha do monitor: barrinha do estado. O numero fica na placa, que sempre cabe.
    const bx = mx + 44, by = my + 6;
    ctx.fillStyle = corStatus;
    ctx.fillRect(bx, by, 18, 2);
    ctx.fillRect(bx, by + 5, 12, 2);
    const positivo = (robo.lucro_vida || 0) >= 0;
    ctx.fillStyle = positivo ? "#4ad97a" : "#ff5e5b";
    const alturas = positivo ? [4, 8, 12] : [12, 8, 4];
    alturas.forEach(function (h, i) { ctx.fillRect(bx + i * 5, by + 24 - h, 3, h); });

    // placa com nome e saldo, logo abaixo da mesa
    const nome = (robo.nome || "").slice(0, 14);
    const valor = dinheiro(robo.saldo);
    const resultado = robo.morto ? "PAROU" : (positivo ? "+" : "") + dinheiro(robo.lucro_vida);
    const corRes = robo.morto ? "#ff5e5b" : (positivo ? "#4ad97a" : "#ff5e5b");
    const linha2 = valor + "  " + resultado;
    const lw = Math.ceil(Math.max(larguraTexto(ctx, nome, 12) + 12,
                                  larguraTexto(ctx, linha2, 11))) + 14;
    const lx = Math.round(p.x - lw / 2), ly = my + 46;
    ctx.fillStyle = "#0d121df2";
    ctx.fillRect(lx, ly, lw, 32);
    ctx.fillStyle = destaque ? "#5bc8ff" : "#2b3448";
    ctx.fillRect(lx, ly, lw, 2);
    ctx.fillRect(lx, ly + 30, lw, 2);
    ctx.fillRect(lx, ly, 2, 32);
    ctx.fillRect(lx + lw - 2, ly, 2, 32);
    ctx.fillStyle = corStatus;                       // pontinho do estado, antes do nome
    ctx.fillRect(lx + 7, ly + 9, 6, 6);
    texto(ctx, nome, lx + 18, ly + 3, destaque ? "#cfeaff" : "#dfe4f3", 12);
    texto(ctx, valor, lx + 7, ly + 17, "#aab3cb", 11);
    texto(ctx, resultado, lx + 7 + larguraTexto(ctx, valor + "  ", 11), ly + 17, corRes, 11);
  }

  function sombrear(hex, f) {
    const n = parseInt(hex.slice(1), 16);
    let r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
    r = Math.max(0, Math.min(255, Math.round(r * (1 + f))));
    g = Math.max(0, Math.min(255, Math.round(g * (1 + f))));
    b = Math.max(0, Math.min(255, Math.round(b * (1 + f))));
    return "#" + ((r << 16) | (g << 8) | b).toString(16).padStart(6, "0");
  }

  const Escritorio = {
    canvas: null, ctx: null, robos: [], destaque: null, caixas: [], moeda: "",

    iniciar: function (canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d", { alpha: false });
      this.ctx.imageSmoothingEnabled = false;
      return this;
    },

    emQue: function (clienteX, clienteY) {
      const r = this.canvas.getBoundingClientRect();
      const x = (clienteX - r.left) * (LARG / r.width);
      const y = (clienteY - r.top) * (ALT / r.height);
      for (let i = this.caixas.length - 1; i >= 0; i--) {
        const c = this.caixas[i];
        if (x >= c.x && x <= c.x + c.w && y >= c.y && y <= c.y + c.h) return c;
      }
      return null;
    },

    desenhar: function (robos, destaque, moeda) {
      this.robos = robos || [];
      this.destaque = destaque || null;
      this.moeda = moeda || "";
      const ctx = this.ctx;
      ctx.fillStyle = "#0a0c12";
      ctx.fillRect(0, 0, LARG, ALT);

      paredes(ctx);
      piso(ctx);
      quadro(ctx);

      let total = 0, lucro = 0;
      this.robos.forEach(function (r) {
        total += Number(r.patrimonio || 0);
        lucro += Number(r.lucro_vida || 0);
      });
      telaDaParede(ctx, total, lucro, this.moeda);

      vaso(ctx, 0, ROWS - 1);
      vaso(ctx, COLS - 1, 0);

      // cada robo na sua baia; desenho de tras para frente
      const porSlot = {};
      this.robos.forEach(function (r, i) {
        let p = ((r.posicao_escritorio != null ? r.posicao_escritorio : i) % BAIAS.length
                 + BAIAS.length) % BAIAS.length;
        let voltas = 0;
        while (porSlot[p] !== undefined && voltas++ < BAIAS.length) p = (p + 1) % BAIAS.length;
        porSlot[p] = r;
      });

      this.caixas = [];
      const self = this;
      BAIAS.map(function (b, i) { return i; })
        .sort(function (a, b) {
          return (BAIAS[a].gx + BAIAS[a].gy) - (BAIAS[b].gx + BAIAS[b].gy);
        })
        .forEach(function (i) {
          const robo = porSlot[i] || null;
          baia(ctx, BAIAS[i], robo, robo && self.destaque === robo.id);
          if (robo) {
            const p = iso(BAIAS[i].gx, BAIAS[i].gy);
            self.caixas.push({
              id: robo.id, nome: robo.nome,
              x: Math.round(p.x - 46), y: Math.round(p.y - 58), w: 96, h: 124,
            });
          }
        });

      if (this.robos.length > BAIAS.length) {
        const s = "mostrando " + BAIAS.length + " de " + this.robos.length
                + " robos; os outros estao na lista ao lado";
        texto(ctx, s, (LARG - larguraTexto(ctx, s, 14)) / 2, ALT - 26, "#8b95b4", 14);
      }

      if (this.robos.length === 0) {
        const s = "escritorio vazio: crie uma estrategia e o primeiro robo senta aqui";
        texto(ctx, s, (LARG - larguraTexto(ctx, s, 16)) / 2, ALT - 36, "#8b95b4", 16);
      }
    },
  };

  window.Escritorio = Escritorio;
  Escritorio.LARG = LARG;
  Escritorio.ALT = ALT;
  Escritorio.MAX_BAIAS = BAIAS.length;
})();
