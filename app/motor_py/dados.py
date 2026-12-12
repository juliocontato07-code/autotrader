"""Fontes de velas: CSV (exportado do MT5 ou generico), MetaTrader 5 (so Windows) e serie sintetica para demonstracao.

Formato interno: DataFrame com indice DatetimeIndex (hora do servidor) e colunas open, high, low, close, volume.
Os precos sao BID, como o MT5 entrega; o spread entra no motor.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

TIMEFRAMES = {"M1": 1, "M5": 5, "M15": 15, "M30": 30, "H1": 60, "H4": 240, "D1": 1440}


def _validar(df: pd.DataFrame) -> pd.DataFrame:
    falta = {"open", "high", "low", "close"} - set(df.columns)
    if falta:
        raise ValueError(f"Colunas faltando: {sorted(falta)}")
    if "volume" not in df:
        df["volume"] = 0.0
    df = df[["open", "high", "low", "close", "volume"]].astype(float)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    if df.isna().any().any():
        df = df.dropna()
    return df


def ler_csv(caminho: str | Path) -> pd.DataFrame:
    """Le CSV do MT5 (Exportar barras: <DATE> <TIME> <OPEN> ... separado por tab) ou CSV com coluna time/date."""
    caminho = Path(caminho)
    amostra = caminho.read_text(encoding="utf-8", errors="replace")[:2000]
    sep = "\t" if "\t" in amostra.splitlines()[0] else ","
    df = pd.read_csv(caminho, sep=sep)
    df.columns = [c.strip().strip("<>").lower() for c in df.columns]
    if "date" in df and "time" in df:
        tempo = pd.to_datetime(df["date"].astype(str) + " " + df["time"].astype(str))
    elif "time" in df:
        tempo = pd.to_datetime(df["time"])
    elif "date" in df:
        tempo = pd.to_datetime(df["date"])
    else:
        raise ValueError("CSV sem coluna de data/hora (time, date ou <DATE> <TIME>).")
    df = df.rename(columns={"tickvol": "volume", "vol": "real_volume"})
    df.index = pd.DatetimeIndex(tempo, name="time")
    return _validar(df)


def sintetico(n: int = 5000, tf: str = "H1", inicio: str = "2020-01-01", preco: float = 1.10,
              vol_anual: float = 0.08, semente: int = 42) -> pd.DataFrame:
    """Serie aleatoria (passeio geometrico) SO para testar o aplicativo. Nao tem vantagem nem padrao de mercado:
    qualquer resultado nela e acaso e nao diz nada sobre a estrategia."""
    rng = np.random.default_rng(semente)
    minutos = TIMEFRAMES[tf]
    dt = minutos / (252 * 24 * 60)
    ret = rng.normal(0, vol_anual * np.sqrt(dt), n)
    close = preco * np.exp(np.cumsum(ret))
    open_ = np.concatenate([[preco], close[:-1]])
    amp = np.abs(rng.normal(0, vol_anual * np.sqrt(dt), n)) * close
    high = np.maximum(open_, close) + amp * rng.random(n)
    low = np.minimum(open_, close) - amp * rng.random(n)
    idx = pd.date_range(inicio, periods=n, freq=f"{minutos}min", name="time")
    return _validar(pd.DataFrame({"open": open_, "high": high, "low": low, "close": close,
                                  "volume": rng.integers(50, 500, n)}, index=idx))


def do_mt5(simbolo: str, tf: str, n: int = 50000, cfg_mt5: dict | None = None) -> pd.DataFrame:
    """Baixa velas do terminal MT5 aberto (Windows)."""
    from .corretora import conectar_mt5
    mt5 = conectar_mt5(cfg_mt5 or {})
    tf_mt5 = getattr(mt5, f"TIMEFRAME_{tf}")
    if not mt5.symbol_select(simbolo, True):
        raise RuntimeError(f"Ativo {simbolo} nao disponivel no MT5: {mt5.last_error()}")
    r = mt5.copy_rates_from_pos(simbolo, tf_mt5, 0, n)
    if r is None or len(r) == 0:
        raise RuntimeError(f"MT5 nao devolveu velas de {simbolo} {tf}: {mt5.last_error()}")
    df = pd.DataFrame(r)
    df.index = pd.DatetimeIndex(pd.to_datetime(df["time"], unit="s"), name="time")
    df = df.rename(columns={"tick_volume": "volume"})
    return _validar(df)


def carregar(fonte: str, simbolo: str = "EURUSD", tf: str = "H1", **kw) -> pd.DataFrame:
    """fonte: 'sintetico', 'mt5' ou caminho de um CSV."""
    if fonte == "sintetico":
        return sintetico(tf=tf, **{k: v for k, v in kw.items() if k in ("n", "semente", "preco", "vol_anual", "inicio")})
    if fonte == "mt5":
        return do_mt5(simbolo, tf, kw.get("n", 50000), kw.get("cfg_mt5"))
    return ler_csv(fonte)
