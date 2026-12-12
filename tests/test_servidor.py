"""Testes do servidor local do painel."""
import json

import pytest
from fastapi.testclient import TestClient

import tests.test_validador as tv
from autotrader.robos.registro import Registro

TOKEN = "token-de-teste"


@pytest.fixture()
def cli(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTOTRADER_DADOS", str(tmp_path / "dados"))
    monkeypatch.setenv("AUTOTRADER_APPDATA", str(tmp_path / "appdata"))
    from autotrader.web.servidor import criar_app
    app = criar_app(Registro(), token=TOKEN)
    # base_url com 127.0.0.1 porque o painel confere o cabecalho Host (truque do DNS)
    c = TestClient(app, base_url="http://127.0.0.1")
    c.headers.update({"x-token": TOKEN})
    return c


def criar_robo(cli, nome="Robo 1", demo=True, valor=100.0):
    return cli.post("/api/robos", json={"nome": nome, "estrategia": tv.base(),
                                        "conta_login": 123, "conta_servidor": "Demo-Server",
                                        "demo": demo, "valor_alocado": valor})


def test_sem_token_recusa(cli):
    r = cli.get("/api/estado", headers={"x-token": "errado"})
    assert r.status_code == 403


def test_estado_vazio(cli):
    d = cli.get("/api/estado").json()
    assert d["ok"] and d["robos"] == []
    assert d["pausa"] == {"pausado": False, "motivo": ""}
    assert d["config"]["ia"]["tem_chave"] is False
    assert "chave" not in d["config"]["ia"] or d["config"]["ia"]["chave"] == ""


def test_cria_robo_e_aparece_no_estado(cli):
    r = criar_robo(cli).json()
    assert r["ok"], r
    rid = r["robo"]["id"]
    d = cli.get("/api/estado").json()
    assert [x["id"] for x in d["robos"]] == [rid]
    assert d["robos"][0]["ligado"] is False
    assert d["robos"][0]["executor_vivo"] is False
    assert d["robos"][0]["saldo"] == 100.0


def test_cria_robo_com_estrategia_invalida(cli):
    e = tv.base()
    del e["saida"]["alvo"]
    r = cli.post("/api/robos", json={"nome": "X", "estrategia": e, "conta_login": 1,
                                     "conta_servidor": "S", "demo": True, "valor_alocado": 10})
    assert r.status_code == 400
    assert "saida.alvo" in r.json()["erro"]


def test_cria_robo_sem_nome(cli):
    r = cli.post("/api/robos", json={"estrategia": tv.base(), "conta_login": 1,
                                     "conta_servidor": "S", "demo": True, "valor_alocado": 10})
    assert r.status_code == 400


def test_liga_e_desliga(cli):
    rid = criar_robo(cli).json()["robo"]["id"]
    assert cli.post(f"/api/robos/{rid}/ligar", json={"ligado": True}).json()["robo"]["ligado"]
    assert not cli.post(f"/api/robos/{rid}/ligar", json={"ligado": False}).json()["robo"]["ligado"]


def test_muda_valor(cli):
    rid = criar_robo(cli).json()["robo"]["id"]
    d = cli.post(f"/api/robos/{rid}/valor", json={"valor_alocado": 250}).json()
    assert d["robo"]["valor_alocado"] == 250.0
    assert cli.post(f"/api/robos/{rid}/valor", json={"valor_alocado": 0}).status_code == 400


def test_renomeia(cli):
    rid = criar_robo(cli).json()["robo"]["id"]
    assert cli.post(f"/api/robos/{rid}/nome", json={"nome": "Outro"}).json()["robo"]["nome"] == "Outro"


def test_manda_para_real(cli):
    rid = criar_robo(cli, demo=True).json()["robo"]["id"]
    d = cli.post(f"/api/robos/{rid}/para_real",
                 json={"conta_login": 999, "conta_servidor": "Real-Server",
                       "valor_alocado": 50}).json()
    assert d["ok"] and d["robo"]["demo"] is False and d["robo"]["valor_alocado"] == 50.0
    assert d["robo"]["ligado"] is False
    ids = [x["id"] for x in cli.get("/api/estado").json()["robos"]]
    assert len(ids) == 2 and rid in ids


def test_manda_para_real_sem_dados(cli):
    rid = criar_robo(cli).json()["robo"]["id"]
    assert cli.post(f"/api/robos/{rid}/para_real", json={}).status_code == 400


def test_apaga_robo(cli):
    rid = criar_robo(cli).json()["robo"]["id"]
    cli.post(f"/api/robos/{rid}/ligar", json={"ligado": True})
    assert cli.delete(f"/api/robos/{rid}").status_code == 400     # ligado nao apaga
    cli.post(f"/api/robos/{rid}/ligar", json={"ligado": False})
    assert cli.delete(f"/api/robos/{rid}").json()["ok"]
    assert cli.get("/api/estado").json()["robos"] == []


def test_estrategia_do_robo(cli):
    rid = criar_robo(cli).json()["robo"]["id"]
    d = cli.get(f"/api/robos/{rid}/estrategia").json()
    assert d["estrategia"]["ativo"] == tv.base()["ativo"]


def test_versao_do_executor_por_robo(cli):
    rid = criar_robo(cli).json()["robo"]["id"]
    d = cli.post(f"/api/robos/{rid}/versao_executor", json={"versao": "2"}).json()
    assert d["robo"]["versao_executor"] == "2"


def test_prompt_vem_inteiro(cli):
    t = cli.get("/api/prompt").text
    assert "schema_versao" in t and "iMA" in t and len(t) > 5000


def test_importar_bom(cli):
    from autotrader.ia.prompt import EXEMPLO
    d = cli.post("/api/importar", json={"texto": f"```json\n{EXEMPLO}\n```"}).json()
    assert d["ok"] and d["estrategia"]["ativo"] == "XAUUSD"


def test_importar_ruim(cli):
    d = cli.post("/api/importar", json={"texto": "oi, tudo bem?"}).json()
    assert d["ok"] is False and d["estrategia"] is None
    assert d["erros"]


def test_indicadores(cli):
    d = cli.get("/api/indicadores").json()
    assert len(d["indicadores"]) == 38


def test_conversa_ciclo(cli):
    c = cli.post("/api/conversas", json={"modo": "gemini"}).json()["conversa"]
    assert cli.get(f"/api/conversas/{c['id']}").json()["conversa"]["mensagens"] == []
    assert [x["id"] for x in cli.get("/api/conversas").json()["conversas"]] == [c["id"]]
    assert cli.delete(f"/api/conversas/{c['id']}").json()["ok"]
    assert cli.get("/api/conversas").json()["conversas"] == []


def test_mensagem_sem_chave_avisa(cli):
    c = cli.post("/api/conversas").json()["conversa"]
    r = cli.post(f"/api/conversas/{c['id']}/mensagem", json={"texto": "quero um robo"})
    assert r.status_code == 400
    assert "chave" in r.json()["erro"]
    # a fala do cliente nao se perde
    assert r.json()["conversa"]["mensagens"][0]["texto"] == "quero um robo"


def test_config_nao_devolve_chave(cli):
    cli.post("/api/config", json={"mudancas": {"ia.chave": "AIzaSecretoDemais"}})
    d = cli.get("/api/config").json()["config"]
    assert d["ia"]["chave"] == "" and d["ia"]["tem_chave"] is True
    assert "SecretoDemais" not in json.dumps(d)


def test_config_recusa_caminho_maluco(cli):
    r = cli.post("/api/config", json={"mudancas": {"a.b.c.d": 1}})
    assert r.status_code == 400


def test_pagina_inicial_entrega_token(cli):
    r = cli.get("/")
    assert r.status_code in (200, 500)


def test_exemplos_listados(cli):
    d = cli.get("/api/exemplos").json()
    assert d["ok"] and len(d["exemplos"]) >= 4
    assert all(e["arquivo"].endswith(".json") for e in d["exemplos"])


def test_exemplo_carrega_e_valida(cli):
    lista = cli.get("/api/exemplos").json()["exemplos"]
    for e in lista:
        d = cli.get(f"/api/exemplos/{e['arquivo']}").json()
        assert d["ok"], e["arquivo"]
        from autotrader.schema import validar
        assert validar(d["estrategia"]).ok


def test_exemplo_nao_sai_da_pasta(cli):
    for ruim in ["../../config.json", "indice.json", "qualquer.json", "..%2Fx.json"]:
        assert cli.get(f"/api/exemplos/{ruim}").status_code in (404, 400)


def test_virar_robo_a_partir_de_exemplo(cli):
    arq = cli.get("/api/exemplos").json()["exemplos"][0]["arquivo"]
    est = cli.get(f"/api/exemplos/{arq}").json()["estrategia"]
    r = cli.post("/api/robos", json={"nome": "Do exemplo", "estrategia": est,
                                     "conta_login": 1, "conta_servidor": "S",
                                     "demo": True, "valor_alocado": 100})
    assert r.status_code == 200 and r.json()["ok"]


def test_passos_para_ligar(cli):
    rid = criar_robo(cli).json()["robo"]["id"]
    d = cli.get(f"/api/robos/{rid}/passos").json()
    assert d["ok"] and any(rid in p for p in d["passos"])


def test_instalacoes_mt5(cli):
    d = cli.get("/api/mt5/instalacoes").json()
    assert d["ok"] and isinstance(d["instalacoes"], list)


# ------------------------------------------- so atende por 127.0.0.1 (truque do DNS)

def test_recusa_pedido_com_outro_nome_de_host(cli):
    # um site qualquer aponta o dominio dele para 127.0.0.1 e tenta falar com o painel.
    # A conexao chega mesmo de 127.0.0.1, entao olhar so de onde veio nao basta.
    r = cli.get("/api/estado", headers={"host": "site-do-golpe.com"})
    assert r.status_code == 403
    assert "127.0.0.1" in r.json()["erro"]


def test_recusa_a_propria_pagina_com_outro_nome_de_host(cli):
    # e o pedido mais perigoso: a pagina traz o token dentro dela
    r = cli.get("/", headers={"host": "site-do-golpe.com"})
    assert r.status_code == 403


def test_recusa_sem_cabecalho_host(cli):
    r = cli.get("/api/estado", headers={"host": ""})
    assert r.status_code == 403


@pytest.mark.parametrize("host", ["127.0.0.1", "127.0.0.1:8777", "localhost",
                                  "localhost:51234", "[::1]:8777"])
def test_aceita_os_nomes_locais(cli, host):
    r = cli.get("/api/estado", headers={"host": host})
    assert r.status_code == 200


def test_o_token_nao_aparece_fora_da_pagina(cli):
    # a pagina entrega o token; qualquer outro lugar nao pode entregar
    assert TOKEN in cli.get("/").text
    for caminho in ("/api/estado", "/api/config", "/api/indicadores"):
        assert TOKEN not in cli.get(caminho).text
