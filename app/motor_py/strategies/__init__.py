"""Registro das estrategias disponiveis."""
from .base import Estrategia, Sinal
from .ema_cross import EmaCross
from .rsi2 import Rsi2
from .donchian import Donchian

REGISTRO: dict[str, type[Estrategia]] = {c.nome: c for c in (EmaCross, Rsi2, Donchian)}


def criar(nome: str, **params) -> Estrategia:
    if nome not in REGISTRO:
        raise KeyError(f"Estrategia '{nome}' nao existe. Opcoes: {', '.join(REGISTRO)}")
    return REGISTRO[nome](**params)


__all__ = ["Estrategia", "Sinal", "REGISTRO", "criar"]
