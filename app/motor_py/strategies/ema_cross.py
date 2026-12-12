from __future__ import annotations

import numpy as np

from .. import indicadores as ind
from .base import Estrategia, Sinal


class EmaCross(Estrategia):
    nome = "ema_cross"
    descricao = "Cruzamento de medias exponenciais com stop e alvo em multiplos do ATR."
    base = ("Seguimento de tendencia (Moskowitz, Ooi e Pedersen, JFE 2012). Regras tecnicas simples em FX perderam "
            "retorno depois dos anos 1990 (Neely, Weller e Ulrich, JFQA 2009).")
    padrao = {"rapida": 9, "lenta": 21, "atr": 14, "sl_atr": 2.0, "tp_atr": 4.0, "sair_cruzamento": False}

    def preparar(self, df):
        df = df.copy()
        df["ema_r"] = ind.ema(df["close"], self.p["rapida"])
        df["ema_l"] = ind.ema(df["close"], self.p["lenta"])
        df["atr"] = ind.atr(df, self.p["atr"])
        dif = np.sign(df["ema_r"] - df["ema_l"])
        df["cruz"] = dif.diff().fillna(0) / 2  # +1 cruzou para cima, -1 para baixo
        return df

    def sinal(self, i, df):
        c, a = df["cruz"].iat[i], df["atr"].iat[i]
        if not np.isfinite(a) or a <= 0 or c == 0:
            return None
        lado = int(c)
        return Sinal(lado, self.p["sl_atr"] * a, self.p["tp_atr"] * a, "cruzamento")

    def sair(self, i, df, lado):
        return bool(self.p["sair_cruzamento"]) and df["cruz"].iat[i] == -lado
