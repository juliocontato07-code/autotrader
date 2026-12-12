"""Importar estrategia de qualquer IA (porta 2).

O cliente cola a resposta inteira, do jeito que a IA respondeu: pode vir com texto antes, bloco
```json, virgula sobrando, aspas curvas de copiar e colar. Aqui a gente tira o JSON de dentro e
manda para o validador. Nada entra sem passar por ele.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from ..schema import Resultado, validar
from ..schema.validador import Erro

BLOCO = re.compile(r"```(?:json|JSON)?\s*(.+?)```", re.DOTALL)
ASPAS_CURVAS = {"“": '"', "”": '"', "‘": "'", "’": "'", " ": " "}
LIMITE = 400_000       # mais que isso nao e estrategia, e texto colado por engano


@dataclass
class Importacao:
    ok: bool
    estrategia: dict | None
    resultado: Resultado
    aviso_formato: str = ""

    def como_dict(self) -> dict:
        d = self.resultado.como_dict()
        d["ok"] = self.ok
        d["aviso_formato"] = self.aviso_formato
        d["estrategia"] = self.estrategia
        return d


def _limpar(texto: str) -> str:
    for de, para in ASPAS_CURVAS.items():
        texto = texto.replace(de, para)
    return texto.strip()


def _candidatos(texto: str) -> list[str]:
    """Pedacos que podem ser o JSON, do mais provavel ao menos."""
    saida: list[str] = []
    for m in BLOCO.finditer(texto):
        saida.append(m.group(1).strip())
    # o texto todo, se parecer um objeto
    t = texto.strip()
    if t.startswith("{"):
        saida.append(t)
    # do primeiro { ao ultimo }
    i, f = texto.find("{"), texto.rfind("}")
    if i >= 0 and f > i:
        saida.append(texto[i:f + 1])
    vistos, unicos = set(), []
    for c in saida:
        if c not in vistos:
            vistos.add(c)
            unicos.append(c)
    return unicos


def _sem_virgula_sobrando(texto: str) -> str:
    return re.sub(r",(\s*[}\]])", r"\1", texto)


# Varias IAs embrulham a resposta, tipo {"estrategia": {...}} ou {"strategy": {...}}.
# O schema recusa campo que nao conhece, e o cliente levaria um erro sem sentido. Aqui a
# gente desembrulha antes, e avisa que desembrulhou.
MARCAS = {"schema_versao", "nome", "entrada", "saida", "gestao", "indicadores"}


def _desembrulhar(d: dict) -> tuple[dict, str]:
    for _ in range(3):
        if MARCAS & set(d):
            return d, ""
        if len(d) != 1:
            return d, ""
        chave, dentro = next(iter(d.items()))
        if not isinstance(dentro, dict):
            return d, ""
        d = dentro
        if MARCAS & set(d):
            return d, (f'a IA embrulhou a estrategia dentro de "{chave}"; '
                       "foi desembrulhada na importacao.")
    return d, ""


def extrair(texto: str) -> tuple[dict | None, str]:
    """Devolve (estrategia, aviso) ou (None, motivo de nao ter achado JSON)."""
    if not isinstance(texto, str) or not texto.strip():
        return None, "cole a resposta da IA aqui."
    if len(texto) > LIMITE:
        return None, "esse texto e grande demais para ser uma estrategia."
    texto = _limpar(texto)
    erro = ""
    for bruto in _candidatos(texto):
        try:
            d = json.loads(bruto)
        except json.JSONDecodeError as ex:
            erro = erro or f"o JSON esta quebrado na linha {ex.lineno}, coluna {ex.colno}: {ex.msg}."
            try:
                d = json.loads(_sem_virgula_sobrando(bruto))
            except json.JSONDecodeError:
                continue
            if isinstance(d, dict):
                d, extra = _desembrulhar(d)
                aviso = "a IA deixou uma virgula sobrando no JSON; foi corrigido na importacao."
                return d, (aviso + " " + extra if extra else aviso)
            continue
        if isinstance(d, dict):
            return _desembrulhar(d)
    if erro:
        return None, erro
    return None, ("nao achei um JSON nesse texto. Copie a resposta da IA inteira, "
                  "ou so o bloco que comeca com { e termina com }.")


def importar(texto: str) -> Importacao:
    """Le o que o cliente colou e diz se virou estrategia."""
    estrategia, aviso = extrair(texto)
    if estrategia is None:
        r = Resultado(erros=[Erro("texto", aviso)])
        return Importacao(False, None, r)
    r = validar(estrategia)
    if aviso:
        r.avisos.append(Erro("texto", aviso))
    return Importacao(r.ok, estrategia if r.ok else None, r, aviso)
