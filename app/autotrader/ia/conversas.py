"""As conversas do criador de estrategias, salvas no computador do cliente.

Uma conversa por arquivo, em %APPDATA%\\AutoTrader\\conversas. Nunca sai da maquina dele: o unico
lugar onde o texto vai e a API da IA que ele mesmo escolheu.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ..caminhos import pasta_conversas

ID = re.compile(r"^c_[0-9a-f]{12}$")
MAX_MENSAGEM = 20_000


class ErroConversa(Exception):
    pass


@dataclass
class Mensagem:
    papel: str          # "cliente" | "ia"
    texto: str
    em: int = field(default_factory=lambda: int(time.time()))


@dataclass
class Conversa:
    id: str
    titulo: str
    modo: str                      # gemini | prompt
    mensagens: list[Mensagem] = field(default_factory=list)
    criada_em: int = field(default_factory=lambda: int(time.time()))
    mudada_em: int = field(default_factory=lambda: int(time.time()))
    robo_id: str | None = None     # preenchido quando a estrategia virou robo
    enviada: bool = False

    def como_dict(self) -> dict:
        d = asdict(self)
        d["mensagens"] = [asdict(m) for m in self.mensagens]
        return d

    @classmethod
    def de_dict(cls, d: dict) -> "Conversa":
        msgs = [Mensagem(**m) for m in d.get("mensagens", [])]
        return cls(id=d["id"], titulo=d.get("titulo") or "Nova estrategia",
                   modo=d.get("modo") or "gemini", mensagens=msgs,
                   criada_em=d.get("criada_em") or int(time.time()),
                   mudada_em=d.get("mudada_em") or int(time.time()),
                   robo_id=d.get("robo_id"), enviada=bool(d.get("enviada")))

    def resumo(self) -> dict:
        return {"id": self.id, "titulo": self.titulo, "modo": self.modo,
                "mensagens": len(self.mensagens), "criada_em": self.criada_em,
                "mudada_em": self.mudada_em, "robo_id": self.robo_id, "enviada": self.enviada}


def _caminho(conversa_id: str) -> Path:
    if not ID.match(conversa_id or ""):
        raise ErroConversa("conversa desconhecida.")
    return pasta_conversas() / f"{conversa_id}.json"


def criar(modo: str = "gemini", titulo: str = "Nova estrategia") -> Conversa:
    c = Conversa(id="c_" + uuid.uuid4().hex[:12], titulo=titulo[:80] or "Nova estrategia",
                 modo=modo if modo in ("gemini", "prompt") else "gemini")
    gravar(c)
    return c


def gravar(c: Conversa) -> None:
    c.mudada_em = int(time.time())
    arq = _caminho(c.id)
    arq.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(arq.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(c.como_dict(), f, ensure_ascii=False, indent=1)
        os.replace(tmp, arq)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def ler(conversa_id: str) -> Conversa:
    arq = _caminho(conversa_id)
    if not arq.exists():
        raise ErroConversa("essa conversa nao existe mais.")
    try:
        return Conversa.de_dict(json.loads(arq.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, KeyError) as ex:
        raise ErroConversa("nao consegui abrir essa conversa.") from ex


def listar() -> list[dict]:
    saida = []
    for arq in pasta_conversas().glob("c_*.json"):
        try:
            saida.append(Conversa.de_dict(json.loads(arq.read_text(encoding="utf-8"))).resumo())
        except (OSError, json.JSONDecodeError, KeyError):
            continue
    return sorted(saida, key=lambda c: c["mudada_em"], reverse=True)


def apagar(conversa_id: str) -> None:
    _caminho(conversa_id).unlink(missing_ok=True)


def adicionar(conversa_id: str, papel: str, texto: str) -> Conversa:
    if papel not in ("cliente", "ia"):
        raise ErroConversa("mensagem sem autor.")
    texto = (texto or "").strip()
    if not texto:
        raise ErroConversa("escreva algo.")
    if len(texto) > MAX_MENSAGEM:
        raise ErroConversa("essa mensagem e grande demais.")
    c = ler(conversa_id)
    c.mensagens.append(Mensagem(papel=papel, texto=texto))
    if c.titulo in ("", "Nova estrategia") and papel == "cliente":
        c.titulo = texto.splitlines()[0][:60]
    gravar(c)
    return c


def marcar_enviada(conversa_id: str, robo_id: str) -> Conversa:
    c = ler(conversa_id)
    c.enviada = True
    c.robo_id = robo_id
    gravar(c)
    return c
