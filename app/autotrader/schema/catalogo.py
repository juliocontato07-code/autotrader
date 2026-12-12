"""Leitura do catalogo de indicadores (gerado por ferramentas/gerar_catalogo.py)."""
from __future__ import annotations

import json
from functools import cached_property
from pathlib import Path

ARQUIVO = Path(__file__).with_name("indicadores.json")


class Catalogo:
    def __init__(self, dados: dict):
        self.dados = dados

    @classmethod
    def carregar(cls, caminho: Path | None = None) -> "Catalogo":
        return cls(json.loads((caminho or ARQUIVO).read_text(encoding="utf-8")))

    @property
    def indicadores(self) -> dict:
        return self.dados["indicadores"]

    @property
    def enums(self) -> dict:
        return self.dados["enums"]

    @property
    def timeframes(self) -> list[str]:
        return self.dados["timeframes"]

    def tem(self, funcao: str) -> bool:
        return funcao in self.indicadores

    def spec(self, funcao: str) -> dict:
        return self.indicadores[funcao]

    def linhas(self, funcao: str) -> list[int]:
        return [l["indice"] for l in self.indicadores[funcao]["linhas"]]

    def nome_linha(self, funcao: str, indice: int) -> str:
        for l in self.indicadores[funcao]["linhas"]:
            if l["indice"] == indice:
                return l["nome"]
        return str(indice)

    @cached_property
    def por_grupo(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for fn, spec in self.indicadores.items():
            out.setdefault(spec["grupo"], []).append(fn)
        return out

    def params_sugeridos(self, funcao: str) -> dict:
        return {p["nome"]: p["sugerido"] for p in self.indicadores[funcao]["parametros"]}


CATALOGO = Catalogo.carregar()
