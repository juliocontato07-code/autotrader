"""Contrato de estrategia. O mesmo objeto roda no backtest, no paper e ao vivo.

Regras do contrato:
- preparar(df) acrescenta colunas de indicador calculadas so com dados passados.
- sinal(i, df) olha a vela i JA FECHADA; a entrada acontece na abertura da vela i+1.
- Toda entrada tem stop e alvo (distancias em preco, positivas).
- sair(i, df, pos) pode pedir saida pela logica na abertura da vela seguinte.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, ClassVar

import pandas as pd


@dataclass(frozen=True)
class Sinal:
    lado: int          # +1 compra, -1 venda
    dist_sl: float     # distancia do stop em preco
    dist_tp: float     # distancia do alvo em preco
    motivo: str = ""

    def __post_init__(self):
        if self.lado not in (1, -1):
            raise ValueError("lado precisa ser +1 ou -1")
        if not (self.dist_sl > 0 and self.dist_tp > 0):
            raise ValueError("stop e alvo sao obrigatorios e positivos")


class Estrategia:
    nome: ClassVar[str] = "base"
    descricao: ClassVar[str] = ""
    base: ClassVar[str] = ""  # fonte da ideia ou "hipotese propria"
    padrao: ClassVar[dict[str, Any]] = {}
    aquecimento_minimo: ClassVar[int] = 50

    def __init__(self, **params):
        desconhecidos = set(params) - set(self.padrao)
        if desconhecidos:
            raise KeyError(f"Parametros desconhecidos para {self.nome}: {sorted(desconhecidos)}")
        self.p = {k: type(v)(params.get(k, v)) for k, v in self.padrao.items()}

    @property
    def aquecimento(self) -> int:
        nums = [v for v in self.p.values() if isinstance(v, int) and not isinstance(v, bool)]
        return max([self.aquecimento_minimo, *[3 * n for n in nums]])

    def preparar(self, df: pd.DataFrame) -> pd.DataFrame:
        return df

    def sinal(self, i: int, df: pd.DataFrame) -> Sinal | None:
        raise NotImplementedError

    def sair(self, i: int, df: pd.DataFrame, lado: int) -> bool:
        return False

    def info(self) -> dict:
        return {"nome": self.nome, "descricao": self.descricao, "base": self.base, "parametros": dict(self.p)}
