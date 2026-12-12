"""Leitura de configuracao e especificacao dos ativos."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent.parent  # raiz do repositorio


@dataclass(frozen=True)
class Ativo:
    nome: str
    ponto: float
    contrato: float
    lote_min: float = 0.01
    lote_passo: float = 0.01
    spread_pontos: float = 0.0
    comissao_lote: float = 0.0  # ida e volta, por lote, na moeda da conta

    @property
    def spread(self) -> float:
        return self.spread_pontos * self.ponto


def carregar_config(caminho: str | Path | None = None) -> dict:
    """config.yaml se existir; senao config.example.yaml."""
    if caminho is None:
        caminho = RAIZ / "config.yaml"
        if not caminho.exists():
            caminho = RAIZ / "config.example.yaml"
    with open(caminho, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def ativo(cfg: dict, nome: str) -> Ativo:
    spec = (cfg.get("ativos") or {}).get(nome)
    if spec is None:
        raise KeyError(f"Ativo {nome} nao esta em 'ativos' no config. Cadastre ponto, contrato e lotes.")
    return Ativo(nome=nome, **spec)
