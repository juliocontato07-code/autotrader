"""Descoberta de contas do MT5.

O que importa aqui: o painel nunca abre o MetaTrader sozinho, e nao refaz o aperto de mao com o
terminal a cada vez que a tela pergunta o estado (de 3 em 3 segundos).
"""
import json

import pytest

from autotrader.mt5 import contas, ponte
from autotrader.mt5.contas import Conta, SemMT5


@pytest.fixture(autouse=True)
def limpo(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTOTRADER_APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setenv("AUTOTRADER_DADOS", str(tmp_path / "dados"))
    contas.esquecer_cache()
    yield
    contas.esquecer_cache()


def status(robo_id, login, servidor, demo):
    ponte._gravar(ponte.pasta_robo(robo_id) / "status.json", {
        "robo_id": robo_id, "conta_login": login, "conta_servidor": servidor,
        "conta_moeda": "USD", "conta_demo": demo,
    })


# ------------------------------------------------- nao abrir o MT5 sozinho

def test_fora_do_windows_nao_ha_terminal(monkeypatch):
    monkeypatch.setattr(contas.platform, "system", lambda: "Linux")
    assert contas.terminal_aberto() is False


def test_fora_do_windows_a_biblioteca_nem_e_tentada(monkeypatch):
    monkeypatch.setattr(contas.platform, "system", lambda: "Linux")
    with pytest.raises(SemMT5) as ex:
        contas.conta_do_terminal()
    assert "Windows" in str(ex.value)


def test_com_o_mt5_fechado_nao_chama_initialize(monkeypatch):
    chamou = []

    class FalsoMT5:
        def initialize(self, **kw):
            chamou.append(kw)
            return True

    monkeypatch.setattr(contas, "_mt5", lambda: FalsoMT5())
    monkeypatch.setattr(contas, "terminal_aberto", lambda: False)
    with pytest.raises(SemMT5) as ex:
        contas.conta_do_terminal()
    assert "nao esta aberto" in str(ex.value)
    assert chamou == []          # e isto que impede o programa de abrir o MetaTrader do cliente


def test_terminal_aberto_le_a_lista_de_processos(monkeypatch):
    monkeypatch.setattr(contas.platform, "system", lambda: "Windows")
    pedidos = []

    class Saida:
        stdout = "terminal64.exe   1234 Console   1   180.000 K"

    def falso_run(cmd, **kw):
        pedidos.append(cmd)
        return Saida()

    monkeypatch.setattr(contas.subprocess, "run", falso_run)
    assert contas.terminal_aberto() is True
    assert "tasklist" in pedidos[0][0]


def test_sem_o_processo_na_lista(monkeypatch):
    monkeypatch.setattr(contas.platform, "system", lambda: "Windows")

    class Saida:
        stdout = "INFORMACOES: nenhuma tarefa em execucao corresponde aos criterios."

    monkeypatch.setattr(contas.subprocess, "run", lambda cmd, **kw: Saida())
    assert contas.terminal_aberto() is False


def test_se_a_lista_de_processos_falhar_deixa_tentar(monkeypatch):
    monkeypatch.setattr(contas.platform, "system", lambda: "Windows")

    def explode(cmd, **kw):
        raise OSError("tasklist sumiu")

    monkeypatch.setattr(contas.subprocess, "run", explode)
    assert contas.terminal_aberto() is True


# ---------------------------------------------------------------- o cache

def conta_falsa(login=111):
    return Conta(login=login, servidor="Corretora-Demo", moeda="USD", demo=True,
                 saldo=1000.0, livre=900.0, origem="mt5")


def test_a_tela_perguntando_varias_vezes_so_fala_uma_vez_com_o_terminal(monkeypatch):
    vezes = []
    monkeypatch.setattr(contas, "conta_do_terminal",
                        lambda *a, **k: (vezes.append(1), conta_falsa())[1])
    for _ in range(10):
        contas.conta_do_terminal_guardada()
    assert len(vezes) == 1


def test_o_cache_guarda_tambem_a_ausencia_de_terminal(monkeypatch):
    vezes = []

    def sem(*a, **k):
        vezes.append(1)
        raise SemMT5("fechado")

    monkeypatch.setattr(contas, "conta_do_terminal", sem)
    for _ in range(5):
        assert contas.conta_do_terminal_guardada() is None
    assert len(vezes) == 1


def test_esquecer_cache_manda_perguntar_de_novo(monkeypatch):
    vezes = []
    monkeypatch.setattr(contas, "conta_do_terminal",
                        lambda *a, **k: (vezes.append(1), conta_falsa())[1])
    contas.conta_do_terminal_guardada()
    contas.esquecer_cache()
    contas.conta_do_terminal_guardada()
    assert len(vezes) == 2


def test_o_cache_vence(monkeypatch):
    vezes = []
    monkeypatch.setattr(contas, "conta_do_terminal",
                        lambda *a, **k: (vezes.append(1), conta_falsa())[1])
    relogio = [1000.0]
    monkeypatch.setattr(contas.time, "monotonic", lambda: relogio[0])
    contas.conta_do_terminal_guardada()
    relogio[0] += contas.CACHE_SEGUNDOS + 1
    contas.conta_do_terminal_guardada()
    assert len(vezes) == 2


# ---------------------------------------------------------------- listar

def test_sem_mt5_a_lista_vem_dos_status(monkeypatch):
    monkeypatch.setattr(contas, "conta_do_terminal_guardada", lambda: None)
    status("r1", 5551234, "Corretora-Demo", True)
    status("r2", 7778888, "Corretora-Real", False)
    lista = contas.listar(["r1", "r2"])
    assert [c.chave for c in lista] == ["5551234@Corretora-Demo", "7778888@Corretora-Real"]
    assert [c.tipo for c in lista] == ["demo", "real"]


def test_a_demo_vem_antes_da_real(monkeypatch):
    monkeypatch.setattr(contas, "conta_do_terminal_guardada", lambda: None)
    status("r1", 2, "B", False)
    status("r2", 1, "A", True)
    assert [c.tipo for c in contas.listar(["r1", "r2"])] == ["demo", "real"]


def test_a_conta_do_terminal_tem_prioridade_porque_traz_saldo(monkeypatch):
    status("r1", 111, "Corretora-Demo", True)
    monkeypatch.setattr(contas, "conta_do_terminal_guardada", lambda: conta_falsa(111))
    lista = contas.listar(["r1"])
    assert len(lista) == 1
    assert lista[0].saldo == 1000.0
    assert lista[0].origem == "mt5"


def test_status_sem_conta_e_ignorado(monkeypatch):
    monkeypatch.setattr(contas, "conta_do_terminal_guardada", lambda: None)
    ponte._gravar(ponte.pasta_robo("r1") / "status.json", {"robo_id": "r1"})
    assert contas.listar(["r1"]) == []


def test_dois_robos_na_mesma_conta_viram_uma_conta_so(monkeypatch):
    monkeypatch.setattr(contas, "conta_do_terminal_guardada", lambda: None)
    status("r1", 999, "X", True)
    status("r2", 999, "X", True)
    assert len(contas.listar(["r1", "r2"])) == 1


def test_como_dict_tem_chave_e_tipo():
    d = conta_falsa().como_dict()
    assert d["chave"] == "111@Corretora-Demo"
    assert d["tipo"] == "demo"
    assert d["livre"] == 900.0
