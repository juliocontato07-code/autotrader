"""Indicadores vetorizados. Todos usam so dados ate a vela corrente (sem olhar o futuro)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def ema(s: pd.Series, periodo: int) -> pd.Series:
    return s.ewm(span=periodo, adjust=False, min_periods=periodo).mean()


def sma(s: pd.Series, periodo: int) -> pd.Series:
    return s.rolling(periodo, min_periods=periodo).mean()


def rsi(s: pd.Series, periodo: int = 14) -> pd.Series:
    """RSI de Wilder."""
    delta = s.diff()
    ganho = delta.clip(lower=0).ewm(alpha=1 / periodo, adjust=False, min_periods=periodo).mean()
    perda = (-delta.clip(upper=0)).ewm(alpha=1 / periodo, adjust=False, min_periods=periodo).mean()
    rs = ganho / perda.replace(0, np.nan)
    out = 100 - 100 / (1 + rs)
    return out.where(perda != 0, 100.0).where(ganho.notna())


def atr(df: pd.DataFrame, periodo: int = 14) -> pd.Series:
    """ATR de Wilder."""
    prev = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - prev).abs(), (df["low"] - prev).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / periodo, adjust=False, min_periods=periodo).mean()
