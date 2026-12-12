"""Motor de backtest por vela.

Execucao (sem olhar o futuro):
- A estrategia decide na vela i fechada; entrada e saida pela logica acontecem na abertura da vela i+1.
- Precos das velas sao BID. Compra entra no ASK (bid + spread) e sai no BID; venda entra no BID e sai no ASK.
- Stop e alvo sao checados pela maxima e minima de cada vela, inclusive na vela da entrada.
  Se stop e alvo cabem na mesma vela, conta o stop (conservador). Gap alem do stop sai na abertura.
- Comissao (ida e volta por lote) e cobrada na saida.
- Morte: se o patrimonio no fechamento de uma vela cair a morte_pct do saldo inicial, fecha tudo e para.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import metricas
from .config import Ativo
from .risco import calcular_lote, morreu
from .strategies.base import Estrategia


@dataclass
class Posicao:
    lado: int
    lote: float
    entrada: float
    sl: float
    tp: float
    tempo: pd.Timestamp
    motivo: str = ""


@dataclass
class Resultado:
    estrategia: dict
    ativo: str
    periodo: dict
    metricas: dict
    trades: list[dict] = field(default_factory=list)
    curva: pd.Series = field(default_factory=pd.Series)
    morreu_em: str | None = None

    def resumo(self) -> dict:
        return {"estrategia": self.estrategia, "ativo": self.ativo, "periodo": self.periodo,
                "morreu_em": self.morreu_em, **self.metricas}


def _pnl(pos: Posicao, saida_bid: float, ativo: Ativo) -> float:
    if pos.lado == 1:
        return (saida_bid - pos.entrada) * pos.lote * ativo.contrato
    return (pos.entrada - (saida_bid + ativo.spread)) * pos.lote * ativo.contrato


def rodar(estrategia: Estrategia, df: pd.DataFrame, ativo: Ativo, saldo_inicial: float = 100.0,
          morte_pct: float = 0.10, lote: float = 0.0, risco_pct: float = 0.0,
          inicio: str | pd.Timestamp | None = None, fim: str | pd.Timestamp | None = None) -> Resultado:
    d = estrategia.preparar(df)
    tempos = d.index
    o, h, l, c = (d[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close"))
    n = len(d)
    ini = max(estrategia.aquecimento, int(tempos.searchsorted(pd.Timestamp(inicio))) if inicio else 0)
    fim_i = int(tempos.searchsorted(pd.Timestamp(fim))) if fim else n
    spread = ativo.spread

    saldo = saldo_inicial
    pos: Posicao | None = None
    pendente = None  # ("entrar", Sinal) ou ("sair", None)
    trades: list[dict] = []
    curva_t, curva_v = [], []
    morte = None

    def fechar(preco_bid: float, t, motivo: str):
        nonlocal saldo, pos
        bruto = _pnl(pos, preco_bid, ativo)
        custo = ativo.comissao_lote * pos.lote
        saldo += bruto - custo
        saida = preco_bid if pos.lado == 1 else preco_bid + spread
        trades.append({
            "lado": "compra" if pos.lado == 1 else "venda", "lote": pos.lote,
            "entrada_tempo": pos.tempo.isoformat(), "entrada": round(pos.entrada, 6),
            "saida_tempo": pd.Timestamp(t).isoformat(), "saida": round(saida, 6),
            "sl": round(pos.sl, 6), "tp": round(pos.tp, 6), "motivo_entrada": pos.motivo,
            "motivo_saida": motivo, "custo": round(custo + abs(spread * pos.lote * ativo.contrato), 4),
            "resultado": round(bruto - custo, 4), "saldo": round(saldo, 4),
        })
        pos = None

    for i in range(ini, min(fim_i, n)):
        t = tempos[i]
        # 1) acao decidida na vela anterior, na abertura desta
        if pendente is not None:
            acao, s = pendente
            pendente = None
            if acao == "sair" and pos is not None:
                fechar(o[i], t, "logica")
            elif acao == "entrar" and pos is None:
                qtd = calcular_lote(ativo, saldo, s.dist_sl, lote, risco_pct)
                if qtd > 0:
                    px = o[i] + spread if s.lado == 1 else o[i]
                    pos = Posicao(s.lado, qtd, px, px - s.lado * s.dist_sl, px + s.lado * s.dist_tp, t, s.motivo)

        # 2) stop e alvo dentro da vela
        if pos is not None:
            if pos.lado == 1:
                bate_sl, bate_tp = l[i] <= pos.sl, h[i] >= pos.tp
                if bate_sl:
                    fechar(min(o[i], pos.sl), t, "sl")
                elif bate_tp:
                    fechar(max(o[i], pos.tp), t, "tp")
            else:  # venda: stop e alvo sao precos ASK
                bate_sl, bate_tp = h[i] + spread >= pos.sl, l[i] + spread <= pos.tp
                if bate_sl:
                    fechar(max(o[i] + spread, pos.sl) - spread, t, "sl")
                elif bate_tp:
                    fechar(min(o[i] + spread, pos.tp) - spread, t, "tp")

        # 3) fechamento da vela: patrimonio e morte
        equity = saldo + (_pnl(pos, c[i], ativo) if pos is not None else 0.0)
        curva_t.append(t)
        curva_v.append(equity)
        if morreu(equity, saldo_inicial, morte_pct):
            if pos is not None:
                fechar(c[i], t, "morte")
                curva_v[-1] = saldo
            morte = pd.Timestamp(t).isoformat()
            break

        # 4) decisao com a vela fechada
        if i + 1 >= min(fim_i, n):
            break
        if pos is not None:
            if estrategia.sair(i, d, pos.lado):
                pendente = ("sair", None)
        else:
            s = estrategia.sinal(i, d)
            if s is not None:
                pendente = ("entrar", s)

    if pos is not None:  # fim do periodo: fecha no ultimo fechamento
        fechar(c[min(fim_i, n) - 1], tempos[min(fim_i, n) - 1], "fim")
        if curva_v:
            curva_v[-1] = saldo

    curva = pd.Series(curva_v, index=pd.DatetimeIndex(curva_t), dtype=float)
    periodo = {"inicio": curva.index[0].isoformat() if len(curva) else None,
               "fim": curva.index[-1].isoformat() if len(curva) else None, "velas": len(curva)}
    return Resultado(estrategia.info(), ativo.nome, periodo, metricas.calcular(trades, curva, saldo_inicial),
                     trades, curva, morte)


def reduzir_curva(curva: pd.Series, pontos: int = 600) -> list[list]:
    """Amostra a curva para o grafico, mantendo o ultimo ponto."""
    if len(curva) == 0:
        return []
    idx = np.unique(np.linspace(0, len(curva) - 1, min(pontos, len(curva))).astype(int))
    return [[curva.index[j].isoformat(), round(float(curva.iat[j]), 4)] for j in idx]
