"""Testes do validador: o que ele tem que recusar e o que tem que aceitar."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from autotrader.schema import CATALOGO, validar

RAIZ = Path(__file__).resolve().parent.parent


def base() -> dict:
    return {
        "schema_versao": 1,
        "nome": "Cruzamento de medias",
        "ativo": "EURUSD",
        "timeframe": "H1",
        "indicadores": {
            "rapida": {"funcao": "iMA", "params": {"ma_period": 9, "ma_shift": 0,
                                                   "ma_method": "MODE_EMA", "applied_price": "PRICE_CLOSE"}},
            "lenta": {"funcao": "iMA", "params": {"ma_period": 21, "ma_shift": 0,
                                                  "ma_method": "MODE_EMA", "applied_price": "PRICE_CLOSE"}},
            "atr": {"funcao": "iATR", "params": {"ma_period": 14}},
        },
        "entrada": {
            "compra": {"juncao": "todas", "condicoes": [
                {"esquerda": {"tipo": "indicador", "id": "rapida", "linha": 0, "shift": 1},
                 "operador": "cruza_acima",
                 "direita": {"tipo": "indicador", "id": "lenta", "linha": 0, "shift": 1}}]},
            "venda": {"juncao": "todas", "condicoes": [
                {"esquerda": {"tipo": "indicador", "id": "rapida", "linha": 0, "shift": 1},
                 "operador": "cruza_abaixo",
                 "direita": {"tipo": "indicador", "id": "lenta", "linha": 0, "shift": 1}}]},
        },
        "saida": {
            "stop": {"tipo": "atr", "indicador": "atr", "multiplicador": 2.0},
            "alvo": {"tipo": "atr", "indicador": "atr", "multiplicador": 4.0},
        },
        "gestao": {"lote": {"modo": "minimo"}, "max_posicoes": 1, "drawdown_maximo_pct": 20.0},
        "janela": {"dias_semana": [1, 2, 3, 4, 5], "hora_inicio": "00:00", "hora_fim": "23:59",
                   "fechar_antes_fim_semana": True},
    }


def campos_com_erro(e: dict) -> set[str]:
    return {x.campo for x in validar(e).erros}


# ---------- a estrategia boa passa ----------

def test_estrategia_base_e_valida():
    r = validar(base())
    assert r.ok, r.texto()


def test_estrategia_so_de_compra_e_valida():
    e = base()
    del e["entrada"]["venda"]
    assert validar(e).ok


def test_estrategia_sem_indicador_so_preco():
    e = base()
    e["indicadores"] = {}
    e["entrada"] = {"compra": {"condicoes": [
        {"esquerda": {"tipo": "preco", "campo": "close", "shift": 1}, "operador": "sobe"}]}}
    e["saida"] = {"stop": {"tipo": "pontos", "valor": 200}, "alvo": {"tipo": "pontos", "valor": 400}}
    assert validar(e).ok, validar(e).texto()


# ---------- stop e alvo obrigatorios ----------

@pytest.mark.parametrize("falta", ["stop", "alvo"])
def test_sem_stop_ou_alvo_recusa(falta):
    e = base()
    del e["saida"][falta]
    assert f"saida.{falta}" in campos_com_erro(e)


def test_stop_zero_recusa():
    e = base()
    e["saida"]["stop"] = {"tipo": "pontos", "valor": 0}
    assert "saida.stop.valor" in campos_com_erro(e)


def test_stop_em_atr_exige_indicador_atr():
    e = base()
    e["saida"]["stop"] = {"tipo": "atr", "indicador": "rapida", "multiplicador": 2.0}
    assert "saida.stop.indicador" in campos_com_erro(e)

    e = base()
    e["saida"]["stop"] = {"tipo": "atr", "indicador": "nao_existe", "multiplicador": 2.0}
    assert "saida.stop.indicador" in campos_com_erro(e)


# ---------- indicadores ----------

def test_indicador_inexistente_recusa():
    e = base()
    e["indicadores"]["x"] = {"funcao": "iSuperTrend", "params": {}}
    assert "indicadores.x.funcao" in campos_com_erro(e)


def test_parametro_faltando_recusa():
    e = base()
    del e["indicadores"]["rapida"]["params"]["ma_method"]
    assert "indicadores.rapida.params.ma_method" in campos_com_erro(e)


def test_parametro_sobrando_recusa():
    e = base()
    e["indicadores"]["atr"]["params"]["applied_price"] = "PRICE_CLOSE"
    assert "indicadores.atr.params" in campos_com_erro(e)


def test_enum_invalido_recusa():
    e = base()
    e["indicadores"]["rapida"]["params"]["ma_method"] = "MODE_HULL"
    assert "indicadores.rapida.params.ma_method" in campos_com_erro(e)


def test_periodo_negativo_recusa():
    e = base()
    e["indicadores"]["atr"]["params"]["ma_period"] = -5
    assert "indicadores.atr.params.ma_period" in campos_com_erro(e)


def test_apelido_invalido_recusa():
    e = base()
    e["indicadores"]["Media Rapida"] = {"funcao": "iMA", "params": CATALOGO.params_sugeridos("iMA")}
    assert any(c.startswith("indicadores.") for c in campos_com_erro(e))


def test_timeframe_proprio_do_indicador():
    e = base()
    e["indicadores"]["lenta"]["timeframe"] = "H4"
    assert validar(e).ok
    e["indicadores"]["lenta"]["timeframe"] = "H5"
    assert "indicadores.lenta.timeframe" in campos_com_erro(e)


# ---------- linhas ----------

def test_linha_que_o_indicador_nao_tem_recusa():
    e = base()
    e["indicadores"]["macd"] = {"funcao": "iMACD", "params": CATALOGO.params_sugeridos("iMACD")}
    e["entrada"]["compra"]["condicoes"][0]["direita"] = {"tipo": "indicador", "id": "macd", "linha": 5,
                                                         "shift": 1}
    assert "entrada.compra.condicoes[0].direita.linha" in campos_com_erro(e)


def test_linha_de_sinal_do_macd_e_valida():
    e = base()
    e["indicadores"]["macd"] = {"funcao": "iMACD", "params": CATALOGO.params_sugeridos("iMACD")}
    e["entrada"]["compra"]["condicoes"][0] = {
        "esquerda": {"tipo": "indicador", "id": "macd", "linha": 0, "shift": 1},
        "operador": "cruza_acima",
        "direita": {"tipo": "indicador", "id": "macd", "linha": 1, "shift": 1}}
    assert validar(e).ok, validar(e).texto()


def test_gator_so_aceita_linhas_0_e_2():
    e = base()
    e["indicadores"]["gator"] = {"funcao": "iGator", "params": CATALOGO.params_sugeridos("iGator")}
    cond = {"esquerda": {"tipo": "indicador", "id": "gator", "linha": 1, "shift": 1},
            "operador": "maior", "direita": {"tipo": "numero", "valor": 0}}
    e["entrada"]["compra"]["condicoes"] = [cond]
    assert "entrada.compra.condicoes[0].esquerda.linha" in campos_com_erro(e)
    cond["esquerda"]["linha"] = 2
    assert validar(e).ok, validar(e).texto()


# ---------- condicoes ----------

def test_vela_em_formacao_recusada():
    e = base()
    e["entrada"]["compra"]["condicoes"][0]["esquerda"]["shift"] = 0
    assert "entrada.compra.condicoes[0].esquerda.shift" in campos_com_erro(e)


def test_indicador_nao_declarado_recusa():
    e = base()
    e["entrada"]["compra"]["condicoes"][0]["direita"]["id"] = "fantasma"
    assert "entrada.compra.condicoes[0].direita.id" in campos_com_erro(e)


def test_operador_invalido_recusa():
    e = base()
    e["entrada"]["compra"]["condicoes"][0]["operador"] = "quase_cruza"
    assert "entrada.compra.condicoes[0].operador" in campos_com_erro(e)


def test_numero_nao_cruza():
    e = base()
    e["entrada"]["compra"]["condicoes"][0]["esquerda"] = {"tipo": "numero", "valor": 50}
    assert "entrada.compra.condicoes[0].esquerda" in campos_com_erro(e)


def test_operador_de_um_lado_nao_leva_direita():
    e = base()
    e["entrada"]["compra"]["condicoes"][0] = {
        "esquerda": {"tipo": "preco", "campo": "close", "shift": 1}, "operador": "sobe",
        "direita": {"tipo": "numero", "valor": 1}}
    assert "entrada.compra.condicoes[0].direita" in campos_com_erro(e)


def test_entrada_sem_lado_recusa():
    e = base()
    e["entrada"] = {}
    assert "entrada" in campos_com_erro(e)


def test_entrada_sem_condicao_recusa():
    e = base()
    e["entrada"]["compra"]["condicoes"] = []
    assert "entrada.compra.condicoes" in campos_com_erro(e)


# ---------- gestao ----------

def test_lote_por_risco_exige_percentual():
    e = base()
    e["gestao"]["lote"] = {"modo": "risco"}
    assert "gestao.lote.risco_pct" in campos_com_erro(e)
    e["gestao"]["lote"] = {"modo": "risco", "risco_pct": 1.0}
    assert validar(e).ok


def test_lote_fixo_exige_valor():
    e = base()
    e["gestao"]["lote"] = {"modo": "fixo"}
    assert "gestao.lote.valor" in campos_com_erro(e)


def test_modo_de_lote_invalido_recusa():
    e = base()
    e["gestao"]["lote"] = {"modo": "martingale"}
    assert "gestao.lote.modo" in campos_com_erro(e)


def test_drawdown_fora_de_faixa_recusa():
    e = base()
    e["gestao"]["drawdown_maximo_pct"] = 150
    assert "gestao.drawdown_maximo_pct" in campos_com_erro(e)


def test_sem_drawdown_passa_mas_avisa():
    e = base()
    del e["gestao"]["drawdown_maximo_pct"]
    r = validar(e)
    assert r.ok and any(a.campo == "gestao.drawdown_maximo_pct" for a in r.avisos)


def test_perdas_seguidas_sem_pausa_recusa():
    e = base()
    e["gestao"]["max_perdas_seguidas"] = 3
    assert "gestao.pausa_apos_perdas_minutos" in campos_com_erro(e)


# ---------- janela ----------

def test_hora_invalida_recusa():
    e = base()
    e["janela"]["hora_inicio"] = "9h"
    assert "janela.hora_inicio" in campos_com_erro(e)


def test_dia_da_semana_invalido_recusa():
    e = base()
    e["janela"]["dias_semana"] = [1, 2, 9]
    assert "janela.dias_semana" in campos_com_erro(e)


def test_dia_repetido_recusa():
    e = base()
    e["janela"]["dias_semana"] = [1, 1, 2]
    assert "janela.dias_semana" in campos_com_erro(e)


# ---------- schema e campos estranhos ----------

def test_versao_de_schema_diferente_recusa():
    e = base()
    e["schema_versao"] = 99
    assert "schema_versao" in campos_com_erro(e)


def test_campo_inventado_recusa():
    e = base()
    e["alavancagem_secreta"] = 500
    assert "estrategia" in campos_com_erro(e)


def test_entrada_que_nao_e_objeto_recusa():
    for valor in ("texto", 5, [], None):
        e = base()
        e["entrada"] = valor
        assert not validar(e).ok


def test_json_que_nao_e_objeto_recusa():
    for valor in ("[]", "texto", 5, None, []):
        assert not validar(valor).ok


def test_resultado_em_dict_serializa():
    d = validar({}).como_dict()
    assert d["ok"] is False and json.dumps(d)


# ---------- todos os indicadores do catalogo funcionam no schema ----------

@pytest.mark.parametrize("fn", sorted(CATALOGO.indicadores))
def test_cada_indicador_do_catalogo_vale_numa_estrategia(fn):
    e = base()
    e["indicadores"] = {"alvo": {"funcao": fn, "params": CATALOGO.params_sugeridos(fn)},
                        "atr": {"funcao": "iATR", "params": {"ma_period": 14}}}
    linha = CATALOGO.linhas(fn)[0]
    e["entrada"] = {"compra": {"condicoes": [
        {"esquerda": {"tipo": "indicador", "id": "alvo", "linha": linha, "shift": 1},
         "operador": "sobe"}]}}
    r = validar(e)
    assert r.ok, f"{fn}: {r.texto()}"


def test_catalogo_tem_os_38():
    assert len(CATALOGO.indicadores) == 38
