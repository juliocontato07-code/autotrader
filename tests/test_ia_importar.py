"""O cliente cola a resposta da IA do jeito que ela veio. Nada passa sem o validador."""
import json
from pathlib import Path

import pytest

from autotrader.ia import extrair, importar

EXEMPLO = Path(__file__).resolve().parent.parent / "app" / "autotrader" / "schema" / "exemplos"


@pytest.fixture(scope="module")
def boa():
    return json.loads((EXEMPLO / "cruzamento_de_medias.json").read_text(encoding="utf-8"))


def test_json_cru(boa):
    r = importar(json.dumps(boa))
    assert r.ok and r.aviso_formato == ""
    assert r.estrategia["nome"] == boa["nome"]


def test_dentro_de_bloco_de_codigo_com_conversa_em_volta(boa):
    texto = ("Claro! Montei a estrategia que voce pediu:\n\n```json\n"
             + json.dumps(boa, indent=2)
             + "\n```\n\nQualquer ajuste me chame.")
    r = importar(texto)
    assert r.ok, r.resultado.texto()


def test_bloco_sem_a_palavra_json(boa):
    r = importar("Segue:\n```\n" + json.dumps(boa) + "\n```")
    assert r.ok, r.resultado.texto()


def test_virgula_sobrando_e_corrigida_e_avisada(boa):
    bruto = json.dumps(boa)
    r = importar(bruto[:-1] + ",}")
    assert r.ok
    assert "virgula sobrando" in r.aviso_formato
    assert any("virgula" in a.mensagem for a in r.resultado.avisos)


def test_aspas_curvas_de_copiar_e_colar(boa):
    bruto = json.dumps(boa).replace('"nome"', '“nome”')
    r = importar(bruto)
    assert r.ok, r.resultado.texto()


@pytest.mark.parametrize("chave", ["estrategia", "strategy", "resultado"])
def test_embrulhado_e_desembrulhado(boa, chave):
    r = importar(json.dumps({chave: boa}))
    assert r.ok, r.resultado.texto()
    assert chave in r.aviso_formato


def test_embrulhado_duas_vezes(boa):
    r = importar(json.dumps({"resposta": {"estrategia": boa}}))
    assert r.ok, r.resultado.texto()


def test_embrulho_de_mais_niveis_nao_passa(boa):
    # trava em 3 niveis: mais que isso nao e resposta de IA, e outra coisa
    r = importar(json.dumps({"a": {"b": {"c": {"d": boa}}}}))
    assert not r.ok


def test_nao_desembrulha_quando_a_raiz_ja_e_estrategia(boa):
    r = importar(json.dumps(boa))
    assert r.aviso_formato == ""


def test_texto_vazio():
    estrategia, aviso = extrair("   ")
    assert estrategia is None
    assert "cole a resposta" in aviso


def test_texto_sem_json_nenhum():
    r = importar("nao consegui montar essa estrategia, me de mais detalhes")
    assert not r.ok
    assert "nao achei um JSON" in r.resultado.erros[0].mensagem


def test_texto_gigante_e_recusado_antes_de_tentar():
    r = importar("{" + "a" * 400_001)
    assert not r.ok
    assert "grande demais" in r.resultado.erros[0].mensagem


def test_json_quebrado_diz_onde(boa):
    bruto = json.dumps(boa).replace('"nome"', 'nome', 1)
    r = importar(bruto)
    assert not r.ok
    assert "linha" in r.resultado.erros[0].mensagem


def test_json_valido_mas_estrategia_invalida_cai_no_validador(boa):
    boa = dict(boa)
    boa.pop("saida")
    r = importar(json.dumps(boa))
    assert not r.ok
    assert r.estrategia is None
    assert any(e.campo.startswith("saida") for e in r.resultado.erros)


def test_estrategia_sem_stop_nao_passa(boa):
    ruim = json.loads(json.dumps(boa))
    ruim["saida"].pop("stop", None)
    r = importar(json.dumps(ruim))
    assert not r.ok


def test_lista_com_uma_estrategia_ainda_e_aproveitada(boa):
    # a IA responde [ {...} ]: o recorte do primeiro { ao ultimo } salva o cliente
    r = importar(json.dumps([boa]))
    assert r.ok, r.resultado.texto()


def test_lista_com_duas_estrategias_nao_passa(boa):
    r = importar(json.dumps([boa, boa]))
    assert not r.ok


def test_dois_blocos_pega_o_primeiro_que_vale(boa):
    texto = ("Primeiro rascunho:\n```json\n{\"nome\": \"incompleta\"}\n```\n"
             "Versao final:\n```json\n" + json.dumps(boa) + "\n```")
    r = importar(texto)
    # o primeiro bloco e JSON valido mas estrategia invalida: a importacao usa o primeiro
    # candidato que o json aceita, entao aqui o cliente ve o erro do rascunho
    assert not r.ok
    assert any("schema_versao" in e.campo or "nome" in e.campo for e in r.resultado.erros)


def test_como_dict_tem_tudo_que_a_tela_usa(boa):
    d = importar(json.dumps(boa)).como_dict()
    for campo in ("ok", "erros", "avisos", "aviso_formato", "estrategia"):
        assert campo in d
