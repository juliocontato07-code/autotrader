"""A configuracao mora no computador do cliente e a chave dele nunca sai para a tela."""
import json
from pathlib import Path

import pytest

from autotrader import caminhos, config


@pytest.fixture
def casa(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTOTRADER_APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setenv("AUTOTRADER_DADOS", str(tmp_path / "dados"))
    return tmp_path


def test_sem_arquivo_vem_o_padrao(casa):
    cfg = config.ler()
    assert cfg["ia"]["modo"] == "gemini"
    assert cfg["ia"]["chave"] == ""
    assert cfg["atualizacao"]["checar"] is True


def test_o_padrao_lido_nao_pode_ser_alterado_por_quem_leu(casa):
    cfg = config.ler()
    cfg["ia"]["modo"] = "prompt"
    assert config.ler()["ia"]["modo"] == "gemini"


def test_grava_e_le(casa):
    config.mudar("ia.chave", "AIzaCHAVEDOCLIENTE")
    assert config.chave_ia() == "AIzaCHAVEDOCLIENTE"


def test_mudar_um_campo_nao_apaga_os_outros(casa):
    config.mudar("ia.chave", "AIza1234567890")
    config.mudar("painel.tema", "claro")
    cfg = config.ler()
    assert cfg["ia"]["chave"] == "AIza1234567890"
    assert cfg["painel"]["tema"] == "claro"
    assert cfg["ia"]["modo"] == "gemini"


def test_campo_novo_do_programa_aparece_em_config_antiga(casa):
    # uma versao nova acrescenta campo no PADRAO: a config antiga do cliente nao pode quebrar
    caminhos.arquivo_config().parent.mkdir(parents=True, exist_ok=True)
    caminhos.arquivo_config().write_text(json.dumps({"ia": {"chave": "K"}}), encoding="utf-8")
    cfg = config.ler()
    assert cfg["ia"]["chave"] == "K"
    assert cfg["painel"]["tema"] == "escuro"
    assert cfg["atualizacao"]["checar"] is True


def test_config_corrompida_volta_ao_padrao_em_vez_de_derrubar(casa):
    caminhos.arquivo_config().parent.mkdir(parents=True, exist_ok=True)
    caminhos.arquivo_config().write_text("{nao e json", encoding="utf-8")
    assert config.ler()["ia"]["modo"] == "gemini"


def test_a_config_fica_na_pasta_de_dados_do_cliente(casa, monkeypatch):
    # fora da pasta de instalacao: atualizacao nenhuma apaga a chave nem os robos
    config.mudar("ia.chave", "AIza1234567890")
    assert caminhos.arquivo_config().parent == caminhos.pasta_dados()
    # sem o atalho dos testes, e %APPDATA%\\AutoTrader
    monkeypatch.delenv("AUTOTRADER_DADOS")
    assert caminhos.pasta_dados() == Path(str(casa / "appdata")) / "AutoTrader"


def test_nao_sobra_temporario(casa):
    config.mudar("ia.chave", "AIza1234567890")
    sobrando = [p.name for p in caminhos.arquivo_config().parent.iterdir() if p.suffix == ".tmp"]
    assert sobrando == []


# -------------------------------------------------- o que vai para a tela

def test_a_tela_nunca_recebe_a_chave(casa):
    config.mudar("ia.chave", "AIzaSyCHAVESECRETA1234")
    visto = config.sem_chave_para_mostrar()
    assert visto["ia"]["chave"] == ""
    assert "AIzaSyCHAVESECRETA1234" not in json.dumps(visto)


def test_a_tela_recebe_so_o_fim_da_chave(casa):
    config.mudar("ia.chave", "AIzaSyCHAVESECRETA1234")
    visto = config.sem_chave_para_mostrar()
    assert visto["ia"]["tem_chave"] is True
    assert visto["ia"]["chave_final"] == "1234"


def test_chave_curta_nao_mostra_nem_o_fim(casa):
    config.mudar("ia.chave", "AIza")
    visto = config.sem_chave_para_mostrar()
    assert visto["ia"]["tem_chave"] is True
    assert visto["ia"]["chave_final"] == ""


def test_sem_chave_a_tela_sabe_que_falta(casa):
    visto = config.sem_chave_para_mostrar()
    assert visto["ia"]["tem_chave"] is False
    assert visto["ia"]["chave_final"] == ""


def test_esconder_a_chave_nao_apaga_a_chave_gravada(casa):
    config.mudar("ia.chave", "AIzaSyCHAVESECRETA1234")
    config.sem_chave_para_mostrar()
    assert config.chave_ia() == "AIzaSyCHAVESECRETA1234"


def test_chave_com_espaco_colado_por_engano(casa):
    config.mudar("ia.chave", "  AIzaSyABC  ")
    assert config.chave_ia() == "AIzaSyABC"


# ------------------------------------- o atalho dos testes vale no Windows tambem

def test_atalho_vale_no_windows(tmp_path, monkeypatch):
    # sem isto, rodar os testes num Windows mexe na pasta comum de verdade do MT5
    monkeypatch.setattr(caminhos.platform, "system", lambda: "Windows")
    monkeypatch.setenv("APPDATA", r"C:\Users\fulano\AppData\Roaming")
    monkeypatch.setenv("AUTOTRADER_APPDATA", str(tmp_path / "falso"))
    monkeypatch.delenv("AUTOTRADER_DADOS", raising=False)
    assert caminhos.pasta_dados() == tmp_path / "falso" / "AutoTrader"
    assert str(tmp_path) in str(caminhos.pasta_troca())
    assert "fulano" not in str(caminhos.pasta_troca())


def test_sem_o_atalho_o_windows_usa_o_appdata_de_verdade(tmp_path, monkeypatch):
    monkeypatch.setattr(caminhos.platform, "system", lambda: "Windows")
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.delenv("AUTOTRADER_APPDATA", raising=False)
    monkeypatch.delenv("AUTOTRADER_DADOS", raising=False)
    assert caminhos.pasta_dados() == tmp_path / "Roaming" / "AutoTrader"
    assert caminhos.raiz_metaquotes() == tmp_path / "Roaming" / "MetaQuotes" / "Terminal"
