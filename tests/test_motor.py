"""Testes do motor: execucao sem olhar o futuro, custos, stop/alvo, morte e metricas."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from autotrader import backtest, dados, indicadores as ind, metricas, risco
from autotrader.config import Ativo
from autotrader.strategies import REGISTRO, criar
from autotrader.strategies.base import Estrategia, Sinal

ATIVO = Ativo("TEST", ponto=0.0001, contrato=100000, lote_min=0.01, lote_passo=0.01, spread_pontos=0, comissao_lote=0)


def velas(precos, freq="h"):
    idx = pd.date_range("2024-01-01", periods=len(precos), freq=freq, name="time")
    p = np.asarray(precos, dtype=float)
    return pd.DataFrame({"open": p, "high": p, "low": p, "close": p, "volume": 1.0}, index=idx)


class UmaCompra(Estrategia):
    """Sinaliza compra na vela indicada e nunca mais."""
    nome = "uma_compra"
    padrao = {"i": 1, "sl": 0.0010, "tp": 0.0020, "lado": 1}
    aquecimento_minimo = 0

    @property
    def aquecimento(self):
        return 0

    def sinal(self, i, df):
        return Sinal(self.p["lado"], self.p["sl"], self.p["tp"], "teste") if i == self.p["i"] else None


# ---------- indicadores ----------

def test_rsi_extremos():
    sobe = ind.rsi(pd.Series(np.arange(1, 40, dtype=float)), 14).iloc[-1]
    desce = ind.rsi(pd.Series(np.arange(40, 1, -1, dtype=float)), 14).iloc[-1]
    assert sobe == pytest.approx(100.0)
    assert desce == pytest.approx(0.0)


def test_atr_constante():
    df = velas([1.0] * 30)
    df["high"] += 0.001
    df["low"] -= 0.001
    assert ind.atr(df, 14).iloc[-1] == pytest.approx(0.002, abs=1e-9)


def test_indicadores_nao_olham_o_futuro():
    s = pd.Series(np.random.default_rng(0).normal(100, 1, 300))
    for f in (lambda x: ind.ema(x, 20), lambda x: ind.sma(x, 20), lambda x: ind.rsi(x, 14)):
        assert f(s).iloc[150] == pytest.approx(f(s.iloc[:151]).iloc[-1], abs=1e-9)


# ---------- execucao ----------

def test_entrada_na_abertura_da_vela_seguinte():
    r = backtest.rodar(UmaCompra(i=1), velas([1.0, 1.1, 1.2, 1.3]), ATIVO, 100.0)
    assert r.trades[0]["entrada"] == pytest.approx(1.2)  # sinal na vela 1, entrada na abertura da vela 2


def test_stop_e_alvo_na_mesma_vela_conta_stop():
    df = velas([1.0, 1.0, 1.0, 1.0])
    df.loc[df.index[3], ["high", "low"]] = [1.0100, 0.9900]  # alcanca alvo e stop
    r = backtest.rodar(UmaCompra(i=1, sl=0.0050, tp=0.0050), df, ATIVO, 100.0)
    assert r.trades[0]["motivo_saida"] == "sl"
    assert r.trades[0]["resultado"] < 0


def test_gap_sai_na_abertura_pior_que_o_stop():
    df = velas([1.0, 1.0, 1.0, 0.95])
    r = backtest.rodar(UmaCompra(i=1, sl=0.0050, tp=0.5000), df, ATIVO, 100.0)
    t = r.trades[0]
    assert t["motivo_saida"] == "sl" and t["saida"] == pytest.approx(0.95)
    assert t["resultado"] == pytest.approx((0.95 - 1.0) * 0.01 * 100000, abs=1e-6)


def test_spread_custa_na_compra():
    a = Ativo("S", ponto=0.0001, contrato=100000, spread_pontos=20)  # 2 pips
    df = velas([1.0, 1.0, 1.0, 1.0, 1.0])
    r = backtest.rodar(UmaCompra(i=1, sl=0.5, tp=0.5), df, a, 100.0)
    t = r.trades[0]
    assert t["entrada"] == pytest.approx(1.0020)   # entrou no ask
    assert t["saida"] == pytest.approx(1.0)        # saiu no bid
    assert t["resultado"] == pytest.approx(-0.002 * 0.01 * 100000, abs=1e-6)


def test_venda_paga_spread_na_saida():
    a = Ativo("S", ponto=0.0001, contrato=100000, spread_pontos=20)
    r = backtest.rodar(UmaCompra(i=1, lado=-1, sl=0.5, tp=0.5), velas([1.0] * 5), a, 100.0)
    assert r.trades[0]["resultado"] == pytest.approx(-0.002 * 0.01 * 100000, abs=1e-6)


def test_comissao_entra_no_resultado():
    a = Ativo("S", ponto=0.0001, contrato=100000, spread_pontos=0, comissao_lote=7.0)
    r = backtest.rodar(UmaCompra(i=1, sl=0.5, tp=0.5), velas([1.0] * 5), a, 100.0)
    assert r.trades[0]["resultado"] == pytest.approx(-0.07, abs=1e-9)  # 7 por lote x 0,01


def test_uma_posicao_por_vez():
    class Sempre(UmaCompra):
        def sinal(self, i, df):
            return Sinal(1, 0.5, 0.5, "x")
    r = backtest.rodar(Sempre(), velas(np.linspace(1.0, 1.5, 50)), ATIVO, 100.0)
    assert len(r.trades) == 1 and r.trades[0]["motivo_saida"] == "fim"


def test_morte_fecha_tudo_e_para():
    df = velas([1.0, 1.0] + list(np.linspace(1.0, 0.90, 40)))
    r = backtest.rodar(UmaCompra(i=1, sl=1.0, tp=1.0), df, ATIVO, 100.0, morte_pct=0.10, lote=1.0)
    assert r.morreu_em is not None
    assert r.trades[-1]["motivo_saida"] == "morte"
    assert r.curva.iloc[-1] <= 100.0 * 0.10
    assert len(r.curva) < len(df)  # parou antes do fim


def test_saida_pela_logica_na_abertura_seguinte():
    class SaiLogo(UmaCompra):
        def sair(self, i, df, lado):
            return i >= 3
    df = velas([1.0, 1.0, 1.0, 1.0, 1.25, 1.30])
    r = backtest.rodar(SaiLogo(i=1, sl=0.5, tp=0.5), df, ATIVO, 100.0)
    t = r.trades[0]
    assert t["motivo_saida"] == "logica" and t["saida"] == pytest.approx(1.25)


def test_determinismo():
    df = dados.sintetico(n=1200, tf="H1", semente=7)
    a = backtest.rodar(criar("ema_cross"), df, ATIVO, 100.0)
    b = backtest.rodar(criar("ema_cross"), df, ATIVO, 100.0)
    assert a.metricas == b.metricas and a.trades == b.trades


def test_recorte_de_periodo_nao_muda_o_passado():
    df = dados.sintetico(n=1500, tf="H1", semente=11)
    todo = backtest.rodar(criar("donchian"), df, ATIVO, 100.0)
    if not todo.trades:
        pytest.skip("sem trades na serie sintetica")
    meio = pd.Timestamp(todo.trades[len(todo.trades) // 2]["entrada_tempo"])
    cedo = backtest.rodar(criar("donchian"), df, ATIVO, 100.0, fim=meio)
    assert [t["entrada_tempo"] for t in cedo.trades] == \
           [t["entrada_tempo"] for t in todo.trades if pd.Timestamp(t["entrada_tempo"]) < meio]


# ---------- risco e metricas ----------

def test_lote_por_risco_e_lote_minimo():
    a = Ativo("S", ponto=0.0001, contrato=100000, lote_min=0.01, lote_passo=0.01)
    assert risco.calcular_lote(a, 1000.0, 0.0010, risco_pct=1.0) == pytest.approx(0.10)
    assert risco.calcular_lote(a, 10.0, 0.0500, risco_pct=1.0) == 0.0  # nem o minimo cabe
    assert risco.calcular_lote(a, 100.0, 0.0010) == pytest.approx(0.01)


def test_metricas_conhecidas():
    trades = [{"resultado": 2.0, "custo": 0.1, "motivo_saida": "tp", "saida_tempo": "2024-01-01"},
              {"resultado": -1.0, "custo": 0.1, "motivo_saida": "sl", "saida_tempo": "2024-02-01"},
              {"resultado": -1.0, "custo": 0.1, "motivo_saida": "sl", "saida_tempo": "2025-01-01"}]
    curva = pd.Series([100.0, 102.0, 101.0, 100.0], index=pd.date_range("2024-01-01", periods=4, freq="D"))
    m = metricas.calcular(trades, curva, 100.0)
    assert m["trades"] == 3 and m["acerto_pct"] == pytest.approx(33.33, abs=0.01)
    assert m["fator_lucro"] == pytest.approx(1.0) and m["maior_seq_perdas"] == 2
    assert m["dd_max"] == pytest.approx(2.0) and m["saidas"] == {"tp": 1, "sl": 2}
    assert list(m["por_ano"]) == ["2024", "2025"]


# ---------- estrategias ----------

@pytest.mark.parametrize("nome", sorted(REGISTRO))
def test_estrategia_roda_e_respeita_contrato(nome):
    e = criar(nome)
    df = dados.sintetico(n=3000, tf="H1", semente=3)
    r = backtest.rodar(e, df, ATIVO, 100.0)
    assert r.metricas["trades"] >= 0
    for t in r.trades:
        assert t["motivo_saida"] in ("sl", "tp", "logica", "fim", "morte")
        assert pd.Timestamp(t["saida_tempo"]) >= pd.Timestamp(t["entrada_tempo"])
    d = e.preparar(df)
    for i in range(e.aquecimento, min(e.aquecimento + 200, len(d))):
        s = e.sinal(i, d)
        assert s is None or (s.dist_sl > 0 and s.dist_tp > 0)


def test_parametro_desconhecido_falha():
    with pytest.raises(KeyError):
        criar("ema_cross", nao_existe=1)


def test_sinal_exige_stop_e_alvo():
    with pytest.raises(ValueError):
        Sinal(1, 0.0, 0.001)
