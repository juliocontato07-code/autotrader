"""Instalar o executor nos MetaTrader 5 da maquina.

O que isso faz: copia o Executor.ex5 (ja compilado por nos) para a pasta de Experts de cada
instalacao do MT5 encontrada. O cliente nao compila nada e nao precisa do MetaEditor.

O que isso NAO faz: anexar o robo a um grafico. Nao existe jeito de fora do MetaTrader de pendurar
um Expert num grafico; quem faz isso e o usuario, arrastando o executor para o grafico e colando o
Id do robo. O painel mostra esse passo a passo pronto para cada robo.

Varias versoes do executor convivem lado a lado (Executor_v1.ex5, Executor_v2.ex5...), porque cada
robo fica preso a versao com que nasceu: atualizacao nenhuma muda o robo de ninguem.
"""
from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from ..caminhos import Instalacao, instalacoes_mt5

PASTA_NO_MT5 = "AutoTrader"


def pasta_dos_executores() -> Path:
    """Onde ficam os .ex5 que vieram no instalador."""
    return Path(__file__).resolve().parent.parent / "executores"


def arquivo_executor(versao: str) -> Path | None:
    p = pasta_dos_executores() / f"Executor_v{versao}.ex5"
    return p if p.exists() else None


def versoes_disponiveis() -> list[str]:
    pasta = pasta_dos_executores()
    if not pasta.exists():
        return []
    saida = []
    for p in pasta.glob("Executor_v*.ex5"):
        saida.append(p.stem.replace("Executor_v", ""))
    return sorted(saida, key=lambda v: (len(v), v))


@dataclass
class Resultado:
    instalacao: str
    pasta: str
    copiados: list[str]
    erro: str = ""

    @property
    def ok(self) -> bool:
        return not self.erro

    def como_dict(self) -> dict:
        return {"instalacao": self.instalacao, "pasta": self.pasta,
                "copiados": self.copiados, "erro": self.erro, "ok": self.ok}


def instalar_em(inst: Instalacao, versoes: list[str] | None = None) -> Resultado:
    alvo = inst.pasta_experts / PASTA_NO_MT5
    copiados: list[str] = []
    try:
        alvo.mkdir(parents=True, exist_ok=True)
        for versao in (versoes if versoes is not None else versoes_disponiveis()):
            origem = arquivo_executor(versao)
            if origem is None:
                continue
            destino = alvo / origem.name
            if destino.exists() and destino.stat().st_size == origem.stat().st_size:
                continue                       # ja esta la, do mesmo tamanho: nao mexe
            shutil.copy2(origem, destino)
            copiados.append(destino.name)
    except OSError as ex:
        return Resultado(inst.id, str(alvo), copiados, f"nao consegui gravar em {alvo}: {ex}")
    return Resultado(inst.id, str(alvo), copiados)


def instalar_em_todos(versoes: list[str] | None = None) -> list[Resultado]:
    return [instalar_em(i, versoes) for i in instalacoes_mt5()]


def passos_para_ligar(robo) -> list[str]:
    """O passo a passo que o painel mostra, com o Id do robo ja no lugar."""
    return [
        f"Abra o MetaTrader 5 da conta {robo.conta_login} ({robo.conta_servidor}).",
        f"Abra o grafico de {robo.ativo} no tempo {robo.timeframe}.",
        "No Navegador (Ctrl+N), abra Expert Advisors e depois a pasta AutoTrader.",
        f"Arraste o Executor_v{robo.versao_executor} para o grafico.",
        f"Na aba Entradas, em InpRoboId, cole: {robo.id}",
        "Marque Permitir negociacao automatica e clique em OK.",
        "Confira se o botao Algo Trading da barra do MetaTrader esta ligado (verde).",
    ]
