"""Schema da estrategia: catalogo de indicadores e validacao."""
from .catalogo import CATALOGO, Catalogo
from .validador import Erro, Resultado, validar

__all__ = ["CATALOGO", "Catalogo", "Erro", "Resultado", "validar"]
