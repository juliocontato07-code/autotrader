from __future__ import annotations

import numpy as np

from .. import indicadores as ind
from .base import Estrategia, Sinal


class Donchian(Estrategia):
    nome = "donchian"
    descricao = "Rompimento do canal de N velas (maxima/minima anteriores) com stop e alvo em ATR."
    base = "Seguimento de tendencia por rompimento (Hurst, Ooi e Pedersen, AQR, 'A Century of Evidence on Trend-Following')."
    padrao = {"canal": 55, "atr": 20, "sl_atr": 2.0, "tp_atr": 6.0}

    def preparar(self, df):
        df = df.copy()
        n = self.p["canal"]
        df["teto"] = df["high"].rolling(n, min_periods=n).max().shift(1)
        df["piso"] = df["low"].rolling(n, min_periods=n).min().shift(1)
        df["atr"] = ind.atr(df, self.p["atr"])
        return df

    def sinal(self, i, df):
        c, t, p, a = df["close"].iat[i], df["teto"].iat[i], df["piso"].iat[i], df["atr"].iat[i]
        if not all(np.isfinite([t, p, a])) or a <= 0:
            return None
        if c > t:
            return Sinal(1, self.p["sl_atr"] * a, self.p["tp_atr"] * a, "rompeu teto")
        if c < p:
            return Sinal(-1, self.p["sl_atr"] * a, self.p["tp_atr"] * a, "rompeu piso")
        return None
