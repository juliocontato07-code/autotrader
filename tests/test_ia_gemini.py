"""A conversa com o Gemini e a traducao dos erros do Google para portugues.

Nenhum teste aqui toca a internet: urlopen e trocado por um dublê.
"""
import io
import json
import urllib.error

import pytest

from autotrader.ia import gemini
from autotrader.ia.gemini import ErroIA


class FalsaResposta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def chamadas(monkeypatch):
    """Guarda o que foi pedido e devolve o que o teste mandar."""
    registro = {"urls": [], "corpos": []}

    def montar(resposta):
        def falso(req, timeout=None):
            registro["urls"].append(req.full_url)
            registro["corpos"].append(json.loads(req.data.decode()) if req.data else None)
            if isinstance(resposta, Exception):
                raise resposta
            return FalsaResposta(json.dumps(resposta).encode())
        monkeypatch.setattr(gemini.urllib.request, "urlopen", falso)
        return registro

    registro["montar"] = montar
    return registro


def erro_http(codigo, mensagem=""):
    corpo = json.dumps({"error": {"message": mensagem}}).encode()
    return urllib.error.HTTPError("u", codigo, "x", {}, io.BytesIO(corpo))


def fala(texto):
    return {"candidates": [{"content": {"parts": [{"text": texto}]}}]}


# ------------------------------------------------------------------ conversar

def test_conversar_devolve_o_texto(chamadas):
    chamadas["montar"](fala("ola"))
    r = gemini.conversar([{"papel": "cliente", "texto": "oi"}], "K1")
    assert r.texto == "ola"


def test_a_chave_vai_na_url_e_nao_no_corpo(chamadas):
    chamadas["montar"](fala("ok"))
    gemini.conversar([{"papel": "cliente", "texto": "oi"}], "minha-chave")
    assert "key=minha-chave" in chamadas["urls"][0]
    assert "minha-chave" not in json.dumps(chamadas["corpos"][0])


def test_os_papeis_viram_user_e_model(chamadas):
    chamadas["montar"](fala("ok"))
    gemini.conversar([
        {"papel": "cliente", "texto": "quero comprar no cruzamento"},
        {"papel": "ia", "texto": "qual ativo?"},
        {"papel": "cliente", "texto": "EURUSD"},
    ], "K1")
    papeis = [c["role"] for c in chamadas["corpos"][0]["contents"]]
    assert papeis == ["user", "model", "user"]


def test_mensagem_vazia_no_meio_e_descartada(chamadas):
    chamadas["montar"](fala("ok"))
    gemini.conversar([
        {"papel": "cliente", "texto": "oi"},
        {"papel": "ia", "texto": "   "},
        {"papel": "cliente", "texto": "segue"},
    ], "K1")
    assert len(chamadas["corpos"][0]["contents"]) == 2


def test_conversa_longa_e_cortada_no_limite(chamadas):
    chamadas["montar"](fala("ok"))
    muitas = [{"papel": "cliente", "texto": f"m{i}"} for i in range(gemini.MAX_TURNOS + 20)]
    gemini.conversar(muitas, "K1")
    assert len(chamadas["corpos"][0]["contents"]) == gemini.MAX_TURNOS


def test_vai_com_o_prompt_de_sistema(chamadas):
    chamadas["montar"](fala("ok"))
    gemini.conversar([{"papel": "cliente", "texto": "oi"}], "K1")
    sistema = chamadas["corpos"][0]["systemInstruction"]["parts"][0]["text"]
    assert "schema_versao" in sistema


def test_sem_chave_nao_chama_o_google(chamadas):
    chamadas["montar"](fala("ok"))
    with pytest.raises(ErroIA) as ex:
        gemini.conversar([{"papel": "cliente", "texto": "oi"}], "  ")
    assert "chave" in str(ex.value)
    assert chamadas["urls"] == []


def test_sem_mensagem_nao_chama_o_google(chamadas):
    chamadas["montar"](fala("ok"))
    with pytest.raises(ErroIA):
        gemini.conversar([], "K1")
    assert chamadas["urls"] == []


# ------------------------------------------------- erros do Google, em portugues

@pytest.mark.parametrize("codigo,detalhe,pedaco", [
    (400, "API key not valid. Please pass a valid API key.", "nao foi aceita"),
    (401, "", "recusou a chave"),
    (403, "", "recusou a chave"),
    (429, "", "limite do plano gratuito"),
    (404, "", "nao existe mais"),
    (500, "", "falhou agora"),
    (503, "", "falhou agora"),
])
def test_traduz_o_codigo_http(chamadas, codigo, detalhe, pedaco):
    chamadas["montar"](erro_http(codigo, detalhe))
    with pytest.raises(ErroIA) as ex:
        gemini.conversar([{"papel": "cliente", "texto": "oi"}], "K1")
    assert pedaco in str(ex.value)


def test_erro_desconhecido_mostra_o_codigo(chamadas):
    chamadas["montar"](erro_http(418, "sou um bule"))
    with pytest.raises(ErroIA) as ex:
        gemini.conversar([{"papel": "cliente", "texto": "oi"}], "K1")
    assert "418" in str(ex.value) and "bule" in str(ex.value)


def test_sem_internet(chamadas):
    chamadas["montar"](urllib.error.URLError("sem rede"))
    with pytest.raises(ErroIA) as ex:
        gemini.conversar([{"papel": "cliente", "texto": "oi"}], "K1")
    assert "internet" in str(ex.value)


def test_nenhuma_mensagem_de_erro_vaza_ingles_cru(chamadas):
    chamadas["montar"](erro_http(429))
    with pytest.raises(ErroIA) as ex:
        gemini.conversar([{"papel": "cliente", "texto": "oi"}], "K1")
    assert "quota" not in str(ex.value).lower()


# ------------------------------------------------------- respostas estranhas

def test_resposta_bloqueada_pelo_filtro(chamadas):
    chamadas["montar"]({"promptFeedback": {"blockReason": "SAFETY"}})
    with pytest.raises(ErroIA) as ex:
        gemini.conversar([{"papel": "cliente", "texto": "oi"}], "K1")
    assert "bloqueou" in str(ex.value)


def test_resposta_cortada_por_tamanho(chamadas):
    chamadas["montar"]({"candidates": [{"content": {"parts": []}, "finishReason": "MAX_TOKENS"}]})
    with pytest.raises(ErroIA) as ex:
        gemini.conversar([{"papel": "cliente", "texto": "oi"}], "K1")
    assert "tamanho" in str(ex.value)


def test_resposta_em_branco(chamadas):
    chamadas["montar"]({"candidates": [{"content": {"parts": []}}]})
    with pytest.raises(ErroIA) as ex:
        gemini.conversar([{"papel": "cliente", "texto": "oi"}], "K1")
    assert "branco" in str(ex.value)


def test_partes_em_pedacos_sao_juntadas(chamadas):
    chamadas["montar"]({"candidates": [{"content": {"parts": [
        {"text": '{"nome": '}, {"text": '"X"}'}]}}]})
    r = gemini.conversar([{"papel": "cliente", "texto": "oi"}], "K1")
    assert r.texto == '{"nome": "X"}'


# ----------------------------------------------------------------- modelos

def modelos(*nomes):
    return {"models": [{"name": f"models/{n}", "supportedGenerationMethods": ["generateContent"]}
                       for n in nomes]}


def test_listar_modelos_tira_o_prefixo_e_ordena(chamadas):
    chamadas["montar"](modelos("gemini-pro", "gemini-flash-latest"))
    assert gemini.listar_modelos("K1") == ["gemini-flash-latest", "gemini-pro"]


def test_listar_modelos_ignora_quem_nao_conversa(chamadas):
    chamadas["montar"]({"models": [
        {"name": "models/text-embedding-004", "supportedGenerationMethods": ["embedContent"]},
        {"name": "models/gemini-flash-latest", "supportedGenerationMethods": ["generateContent"]},
    ]})
    assert gemini.listar_modelos("K1") == ["gemini-flash-latest"]


def test_escolher_modelo_prefere_flash(chamadas):
    chamadas["montar"](modelos("gemini-3-pro", "gemini-flash-latest", "gemini-flash-lite-latest"))
    assert gemini.escolher_modelo("K1") == "gemini-flash-latest"


def test_escolher_modelo_cai_para_flash_comum(chamadas):
    chamadas["montar"](modelos("gemini-2.0-flash", "gemini-2.5-pro"))
    assert gemini.escolher_modelo("K1") == "gemini-2.0-flash"


def test_escolher_modelo_cai_para_pro_se_nao_tiver_flash(chamadas):
    chamadas["montar"](modelos("gemini-2.5-pro"))
    assert gemini.escolher_modelo("K1") == "gemini-2.5-pro"


def test_escolher_modelo_nao_quebra_sem_rede(chamadas):
    chamadas["montar"](urllib.error.URLError("sem rede"))
    assert gemini.escolher_modelo("K1") == gemini.MODELO_PADRAO


def test_escolher_modelo_ignora_vision_e_embedding(chamadas):
    chamadas["montar"](modelos("gemini-flash-vision", "gemini-flash-latest"))
    assert gemini.escolher_modelo("K1") == "gemini-flash-latest"


def test_testar_chave_usa_um_pedido_minimo(chamadas):
    chamadas["montar"](fala("ok"))
    assert gemini.testar_chave("K1") == "ok"
    assert len(chamadas["corpos"][0]["contents"]) == 1
