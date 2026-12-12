"""A atualizacao em dois passos, e as regras que protegem o robo do cliente."""
import hashlib
import json

import pytest

from autotrader import atualizacao as a
from autotrader.mt5 import ponte


@pytest.fixture(autouse=True)
def pastas(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTOTRADER_DADOS", str(tmp_path / "dados"))
    monkeypatch.setenv("AUTOTRADER_APPDATA", str(tmp_path / "appdata"))


def versao(sha="a" * 64, numero="1.1"):
    return a.Versao.de_dict({"versao": numero, "url": "https://exemplo.com/x.exe", "sha256": sha})


def test_compara_versoes():
    assert a.maior("1.10", "1.2")
    assert not a.maior("1.2", "1.10")
    assert a.maior("2", "1.9.9")
    assert not a.maior("1.0.0", "1.0.0")


def test_recusa_url_insegura():
    with pytest.raises(a.ErroAtualizacao):
        a.Versao.de_dict({"versao": "1.1", "url": "http://x", "sha256": "a" * 64})


def test_recusa_sem_hash():
    with pytest.raises(a.ErroAtualizacao):
        a.Versao.de_dict({"versao": "1.1", "url": "https://x", "sha256": ""})


def test_recusa_versao_estranha():
    with pytest.raises(a.ErroAtualizacao):
        a.Versao.de_dict({"versao": "beta-x", "url": "https://x", "sha256": "a" * 64})


def test_instalar_sem_baixar_recusa():
    with pytest.raises(a.ErroAtualizacao):
        a.instalar(versao())
    assert ponte.entradas_pausadas() == (False, "")


def test_instalar_com_arquivo_trocado_joga_fora_e_nao_pausa():
    v = versao()
    arq = a.arquivo_baixado(v)
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_bytes(b"instalador de mentira")
    with pytest.raises(a.ErroAtualizacao) as ex:
        a.instalar(v)
    assert "nao confere" in str(ex.value)
    assert not arq.exists()
    assert ponte.entradas_pausadas() == (False, "")


def test_pausa_so_vale_para_entrada_nova(monkeypatch):
    conteudo = b"instalador"
    sha = hashlib.sha256(conteudo).hexdigest()
    v = versao(sha=sha)
    arq = a.arquivo_baixado(v)
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_bytes(conteudo)
    assert a.ja_baixada(v)

    # fora do Windows a instalacao nao roda, e a pausa tem que ser solta
    monkeypatch.setattr(a.sys, "platform", "linux")
    with pytest.raises(a.ErroAtualizacao):
        a.instalar(v)
    assert ponte.entradas_pausadas() == (False, "")


def test_pausa_fica_ligada_quando_a_instalacao_comeca(monkeypatch):
    conteudo = b"instalador"
    v = versao(sha=hashlib.sha256(conteudo).hexdigest())
    arq = a.arquivo_baixado(v)
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_bytes(conteudo)
    monkeypatch.setattr(a.sys, "platform", "win32")
    chamadas = []
    monkeypatch.setattr(a.subprocess, "Popen", lambda *args, **kw: chamadas.append(args))
    a.instalar(v)
    pausado, motivo = ponte.entradas_pausadas()
    assert pausado and "1.1" in motivo
    assert chamadas
    a.cancelar_pausa()
    assert ponte.entradas_pausadas() == (False, "")


def test_procurar_nao_derruba_sem_rede(monkeypatch):
    def falha(*args, **kw):
        raise OSError("sem rede")
    monkeypatch.setattr(a.urllib.request, "urlopen", falha)
    with pytest.raises(a.ErroAtualizacao):
        a.procurar("https://exemplo.com/versao.json", "1.0.0")
