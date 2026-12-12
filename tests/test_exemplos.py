"""As estrategias de exemplo que vao no instalador tem que passar no validador."""
import json
from pathlib import Path

import pytest

from autotrader.schema import validar

PASTA = Path(__file__).resolve().parent.parent / "app" / "autotrader" / "schema" / "exemplos"
ARQUIVOS = sorted(p for p in PASTA.glob("*.json") if p.name != "indice.json")


def test_tem_exemplos():
    assert ARQUIVOS, "nenhuma estrategia de exemplo"


@pytest.mark.parametrize("arq", ARQUIVOS, ids=lambda p: p.name)
def test_exemplo_valido(arq):
    r = validar(json.loads(arq.read_text(encoding="utf-8")))
    assert r.ok, f"{arq.name}:\n{r.texto()}"


@pytest.mark.parametrize("arq", ARQUIVOS, ids=lambda p: p.name)
def test_exemplo_tem_stop_alvo_e_drawdown(arq):
    e = json.loads(arq.read_text(encoding="utf-8"))
    assert e["saida"].get("stop") and e["saida"].get("alvo")
    assert e["gestao"].get("drawdown_maximo_pct")


@pytest.mark.parametrize("arq", ARQUIVOS, ids=lambda p: p.name)
def test_exemplo_nao_promete_lucro(arq):
    texto = arq.read_text(encoding="utf-8").lower()
    for palavra in ("lucro garantido", "sem risco", "infalivel", "100% de acerto"):
        assert palavra not in texto


def test_indice_bate_com_os_arquivos():
    indice = json.loads((PASTA / "indice.json").read_text(encoding="utf-8"))
    nomes = {e["arquivo"] for e in indice["exemplos"]}
    assert nomes == {p.name for p in ARQUIVOS}
    for e in indice["exemplos"]:
        assert e["titulo"] and e["resumo"] and e["ativo"] and e["timeframe"]
