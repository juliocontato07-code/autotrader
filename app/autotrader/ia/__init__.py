"""Criador de estrategias: as duas portas.

 - porta 1: chat no app, com o Gemini (chave do proprio cliente).
 - porta 2: prompt pronto para colar em qualquer IA, e o JSON de volta.

As duas terminam no mesmo lugar: o JSON passa pelo validador antes de virar robo.
"""
from .conversas import Conversa, ErroConversa
from .importar import Importacao, extrair, importar
from .prompt import prompt_completo, prompt_sistema, referencia_indicadores

__all__ = ["Importacao", "extrair", "importar",
           "prompt_completo", "prompt_sistema", "referencia_indicadores",
           "Conversa", "ErroConversa"]
