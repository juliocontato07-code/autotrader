from __future__ import annotations

import numpy as np

from .. import indicadores as ind
from .base import Estrategia, Sinal


class Rsi2(Estrategia):
    nome = "rsi2"
    descricao = ("Reversao curta a favor da tendencia: compra RSI(2) baixo acima da SMA longa, vende RSI(2) alto abaixo "
                 "dela; sai quando o preco cruza a SMA curta. Stop e alvo de protecao em ATR.")
    base = "RSI(2) de Larry Connors (publicado para acoes; em forex e cripto e hipotese a testar)."
    padrao = {"rsi": 2, "sma_longa": 200, "sma_curta": 5, "entrada": 10.0, "atr": 14, "sl_atr": 3.0,
              "tp_atr": 6.0, "vender": True}
    aquecimento_minimo = 200

    @property
    def aquecimento(self):
        return self.p["sma_longa"] + 10

    def preparar(self, df):
        df = df.copy()
        df["rsi"] = ind.rsi(df["close"], self.p["rsi"])
        df["sma_l"] = ind.sma(df["close"], self.p["sma_longa"])
        df["sma_c"] = ind.sma(df["close"], self.p["sma_curta"])
        df["atr"] = ind.atr(df, self.p["atr"])
        return df

    def sinal(self, i, df):
        r, c, sl, a = df["rsi"].iat[i], df["close"].iat[i], df["sma_l"].iat[i], df["atr"].iat[i]
        if not all(np.isfinite([r, sl, a])) or a <= 0:
            return None
        if c > sl and r < self.p["entrada"]:
            return Sinal(1, self.p["sl_atr"] * a, self.p["tp_atr"] * a, "rsi baixo em alta")
        if self.p["vender"] and c < sl and r > 100 - self.p["entrada"]:
            return Sinal(-1, self.p["sl_atr"] * a, self.p["tp_atr"] * a, "rsi alto em baixa")
        return None

    def sair(self, i, df, lado):
        c, m = df["close"].iat[i], df["sma_c"].iat[i]
        return bool(np.isfinite(m) and (c > m if lado == 1 else c < m))
