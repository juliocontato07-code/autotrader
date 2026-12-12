"""Plataforma de criacao de robos de trading para MetaTrader 5.

Quem executa ordem e o Executor.ex5 dentro do MT5. Este pacote e o painel: descobre contas, valida
estrategias, conversa com a IA, escreve os arquivos que os executores leem e le os status que eles
escrevem. Nenhuma ordem sai daqui.
"""

NOME_PRODUTO = "AutoTrader"  # nome comercial ainda nao decidido pelo Julio; trocar antes de vender

__version__ = VERSAO = "1.0.0"
URL_VERSOES = "https://juliocontato07-code.github.io/autotrader-versoes/versao.json"
