"""A ponte de arquivos entre o painel e o executor dentro do MT5.

Tudo que o executor le passa por aqui, entao o que importa e: nunca arquivo pela metade, nunca
caractere que o leitor ANSI do MQL5 nao entende, e saber dizer quando o executor parou.
"""
import json
import os
import time

import pytest

from autotrader.mt5 import ponte


@pytest.fixture
def troca(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTOTRADER_APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setenv("AUTOTRADER_DADOS", str(tmp_path / "dados"))
    return tmp_path


def test_estrategia_vai_e_volta(troca):
    e = {"nome": "Teste", "schema_versao": 1}
    ponte.gravar_estrategia("r1", e)
    assert ponte.ler_estrategia("r1") == e


def test_arquivo_sai_em_ascii_puro(troca):
    # o executor le o arquivo como ANSI: acento tem que virar escape \\uXXXX
    ponte.gravar_estrategia("r1", {"nome": "Média móvel com ação"})
    bruto = (ponte.pasta_robo("r1") / "estrategia.json").read_bytes()
    assert all(b < 128 for b in bruto)
    assert json.loads(bruto.decode("ascii"))["nome"] == "Média móvel com ação"


def test_nao_sobra_arquivo_temporario(troca):
    ponte.gravar_estrategia("r1", {"nome": "X"})
    ponte.gravar_config("r1", magic=1, valor_alocado=10, ligado=True)
    sobrando = [p.name for p in ponte.pasta_robo("r1").iterdir() if p.suffix == ".tmp"]
    assert sobrando == []


def test_config_arredonda_o_valor_e_guarda_a_hora(troca):
    ponte.gravar_config("r1", magic=7700001, valor_alocado=123.456, ligado=True)
    d = json.loads((ponte.pasta_robo("r1") / "config.json").read_text())
    assert d["valor_alocado"] == 123.46
    assert d["magic"] == 7700001
    assert d["ligado"] is True
    assert d["gravado_em"] > 0


def test_config_regravada_substitui(troca):
    ponte.gravar_config("r1", magic=1, valor_alocado=10, ligado=True)
    ponte.gravar_config("r1", magic=1, valor_alocado=10, ligado=False)
    d = json.loads((ponte.pasta_robo("r1") / "config.json").read_text())
    assert d["ligado"] is False


def test_status_que_nao_existe(troca):
    assert ponte.ler_status("fantasma") is None


def test_status_recem_escrito_esta_vivo(troca):
    (ponte.pasta_robo("r1") / "status.json").write_text(json.dumps({"saldo": 100}))
    s = ponte.ler_status("r1")
    assert s["vivo"] is True
    assert s["saldo"] == 100
    assert s["idade_segundos"] < 5


def test_status_velho_nao_esta_vivo(troca):
    arq = ponte.pasta_robo("r1") / "status.json"
    arq.write_text(json.dumps({"saldo": 100}))
    antigo = time.time() - (ponte.STATUS_VELHO_SEGUNDOS + 10)
    os.utime(arq, (antigo, antigo))
    s = ponte.ler_status("r1")
    assert s["vivo"] is False
    assert s["idade_segundos"] > ponte.STATUS_VELHO_SEGUNDOS


def test_status_pela_metade_nao_derruba_o_painel(troca):
    (ponte.pasta_robo("r1") / "status.json").write_text('{"saldo": 100')
    assert ponte.ler_status("r1") is None


def test_status_vazio_nao_derruba_o_painel(troca):
    (ponte.pasta_robo("r1") / "status.json").write_text("")
    assert ponte.ler_status("r1") is None


def test_status_que_nao_e_objeto_e_ignorado(troca):
    (ponte.pasta_robo("r1") / "status.json").write_text("[1, 2, 3]")
    assert ponte.ler_status("r1") is None


# ------------------------------------------------------------------- pausa

def test_sem_arquivo_de_pausa_as_entradas_estao_liberadas(troca):
    assert ponte.entradas_pausadas() == (False, "")


def test_pausa_liga_e_desliga(troca):
    ponte.pausar_entradas(True, "instalando a versao 1.0.1")
    pausado, motivo = ponte.entradas_pausadas()
    assert pausado is True
    assert "1.0.1" in motivo
    ponte.pausar_entradas(False)
    assert ponte.entradas_pausadas() == (False, "")


def test_a_pausa_e_uma_so_para_todos_os_robos(troca):
    # e de proposito: a janela sem entradas e da instalacao, nao de um robo
    ponte.gravar_config("r1", magic=1, valor_alocado=10, ligado=True)
    ponte.gravar_config("r2", magic=2, valor_alocado=10, ligado=True)
    ponte.pausar_entradas(True, "x")
    arq = ponte.pasta_troca() / "pausa.json"
    assert arq.is_file()
    assert not (ponte.pasta_robo("r1") / "pausa.json").exists()


# ------------------------------------------------------------------ apagar

def test_apagar_robo_leva_os_arquivos_dele(troca):
    ponte.gravar_estrategia("r1", {"nome": "X"})
    ponte.gravar_config("r1", magic=1, valor_alocado=10, ligado=False)
    ponte.apagar_robo("r1")
    assert not (ponte.pasta_troca() / "robos" / "r1").exists()


def test_apagar_robo_que_nao_existe_nao_reclama(troca):
    ponte.apagar_robo("fantasma")


def test_apagar_um_robo_nao_mexe_no_outro(troca):
    ponte.gravar_estrategia("r1", {"nome": "A"})
    ponte.gravar_estrategia("r2", {"nome": "B"})
    ponte.apagar_robo("r1")
    assert ponte.ler_estrategia("r2") == {"nome": "B"}
