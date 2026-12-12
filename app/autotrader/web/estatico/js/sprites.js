// Pixel art desenhada no proprio canvas: nenhuma imagem para baixar, nada para faltar no instalador.
// Cada sprite e um mapa de caracteres; cada caractere e uma cor da paleta.
(function () {
  "use strict";

  const P = {
    ".": null,            // transparente
    k: "#141620",         // contorno
    w: "#f2f4ff",         // branco
    c: "#9fb4d8",         // metal claro
    m: "#6d80a8",         // metal
    d: "#46536f",         // metal escuro
    v: "#4ad97a",         // verde
    V: "#2a9b52",
    r: "#ff5e5b",         // vermelho
    R: "#b53a38",
    a: "#5bc8ff",         // azul
    A: "#2a7fa8",
    y: "#ffd166",         // amarelo
    Y: "#c99a2e",
    p: "#8b7cff",         // roxo
    P: "#5a4fb0",
    t: "#2b3043",         // movel escuro
    T: "#1b1f2c",
    o: "#8a5a3b",         // madeira
    O: "#6b452c",
    g: "#1e2a24",         // tela apagada
  };

  // Robo de frente, 14x18. A cor do corpo muda por robo (chave 'C' e 'c2').
  const ROBO = [
    "....kkkkkk....",
    "...kCCCCCCk...",
    "..kCCCCCCCCk..",
    "..kCwwkkwwCk..",
    "..kCwEkkEwCk..",
    "..kCCCCCCCCk..",
    "..kCCkkkkCCk..",
    "...kCCCCCCk...",
    "....kkkkkk....",
    "...kDDDDDDk...",
    "..kDDCCCCDDk..",
    ".kmkDDDDDDkmk.",
    ".kmkDDDDDDkmk.",
    "..kkDDDDDDkk..",
    "...kDDkkDDk...",
    "...kmmkkmmk...",
    "..kmmk..kmmk..",
    "..kkkk..kkkk..",
  ];

  // Mesa isometrica 36x24 com o monitor na direita; o robo fica atras, na esquerda.
  const MESA = [
    "....................kkkkkkkkkkkkk...",
    "....................kSSSSSSSSSSSk...",
    "....................kSSSSSSSSSSSk...",
    "....................kSSSSSSSSSSSk...",
    "....................kSSSSSSSSSSSk...",
    "....................kkkkkkkkkkkkk...",
    ".......................kmmmmmk......",
    ".......................kmmmmmk......",
    "....kkkkkkkkkkkkkkkkkkkkkkkkkkkkk...",
    "..kkooooooooooooooooooooooooooooookk",
    "kkOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOk",
    "kOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOk",
    "kkOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOOkk",
    "..kkOOOOOOOOOOOOOOOOOOOOOOOOOOOOkk..",
    "....kkOOOOOOOOOOOOOOOOOOOOOOOOkk....",
    "......kkOOOOOOOOOOOOOOOOOOOOkk......",
    "........kkOOOOOOOOOOOOOOOOkk........",
    "..........kOk........kOk............",
    "..........kOk........kOk............",
    "..........kOk........kOk............",
    "..........kkk........kkk............",
    "....................................",
    "....................................",
    "....................................",
  ];

  // escala: cada pixel do sprite vira um quadrado de escala x escala no canvas
  function desenhar(ctx, mapa, x, y, trocas, escala) {
    trocas = trocas || {};
    const e = escala || 1;
    for (let l = 0; l < mapa.length; l++) {
      const linha = mapa[l];
      for (let c = 0; c < linha.length; c++) {
        const ch = linha[c];
        if (ch === ".") continue;
        const cor = trocas[ch] !== undefined ? trocas[ch] : P[ch];
        if (!cor) continue;
        ctx.fillStyle = cor;
        ctx.fillRect(x + c * e, y + l * e, e, e);
      }
    }
  }

  function tamanho(mapa, escala) {
    const e = escala || 1;
    return { w: mapa[0].length * e, h: mapa.length * e };
  }

  window.SPRITES = { P: P, ROBO: ROBO, MESA: MESA, desenhar: desenhar, tamanho: tamanho };
})();
