"""Testes do registro de robos."""
import json
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent



import pytest

import tests.test_validador as tv
from autotrader.robos.registro import (MAGIC_BASE, ErroRegistro, Registro,
                                       VERSAO_EXECUTOR_ATUAL)


@pytest.fixture()
def reg(tmp_path, monkeypatch):
    # os caminhos leem as variaveis a cada chamada, entao nao precisa recarregar modulo
    monkeypatch.setenv("AUTOTRADER_DADOS", str(tmp_path / "dados"))
    monkeypatch.setenv("AUTOTRADER_APPDATA", str(tmp_path / "appdata"))
    return Registro()


def criar(reg, nome="Robo 1", demo=True, valor=100.0, saldo=1000.0, login=1, srv="Demo"):
    return reg.criar(nome=nome, estrategia=tv.base(), conta_login=login, conta_servidor=srv,
                     demo=demo, valor_alocado=valor, saldo_disponivel=saldo)


def test_cria_e_persiste(reg):
    r = criar(reg)
    assert r.magic > MAGIC_BASE
    assert r.versao_executor == VERSAO_EXECUTOR_ATUAL
    assert r.ligado is False
    outro = Registro(reg.caminho)
    assert [x.id for x in outro.todos()] == [r.id]
    assert outro.pegar(r.id).nome == "Robo 1"


def test_magic_unico(reg):
    a = criar(reg, nome="A")
    b = criar(reg, nome="B")
    assert a.magic != b.magic


def test_nome_vazio_recusado(reg):
    with pytest.raises(ErroRegistro):
        criar(reg, nome="   ")


def test_nome_repetido_na_mesma_conta(reg):
    criar(reg, nome="Igual")
    with pytest.raises(ErroRegistro):
        criar(reg, nome="igual")


def test_nome_repetido_em_outra_conta_pode(reg):
    criar(reg, nome="Igual", login=1, srv="Demo")
    r = criar(reg, nome="Igual", login=2, srv="Demo")
    assert r.nome == "Igual"


def test_valor_acima_do_saldo(reg):
    with pytest.raises(ErroRegistro):
        criar(reg, valor=2000.0, saldo=1000.0)


def test_valor_zero(reg):
    with pytest.raises(ErroRegistro):
        criar(reg, valor=0.0)


def test_sem_saldo_informado_nao_bloqueia(reg):
    r = reg.criar(nome="Livre", estrategia=tv.base(), conta_login=1, conta_servidor="Demo",
                  demo=True, valor_alocado=999999.0)
    assert r.valor_alocado == 999999.0


def test_estrategia_invalida(reg):
    e = tv.base()
    del e["saida"]["stop"]
    with pytest.raises(ErroRegistro) as ex:
        reg.criar(nome="Ruim", estrategia=e, conta_login=1, conta_servidor="D",
                  demo=True, valor_alocado=10.0)
    assert "stop" in str(ex.value)


def test_estrategia_congelada(reg):
    e = tv.base()
    r = reg.criar(nome="Congela", estrategia=e, conta_login=1, conta_servidor="D",
                  demo=True, valor_alocado=10.0)
    e["ativo"] = "OUTRO"
    gravada = json.loads(open(r.arquivo_estrategia, encoding="utf-8").read())
    assert gravada["ativo"] == r.ativo != "OUTRO"


def test_enviar_para_real(reg):
    d = criar(reg, nome="Na demo", demo=True, valor=100.0)
    reg.ligar(d.id, True)
    r = reg.enviar_para_real(d.id, conta_login=99, conta_servidor="Real",
                             valor_alocado=50.0, saldo_disponivel=500.0)
    assert r.id != d.id
    assert r.demo is False
    assert r.origem_robo_id == d.id
    assert r.valor_alocado == 50.0
    assert r.ligado is False          # comeca do zero, desligado
    assert r.magic != d.magic
    assert reg.pegar(d.id).ligado is True    # o da demo continua intacto


def test_enviar_para_real_duas_vezes_recusa_segunda(reg):
    d = criar(reg, nome="X", demo=True)
    r = reg.enviar_para_real(d.id, conta_login=99, conta_servidor="Real", valor_alocado=10.0)
    with pytest.raises(ErroRegistro):
        reg.enviar_para_real(r.id, conta_login=99, conta_servidor="Real", valor_alocado=10.0)


def test_ligar_desligar(reg):
    r = criar(reg)
    reg.ligar(r.id, True, fechar_ao_desligar=True)
    from autotrader.mt5 import ponte
    cfg = json.loads((ponte.pasta_robo(r.id) / "config.json").read_text(encoding="utf-8"))
    assert cfg["ligado"] is True and cfg["fechar_ao_desligar"] is True
    reg.ligar(r.id, False)
    cfg = json.loads((ponte.pasta_robo(r.id) / "config.json").read_text(encoding="utf-8"))
    assert cfg["ligado"] is False


def test_realocar(reg):
    r = criar(reg, valor=100.0, saldo=1000.0)
    reg.realocar(r.id, 250.0, saldo_disponivel=1000.0)
    assert reg.pegar(r.id).valor_alocado == 250.0
    with pytest.raises(ErroRegistro):
        reg.realocar(r.id, 5000.0, saldo_disponivel=1000.0)


def test_apagar_pede_desligar(reg):
    r = criar(reg)
    reg.ligar(r.id, True)
    with pytest.raises(ErroRegistro):
        reg.apagar(r.id)
    reg.ligar(r.id, False)
    reg.apagar(r.id)
    assert reg.ids() == []


def test_trocar_versao_executor_so_quando_pedido(reg):
    r = criar(reg)
    assert r.versao_executor == VERSAO_EXECUTOR_ATUAL
    reg.trocar_versao_executor(r.id, "2")
    assert reg.pegar(r.id).versao_executor == "2"
    assert Registro(reg.caminho).pegar(r.id).versao_executor == "2"


def test_posicao_no_escritorio(reg):
    pos = [criar(reg, nome=f"R{i}").posicao_escritorio for i in range(3)]
    assert pos == [0, 1, 2]


def test_robo_desconhecido(reg):
    with pytest.raises(ErroRegistro):
        reg.pegar("r_naoexiste")


def test_arquivo_corrompido_nao_derruba(reg, tmp_path):
    reg.caminho.write_text("{isso nao e json", encoding="utf-8")
    outro = Registro(reg.caminho)
    assert outro.todos() == []


def test_importar_o_modulo_nao_encosta_no_disco(tmp_path):
    """Nada de criar pasta so por ser importado.

    Ja houve um Registro() solto no fim do modulo: so de importar, ele criava
    %APPDATA%\\AutoTrader e lia robos.json antes de o programa decidir qualquer coisa.
    Num teste isso atropelava o isolamento; no cliente, criava pasta ate para `--versao`.
    """
    import subprocess
    import sys
    lar = tmp_path / "lar"
    lar.mkdir()
    amb = {k: v for k, v in os.environ.items()
           if k not in ("AUTOTRADER_DADOS", "AUTOTRADER_APPDATA")}
    amb["HOME"] = str(lar)
    amb["PYTHONPATH"] = str(RAIZ / "app")
    r = subprocess.run([sys.executable, "-c",
                        "import autotrader.robos.registro, autotrader.web.servidor"],
                       env=amb, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert list(lar.iterdir()) == []
