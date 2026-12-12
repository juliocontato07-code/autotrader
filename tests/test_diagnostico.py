"""O semaforo do topo do painel: a luz tem que contar a verdade em cada situacao,
porque e nele que o cliente confia para saber se os robos conseguem operar."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

from autotrader.mt5.contas import Conta          # noqa: E402
from autotrader.web import servidor              # noqa: E402


def conta_mt5(algo=None, demo=True, saldo=1000.0):
    return Conta(login=123, servidor="Demo-Server", moeda="USD", demo=demo, nome="teste",
                 saldo=saldo, patrimonio=saldo, livre=saldo, corretora="Corretora X",
                 origem="mt5", algo_trading=algo)


def luz(d, chave):
    return next(i["luz"] for i in d["itens"] if i["chave"] == chave)


def texto(d, chave):
    return next(i["texto"] for i in d["itens"] if i["chave"] == chave)


@pytest.fixture
def sem_mt5(monkeypatch):
    monkeypatch.setattr(servidor.mod_contas, "terminal_aberto", lambda: False)


def test_sem_mt5_instalado_a_luz_e_vermelha(monkeypatch, sem_mt5):
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", lambda: [])
    d = servidor._diagnostico([], "", [])
    assert luz(d, "mt5") == "parado"
    assert "nao encontrado" in texto(d, "mt5")
    assert d["tudo_ok"] is False


def test_instalado_mas_fechado_e_amarelo(monkeypatch, sem_mt5):
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", lambda: ["x"])
    d = servidor._diagnostico([], "", [])
    assert luz(d, "mt5") == "atencao"
    assert "fechado" in texto(d, "mt5")


def test_aberto_sem_conta_logada_mostra_o_erro(monkeypatch):
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", lambda: ["x"])
    monkeypatch.setattr(servidor.mod_contas, "terminal_aberto", lambda: True)
    d = servidor._diagnostico([], "sem conta logada no terminal", [])
    assert luz(d, "mt5") == "atencao"
    assert texto(d, "mt5") == "sem conta logada no terminal"


def test_tudo_ligado_fica_verde(monkeypatch, sem_mt5):
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", lambda: ["x"])
    d = servidor._diagnostico([conta_mt5(algo=True)], "", [])
    assert luz(d, "mt5") == "ok" and luz(d, "conta") == "ok" and luz(d, "algo") == "ok"
    assert d["tudo_ok"] is True


def test_algo_trading_desligado_fica_vermelho_mesmo_sem_robo(monkeypatch, sem_mt5):
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", lambda: ["x"])
    d = servidor._diagnostico([conta_mt5(algo=False)], "", [])
    assert luz(d, "algo") == "parado"
    assert "DESLIGADO" in texto(d, "algo")
    assert d["tudo_ok"] is False


def test_sem_leitura_do_terminal_a_luz_do_algo_fica_cinza(monkeypatch, sem_mt5):
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", lambda: ["x"])
    d = servidor._diagnostico([], "", [])
    assert luz(d, "algo") == "nao_sei"
    assert luz(d, "conta") == "nao_sei"


def test_sem_terminal_o_estado_vem_dos_robos(monkeypatch, sem_mt5):
    """Com varios terminais, o painel so fala com um. Os outros contam pelo status."""
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", lambda: ["x"])
    assert luz(servidor._diagnostico([], "", [False, True]), "algo") == "parado"
    assert luz(servidor._diagnostico([], "", [True, True]), "algo") == "ok"


def test_o_terminal_manda_mais_que_o_status_dos_robos(monkeypatch, sem_mt5):
    """Se o terminal diz que esta ligado agora, um status velho de robo nao pode
    pintar a luz de vermelho: o do terminal e a leitura mais nova."""
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", lambda: ["x"])
    d = servidor._diagnostico([conta_mt5(algo=True)], "", [False])
    assert luz(d, "algo") == "ok"


def test_o_saldo_aparece_no_formato_brasileiro(monkeypatch, sem_mt5):
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", lambda: ["x"])
    d = servidor._diagnostico([conta_mt5(algo=True, saldo=12345.6)], "", [])
    assert "12.345,60" in texto(d, "conta")
    assert "(demo)" in texto(d, "conta")


def test_conta_real_aparece_como_real(monkeypatch, sem_mt5):
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", lambda: ["x"])
    d = servidor._diagnostico([conta_mt5(algo=True, demo=False)], "", [])
    assert "(real)" in texto(d, "conta")


def test_instalacoes_que_explodem_nao_derrubam_o_painel(monkeypatch, sem_mt5):
    def explode(): raise OSError("registro do Windows indisponivel")
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", explode)
    d = servidor._diagnostico([], "", [])
    assert luz(d, "mt5") == "parado"


def test_tem_sempre_as_tres_luzes(monkeypatch, sem_mt5):
    monkeypatch.setattr("autotrader.caminhos.instalacoes_mt5", lambda: ["x"])
    d = servidor._diagnostico([], "", [])
    assert [i["chave"] for i in d["itens"]] == ["mt5", "conta", "algo"]
    assert all(i["luz"] in ("ok", "atencao", "parado", "nao_sei") for i in d["itens"])
