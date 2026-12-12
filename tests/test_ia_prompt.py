"""O prompt tem que descrever exatamente o que o validador aceita."""
import json
import re

from autotrader.ia import (extrair, importar, prompt_completo, prompt_sistema,
                           referencia_indicadores)
from autotrader.ia.prompt import EXEMPLO
from autotrader.schema import CATALOGO, validar


def test_exemplo_do_prompt_e_valido():
    r = validar(json.loads(EXEMPLO))
    assert r.ok, r.texto()


def test_prompt_cita_todos_os_indicadores():
    ref = referencia_indicadores()
    faltando = [fn for fn in CATALOGO.indicadores if f"  {fn} (" not in ref]
    assert faltando == []


def test_prompt_cita_todos_os_parametros_e_linhas():
    ref = referencia_indicadores()
    for fn, spec in CATALOGO.indicadores.items():
        bloco = "\n".join(ref.split(f"  {fn} (")[1].splitlines()[:3])
        for p in spec["parametros"]:
            assert p["nome"] in bloco, (fn, p["nome"])
        for l in spec["linhas"]:
            assert f"{l['indice']}={l['nome']}" in bloco, (fn, l)


def test_prompt_cita_todos_os_enums():
    p = prompt_completo()
    for nome, valores in CATALOGO.enums.items():
        assert nome in p
        for v in valores:
            assert v in p, (nome, v)


def test_prompt_cita_todos_os_timeframes():
    p = prompt_completo()
    linha = [l for l in p.splitlines() if l.strip().startswith("timeframe ")][0]
    for tf in CATALOGO.timeframes:
        assert tf in linha, tf


def test_prompt_fala_de_stop_e_alvo_obrigatorios():
    p = prompt_completo().lower()
    assert "obrigatorios" in p and "stop" in p and "alvo" in p


def test_prompt_proibe_codigo_e_promessa_de_lucro():
    s = prompt_sistema().lower()
    assert "nao escreve codigo" in s or "nao escrever codigo" in s or "nunca escreve codigo" in s
    assert "nunca prometa lucro" in s


def test_prompt_cabe_num_paste():
    assert len(prompt_completo()) < 25000


def test_prompt_nao_tem_chave_de_formatacao_sobrando():
    for p in (prompt_completo(), prompt_sistema()):
        assert not re.search(r"\{[a-z_]+\(.*?\)\}", p)


# ---------- importacao ----------

def test_importa_bloco_json():
    texto = f"Aqui esta sua estrategia:\n\n```json\n{EXEMPLO}\n```\n\nBom teste!"
    imp = importar(texto)
    assert imp.ok, imp.resultado.texto()
    assert imp.estrategia["ativo"] == "XAUUSD"


def test_importa_json_puro():
    assert importar(EXEMPLO).ok


def test_importa_json_entre_texto_sem_bloco():
    assert importar("Segue:\n" + EXEMPLO + "\nQualquer coisa me chame.").ok


def test_corrige_virgula_sobrando():
    ruim = EXEMPLO.replace('"timeframe": "M15",', '"timeframe": "M15",', 1)
    ruim = ruim[: ruim.rfind("}")] + ",\n}"
    imp = importar(ruim)
    assert imp.ok, imp.resultado.texto()
    assert "virgula" in imp.aviso_formato


def test_corrige_aspas_curvas():
    curvo = EXEMPLO.replace('"XAUUSD"', "“XAUUSD”")
    assert importar(curvo).ok


def test_texto_vazio():
    imp = importar("   ")
    assert not imp.ok and "cole" in imp.resultado.texto()


def test_texto_sem_json():
    imp = importar("Claro! Vou montar sua estrategia de cruzamento de medias.")
    assert not imp.ok
    assert "nao achei um JSON" in imp.resultado.texto()


def test_json_quebrado_diz_onde():
    imp = importar('{"schema_versao": 1 "nome": "x"}')
    assert not imp.ok
    assert "linha" in imp.resultado.texto()


def test_estrategia_invalida_nao_passa():
    e = json.loads(EXEMPLO)
    del e["saida"]["stop"]
    imp = importar(json.dumps(e))
    assert not imp.ok
    assert imp.estrategia is None
    assert "saida.stop" in imp.resultado.texto()


def test_campo_inventado_nao_passa():
    e = json.loads(EXEMPLO)
    e["alavancagem"] = 100
    imp = importar(json.dumps(e))
    assert not imp.ok
    assert "alavancagem" in imp.resultado.texto()


def test_texto_gigante_recusado():
    assert not importar("x" * 500_000).ok


def test_lista_no_lugar_do_objeto():
    assert not importar("[1, 2, 3]").ok


def test_extrair_devolve_dict():
    d, aviso = extrair(f"```json\n{EXEMPLO}\n```")
    assert isinstance(d, dict) and aviso == ""
