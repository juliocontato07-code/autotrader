"""Tamanho do lote e regra de morte, compartilhados por backtest, paper e ao vivo."""
from __future__ import annotations

import math

from .config import Ativo


def ajustar_lote(ativo: Ativo, lote: float) -> float:
    passos = math.floor(round(lote / ativo.lote_passo, 9))
    return round(max(passos * ativo.lote_passo, 0.0), 8)


def calcular_lote(ativo: Ativo, saldo: float, dist_sl: float, lote_fixo: float = 0.0, risco_pct: float = 0.0) -> float:
    """lote_fixo > 0: usa esse lote. risco_pct > 0: arrisca essa % do saldo ate o stop.
    Nenhum dos dois: lote minimo. Devolve 0 quando nem o lote minimo cabe no risco (nao entra)."""
    if risco_pct > 0:
        perda_por_lote = dist_sl * ativo.contrato
        if perda_por_lote <= 0:
            return 0.0
        lote = ajustar_lote(ativo, saldo * risco_pct / 100 / perda_por_lote)
        return lote if lote >= ativo.lote_min else 0.0
    if lote_fixo > 0:
        return max(ajustar_lote(ativo, lote_fixo), ativo.lote_min)
    return ativo.lote_min


def morreu(equity: float, saldo_inicial: float, morte_pct: float) -> bool:
    return equity <= saldo_inicial * morte_pct
