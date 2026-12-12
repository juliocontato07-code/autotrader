"""Rede de seguranca: nenhum teste encosta na pasta real do cliente.

Sem isto, rodar a bateria num Windows faria os testes escreverem em
%APPDATA%\\AutoTrader e na pasta comum do MetaTrader 5, que e onde moram os robos e os
arquivos que os executores estao lendo naquele instante. Cada teste continua podendo
apontar para a propria pasta temporaria; isto so garante que, se alguem esquecer, o
estrago cai numa pasta descartavel.
"""
import os
import tempfile

import pytest


@pytest.fixture(autouse=True, scope="session")
def _longe_da_pasta_de_verdade():
    raiz = tempfile.mkdtemp(prefix="autotrader_testes_")
    antes = {k: os.environ.get(k) for k in ("AUTOTRADER_APPDATA", "AUTOTRADER_DADOS")}
    os.environ["AUTOTRADER_APPDATA"] = os.path.join(raiz, "appdata")
    os.environ["AUTOTRADER_DADOS"] = os.path.join(raiz, "dados")
    yield raiz
    for k, v in antes.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
