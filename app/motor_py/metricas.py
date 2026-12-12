"""Metricas de resultado a partir da lista de trades e da curva de patrimonio."""
from __future__ import annotations

import math
from collections import Counter, defaultdict

import pandas as pd


def calcular(trades: list[dict], curva: pd.Series, saldo_inicial: float) -> dict:
    res = [t["resultado"] for t in trades]
    ganhos = [r for r in res if r > 0]
    perdas = [r for r in res if r <= 0]
    bruto_g, bruto_p = sum(ganhos), -sum(perdas)
    pf = (bruto_g / bruto_p) if bruto_p > 0 else (math.inf if bruto_g > 0 else 0.0)
    media_g = bruto_g / len(ganhos) if ganhos else 0.0
    media_p = bruto_p / len(perdas) if perdas else 0.0

    seq = maior = 0
    for r in res:
        seq = seq + 1 if r <= 0 else 0
        maior = max(maior, seq)

    if len(curva):
        pico = curva.cummax()
        dd = (curva - pico)
        dd_pct = (dd / pico.where(pico > 0)).min()
        dd_max, dd_max_pct = float(-dd.min()), float(-dd_pct * 100) if pd.notna(dd_pct) else 0.0
        final = float(curva.iloc[-1])
    else:
        dd_max = dd_max_pct = 0.0
        final = saldo_inicial

    por_ano: dict = defaultdict(lambda: {"trades": 0, "lucro": 0.0})
    for t in trades:
        a = str(pd.Timestamp(t["saida_tempo"]).year)
        por_ano[a]["trades"] += 1
        por_ano[a]["lucro"] = round(por_ano[a]["lucro"] + t["resultado"], 2)

    return {
        "trades": len(res),
        "acerto_pct": round(100 * len(ganhos) / len(res), 2) if res else 0.0,
        "lucro_liquido": round(sum(res), 2),
        "fator_lucro": round(pf, 3) if math.isfinite(pf) else None,
        "payoff": round(media_g / media_p, 3) if media_p > 0 else None,
        "media_ganho": round(media_g, 2),
        "media_perda": round(media_p, 2),
        "saldo_inicial": saldo_inicial,
        "saldo_final": round(final, 2),
        "fator_final": round(final / saldo_inicial, 4) if saldo_inicial else None,
        "dd_max": round(dd_max, 2),
        "dd_max_pct": round(dd_max_pct, 2),
        "maior_seq_perdas": maior,
        "saidas": dict(Counter(t["motivo_saida"] for t in trades)),
        "por_ano": dict(sorted(por_ano.items())),
        "custos": round(sum(t["custo"] for t in trades), 2),
    }
