// O escritorio: uma sala isometrica flutuando no escuro, com as paredes cortadas, do jeito
// que o Habbo mostra um quarto. Nove baias por andar, 3x3. Quando as nove enchem, nasce o
// andar de cima.
//
// Regra de cor, tirada da referencia e medida nela: quase todo o quadro e preto ou quase, os
// tons medios sao poucos e o neon ocupa menos de 2% dos pixels. E isso que faz o neon brilhar.
// Clarear o fundo mata o efeito.
(function () {
  "use strict";

  const LARG = 960, ALT = 540;
  const TW = 150, TH = 75;                 // tile isometrico 2:1
  const COLS = 3, ROWS = 3;
  const OX = 470, OY = 214;                // vertice de cima do piso
  const ALT_PAREDE = 196;
  const ESP_LAJE = 18;                     // espessura da laje, que da peso a sala
  const ESC = 1.3;                         // escala do sprite do robo

  // Cantos do piso inteiro. O erro facil aqui e usar a altura do tile onde vai a largura:
  // os dois lados andam TW/2 na horizontal e TH/2 na vertical, cada um para o seu lado.
  const N = { x: OX, y: OY };
  const E = { x: OX + COLS * TW / 2, y: OY + COLS * TH / 2 };
  const O = { x: OX - ROWS * TW / 2, y: OY + ROWS * TH / 2 };
  const S = { x: E.x - ROWS * TW / 2, y: E.y + ROWS * TH / 2 };

  const PRETO = "#06070c";
  const PISO_A = "#1b2337", PISO_B = "#192032", PISO_RISCO = "#26304a";
  // A parede e um degrade: clara em cima, onde pega a fita de neon, escura ao chegar no
  // piso. Com cor chapada ela sumia no fundo preto e a sala parecia nao ter paredes.
  const PAREDE_E = ["#2b3552", "#10162a"], PAREDE_D = ["#222a46", "#0b101f"];
  const NEON_CIANO = "#39e0f5", NEON_ROXO = "#9b6bff", NEON_ROSA = "#ff5fa8";

  const CORES_ROBO = ["#5bc8ff", "#4ad97a", "#ffd166", "#b07cff", "#ff8ac4",
                      "#ff9a52", "#3fe0cf", "#c9d64f", "#ff6f6b"];

  const BAIAS = [];
  for (let gy = 0; gy < ROWS; gy++) for (let gx = 0; gx < COLS; gx++) BAIAS.push({ gx: gx, gy: gy });
  // Para onde cada baia olha quando o robo esta parado: sentado de frente para a mesa.
  // Fixo por baia, para o escritorio nao mudar de cara a cada atualizacao de tela.
  const DIR_BAIA = [7, 0, 1, 6, 0, 2, 6, 0, 1];

  const estrelas = [];
  (function semear() {                     // posicao fixa: estrela nao pode piscar de lugar
    let s = 20261212;
    for (let i = 0; i < 90; i++) {
      s = (s * 1103515245 + 12345) & 0x7fffffff;
      const x = s % LARG;
      s = (s * 1103515245 + 12345) & 0x7fffffff;
      const y = s % ALT;
      s = (s * 1103515245 + 12345) & 0x7fffffff;
      estrelas.push({ x: x, y: y, t: 1 + (s % 3) * 0.5, a: 0.18 + (s % 40) / 100 });
    }
  })();

  function iso(gx, gy) {
    return { x: OX + (gx - gy) * (TW / 2), y: OY + (gx + gy) * (TH / 2) };
  }

  function losango(ctx, cx, cy, w, h) {
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(cx + w / 2, cy + h / 2);
    ctx.lineTo(cx, cy + h);
    ctx.lineTo(cx - w / 2, cy + h / 2);
    ctx.closePath();
  }

  function brilho(ctx, cor, forca, desenha) {
    ctx.save();
    ctx.shadowColor = cor;
    ctx.shadowBlur = forca;
    desenha();
    ctx.restore();
  }

  function fundo(ctx) {
    ctx.fillStyle = PRETO;
    ctx.fillRect(0, 0, LARG, ALT);
    estrelas.forEach(function (e) {
      ctx.fillStyle = "rgba(190,205,255," + e.a + ")";
      ctx.fillRect(e.x, e.y, e.t, e.t);
    });
    // halo frio atras da sala, para a silhueta destacar do preto
    const g = ctx.createRadialGradient(OX, OY + 70, 40, OX, OY + 70, 460);
    g.addColorStop(0, "rgba(44,74,120,0.30)");
    g.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, LARG, ALT);
  }

  function laje(ctx) {
    ctx.beginPath();                               // espessura do lado esquerdo
    ctx.moveTo(O.x, O.y); ctx.lineTo(S.x, S.y);
    ctx.lineTo(S.x, S.y + ESP_LAJE); ctx.lineTo(O.x, O.y + ESP_LAJE);
    ctx.closePath();
    ctx.fillStyle = "#0b101a"; ctx.fill();
    ctx.beginPath();                               // espessura do lado direito
    ctx.moveTo(S.x, S.y); ctx.lineTo(E.x, E.y);
    ctx.lineTo(E.x, E.y + ESP_LAJE); ctx.lineTo(S.x, S.y + ESP_LAJE);
    ctx.closePath();
    ctx.fillStyle = "#070a12"; ctx.fill();
    brilho(ctx, NEON_ROXO, 12, function () {       // fita de neon na quina de baixo
      ctx.strokeStyle = NEON_ROXO; ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(O.x, O.y + ESP_LAJE); ctx.lineTo(S.x, S.y + ESP_LAJE);
      ctx.lineTo(E.x, E.y + ESP_LAJE);
      ctx.stroke();
    });
  }

  function piso(ctx) {
    for (let gy = 0; gy < ROWS; gy++) {
      for (let gx = 0; gx < COLS; gx++) {
        const p = iso(gx, gy);
        losango(ctx, p.x, p.y, TW, TH);
        ctx.fillStyle = (gx + gy) % 2 === 0 ? PISO_A : PISO_B;
        ctx.fill();
        ctx.save(); ctx.globalAlpha = 0.6;
        ctx.strokeStyle = PISO_RISCO; ctx.lineWidth = 1; ctx.stroke();
        ctx.restore();
      }
    }
  }

  function paredes(ctx) {
    [[O, PAREDE_E], [E, PAREDE_D]].forEach(function (par) {
      const C = par[0], tom = par[1];
      ctx.beginPath();
      ctx.moveTo(N.x, N.y - ALT_PAREDE); ctx.lineTo(N.x, N.y);
      ctx.lineTo(C.x, C.y); ctx.lineTo(C.x, C.y - ALT_PAREDE);
      ctx.closePath();
      const g = ctx.createLinearGradient(0, N.y - ALT_PAREDE, 0, C.y);
      g.addColorStop(0, tom[0]); g.addColorStop(1, tom[1]);
      ctx.fillStyle = g; ctx.fill();
    });

    ctx.save();                                     // juntas dos painels da parede
    ctx.lineWidth = 1;
    [[O, "#46527a"], [E, "#36406a"]].forEach(function (par) {
      const C = par[0];
      for (let i = 1; i < 6; i++) {                 // verticais, uma por painel
        const t = i / 6;
        const x = N.x + (C.x - N.x) * t, y = N.y + (C.y - N.y) * t;
        const g = ctx.createLinearGradient(0, y - ALT_PAREDE, 0, y);
        g.addColorStop(0, par[1]); g.addColorStop(1, "rgba(0,0,0,0)");
        ctx.strokeStyle = g;
        ctx.beginPath(); ctx.moveTo(x, y - ALT_PAREDE); ctx.lineTo(x, y); ctx.stroke();
      }
      ctx.strokeStyle = par[1];                     // uma horizontal na altura do peito
      ctx.globalAlpha = 0.5;
      ctx.beginPath();
      ctx.moveTo(N.x, N.y - ALT_PAREDE + 54); ctx.lineTo(C.x, C.y - ALT_PAREDE + 54);
      ctx.stroke();
      ctx.globalAlpha = 1;
    });
    ctx.restore();

    brilho(ctx, NEON_CIANO, 14, function () {       // fita no alto das duas paredes
      ctx.strokeStyle = NEON_CIANO; ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(O.x, O.y - ALT_PAREDE); ctx.lineTo(N.x, N.y - ALT_PAREDE);
      ctx.lineTo(E.x, E.y - ALT_PAREDE);
      ctx.stroke();
    });
    ctx.strokeStyle = "#232c44"; ctx.lineWidth = 2;  // rodape, sem brilho
    ctx.beginPath();
    ctx.moveTo(O.x, O.y); ctx.lineTo(N.x, N.y); ctx.lineTo(E.x, E.y);
    ctx.stroke();
  }

  function texto(ctx, s, x, y, cor, tam, peso) {
    ctx.font = (peso || 600) + " " + tam + "px ui-monospace, Menlo, Consolas, monospace";
    ctx.textBaseline = "top";
    ctx.fillStyle = cor;
    ctx.fillText(s, x, y);
  }

  function largura(ctx, s, tam, peso) {
    ctx.font = (peso || 600) + " " + tam + "px ui-monospace, Menlo, Consolas, monospace";
    return ctx.measureText(s).width;
  }

  function dinheiro(v, moeda) {
    const n = Number(v || 0).toLocaleString("pt-BR", { minimumFractionDigits: 2,
                                                      maximumFractionDigits: 2 });
    return moeda ? n + " " + moeda : n;
  }

  // Letreiro de neon na parede da esquerda, em cima.
  function letreiro(ctx, nome) {
    const x = OX - 150, y = OY + 42 - ALT_PAREDE;
    brilho(ctx, NEON_ROSA, 18, function () {
      ctx.strokeStyle = NEON_ROSA; ctx.lineWidth = 2;
      ctx.strokeRect(x, y, 128, 34);
      ctx.font = "700 15px ui-monospace, Menlo, Consolas, monospace";
      ctx.textBaseline = "top";
      ctx.fillStyle = "#ffd9ec";
      ctx.fillText(nome.toUpperCase().slice(0, 11), x + 12, y + 10);
    });
  }

  // Tela grande na parede da direita: o total de todos os andares.
  function telaDaParede(ctx, total, lucro, moeda, andares) {
    const x = OX + 40, y = OY + 26 - ALT_PAREDE, w = 190, h = 92;
    ctx.fillStyle = "#070a12";
    ctx.fillRect(x, y, w, h);
    const positivo = lucro >= 0;
    const cor = positivo ? "#4ad97a" : "#ff6f6b";
    brilho(ctx, cor, 12, function () {
      ctx.strokeStyle = cor; ctx.lineWidth = 1.5;
      ctx.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);
    });
    texto(ctx, "TOTAL DOS ROBOS", x + 12, y + 11, "#6f7d9c", 10, 700);
    texto(ctx, dinheiro(total, moeda), x + 12, y + 27, "#e9eefb", 19, 700);
    texto(ctx, (positivo ? "+" : "") + dinheiro(lucro, ""), x + 12, y + 52, cor, 13, 700);
    if (andares > 1) texto(ctx, "somando " + andares + " andares", x + 12, y + 70, "#6f7d9c", 10, 600);

    // linha de grafico, so enfeite de parede, nao e cotacao
    ctx.save();
    ctx.strokeStyle = positivo ? "#2f7f52" : "#8a3c3c";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = 0; i <= 28; i++) {
      const px = x + 12 + i * 6, py = y + h - 14 - ((i * 7919) % 17);
      i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
    }
    ctx.stroke();
    ctx.restore();
  }

  // Mesa, encostada no fundo da baia. O saldo daquele robo vai no monitor dela: e o lugar
  // natural, e evita a placa de cada robo cobrir a do vizinho quando as nove estao cheias.
  // A baia nao tem movel. Num tile de 150x75 ja cabe so o robo de 49x73: mesa, monitor e
  // placa brigavam pelo mesmo espaco e nenhum dos tres lia. No lugar vai a base acesa no
  // chao e um painel de holograma ligado a ela por um feixe, que e o que a referencia faz.
  function corDoEstado(robo, ligado) {
    if (!robo) return "#49556f";
    if (robo.morto) return "#ff6f6b";
    if (!ligado) return "#55618a";
    return Number(robo.lucro_vida || 0) >= 0 ? "#4ad97a" : "#ff6f6b";
  }

  // Disco de luz no chao, debaixo do robo. E o que diz, de longe, quem esta operando.
  function base(ctx, p, cor, ligado) {
    const cx = p.x - 18, cy = p.y + 7;
    ctx.save();
    ctx.globalAlpha = ligado ? 0.22 : 0.08;
    ctx.fillStyle = cor;
    losango(ctx, cx, cy, 52, 26); ctx.fill();
    ctx.restore();
    brilho(ctx, cor, ligado ? 10 : 0, function () {
      ctx.save(); ctx.globalAlpha = ligado ? 0.9 : 0.35;
      ctx.strokeStyle = cor; ctx.lineWidth = 1;
      losango(ctx, cx, cy, 52, 26); ctx.stroke();
      ctx.restore();
    });
    return { x: cx, y: cy };
  }

  function painel(ctx, p, robo, ligado, destaque) {
    const cor = corDoEstado(robo, ligado);
    const b = base(ctx, p, robo ? cor : "#2f3a55", ligado);
    if (!robo) return;

    // 34 de altura e 96 acima do tile: no isometrico as fileiras ficam 37,5 apartadas
    // na vertical, entao um painel mais alto que isso invade o da fileira de tras.
    const w = 78, h = 34;
    const x = Math.round(b.x - w / 2), y = Math.round(p.y - 96);

    ctx.save();                                       // feixe: liga a base ao painel
    ctx.globalAlpha = ligado ? 0.42 : 0.16;
    const g = ctx.createLinearGradient(0, y + h, 0, b.y);
    g.addColorStop(0, cor); g.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.moveTo(b.x - 5, y + h); ctx.lineTo(b.x + 5, y + h);
    ctx.lineTo(b.x + 16, b.y); ctx.lineTo(b.x - 16, b.y);
    ctx.closePath(); ctx.fill();
    ctx.restore();

    ctx.fillStyle = "rgba(6,9,18,0.9)";               // vidro do painel
    ctx.fillRect(x, y, w, h);
    ctx.save();                                       // lavagem de cor do holograma
    ctx.globalAlpha = ligado ? 0.1 : 0.04; ctx.fillStyle = cor;
    ctx.fillRect(x, y, w, h);
    ctx.globalAlpha = 0.05; ctx.fillStyle = "#ffffff"; // linhas de varredura
    for (let i = 2; i < h; i += 3) ctx.fillRect(x, y + i, w, 1);
    ctx.restore();
    brilho(ctx, cor, destaque ? 14 : 8, function () {
      ctx.strokeStyle = destaque ? NEON_CIANO : cor; ctx.lineWidth = 1;
      ctx.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);
    });

    texto(ctx, (robo.nome || "").slice(0, 12), x + 5, y + 3,
          destaque ? "#cdeaff" : "#9fb0d0", 9, 700);
    ctx.save();                                       // risco de preco, so ambiente
    ctx.strokeStyle = cor; ctx.globalAlpha = ligado ? 0.45 : 0.2; ctx.lineWidth = 1;
    ctx.beginPath();
    const semente = (robo.magic || 7) % 11;
    for (let i = 0; i <= 9; i++) {
      const px = x + 5 + i * 7.5;
      const py = y + 21 - ((i * (semente + 3) * 6) % 6);
      i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
    }
    ctx.stroke(); ctx.restore();

    const positivo = Number(robo.lucro_vida || 0) >= 0;
    texto(ctx, (positivo ? "+" : "") + dinheiro(robo.lucro_vida, ""),
          x + 5, y + h - 14, cor, 12, 700);
  }

  const Escritorio = {
    canvas: null, ctx: null, robos: [], destaque: null, caixas: [], moeda: "",
    andar: 0, andares: 1, quadro: 0, nome: "AutoTrader",
    giro: 0,          // conta os quadros; a cada 24 os robos olham para outro lado
    olhares: {},      // id do robo -> direcao para onde ele esta virado agora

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
      this.andares = Math.max(1, Math.ceil(this.robos.length / BAIAS.length));
      if (this.andar >= this.andares) this.andar = this.andares - 1;

      const ctx = this.ctx;
      fundo(ctx);
      paredes(ctx);
      laje(ctx);
      piso(ctx);
      letreiro(ctx, this.nome);

      let total = 0, lucro = 0;
      this.robos.forEach(function (r) {
        total += Number(r.patrimonio || 0);
        lucro += Number(r.lucro_vida || 0);
      });
      telaDaParede(ctx, total, lucro, this.moeda, this.andares);

      // so os robos deste andar
      const daVez = this.robos.slice(this.andar * BAIAS.length, (this.andar + 1) * BAIAS.length);
      const porSlot = {};
      daVez.forEach(function (r, i) {
        let p = r.posicao_escritorio != null
          ? ((r.posicao_escritorio % BAIAS.length) + BAIAS.length) % BAIAS.length : i;
        let voltas = 0;
        while (porSlot[p] !== undefined && voltas++ < BAIAS.length) p = (p + 1) % BAIAS.length;
        porSlot[p] = r;
      });

      this.caixas = [];
      const self = this;
      // de tras para frente: no isometrico quem tem gx+gy maior esta mais perto da camera
      const ordem = BAIAS.map(function (b, i) { return i; })
        .sort(function (a, c) { return (BAIAS[a].gx + BAIAS[a].gy) - (BAIAS[c].gx + BAIAS[c].gy); });
      ordem.forEach(function (i) {
        const b = BAIAS[i];                 // de tras para frente
        const r = porSlot[i] || null;
        const cor = r ? CORES_ROBO[(r.posicao_escritorio != null ? r.posicao_escritorio : i)
                                   % CORES_ROBO.length] : "#2a3448";
        const ligado = !!(r && r.ligado && !r.morto);
        const p = iso(b.gx, b.gy);
        if (!r) { painel(ctx, p, null, false, false); return; }
        const olhar = r.direcao != null ? r.direcao
                    : (self.olhares[r.id] != null ? self.olhares[r.id] : DIR_BAIA[i]);
        const spr = SPRITES.robo(cor, olhar,
                                 ligado ? self.quadro : 0,
                                 { aceso: ligado, perdendo: Number(r.lucro_vida || 0) < 0 });
        const w = Math.round(SPRITES.LARG * ESC), h = Math.round(SPRITES.ALT * ESC);
        const rx = Math.round(p.x - 18 - w / 2), ry = Math.round(p.y + 10 - h);
        painel(ctx, p, r, ligado, self.destaque === r.id);  // base e holograma, atras do robo
        ctx.drawImage(spr, rx, ry, w, h);
        if (self.destaque === r.id) {
          brilho(ctx, NEON_CIANO, 10, function () {
            ctx.strokeStyle = NEON_CIANO; ctx.lineWidth = 1.5;
            ctx.strokeRect(rx + 7.5, ry + 1.5, w - 15, h - 10);
          });
        }
        // a area de clique cobre o robo e a mesa dele, porque os dois sao o mesmo robo
        // a area de clique cobre o robo e o painel dele: os dois sao o mesmo robo
        self.caixas.push({ id: r.id, nome: r.nome, x: rx + 7, y: p.y - 96,
                           w: w - 14, h: 120 });
      });

      if (this.andares > 1) {                         // indicador de andar
        const s = "andar " + (this.andar + 1) + " de " + this.andares;
        texto(ctx, s, LARG - largura(ctx, s, 12, 700) - 18, 16, "#8b95b4", 12, 700);
      }
      if (this.robos.length === 0) {
        const s = "escritorio vazio: crie uma estrategia e o primeiro robo senta aqui";
        texto(ctx, s, (LARG - largura(ctx, s, 14, 600)) / 2, ALT - 34, "#6f7d9c", 14, 600);
      }
    },

    // Chamado por um temporizador. Anda o quadro da caminhada e, de tempos em tempos,
    // vira os robos ligados para outro lado, usando as oito direcoes do sprite. Robo
    // desligado fica parado no quadro 0: so quem esta operando se mexe.
    animar: function () {
      this.quadro = (this.quadro + 1) % 4;
      this.giro = (this.giro + 1) % 28;
      if (this.giro === 0) {
        const self = this;
        this.robos.forEach(function (r) {
          if (!r.ligado || r.morto) return;
          if (Math.random() < 0.45) return;             // nem todos viram de uma vez
          const atual = self.olhares[r.id];
          let d = Math.floor(Math.random() * 8);
          if (d === atual) d = (d + 1) % 8;
          self.olhares[r.id] = d;
        });
      }
      if (this.robos.length) this.desenhar(this.robos, this.destaque, this.moeda);
    },

    irParaAndar: function (n) {
      this.andar = Math.max(0, Math.min(this.andares - 1, n));
      this.desenhar(this.robos, this.destaque, this.moeda);
    },
  };

  window.Escritorio = Escritorio;
  Escritorio.LARG = LARG;
  Escritorio.ALT = ALT;
  Escritorio.MAX_BAIAS = BAIAS.length;
})();
