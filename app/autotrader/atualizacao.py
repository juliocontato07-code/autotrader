"""Atualizacao em dois passos, como celular.

Passo 1: "saiu uma versao nova, quer baixar?" -> baixa. Nada e pausado. Os robos seguem operando,
         abrindo e fechando posicao normalmente: baixar arquivo nao mexe em nada que esta rodando.
Passo 2: "quer instalar agora?" -> ai sim aparece o aviso. Durante a instalacao nenhuma operacao
         NOVA e aberta; as que estao abertas continuam, com stop e alvo no servidor da corretora.

Regra que manda em tudo: atualizacao nenhuma muda o robo de ninguem. Cada robo fica preso a versao
do executor com que nasceu; quem quiser a correcao aperta o botao do proprio robo.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from . import NOME_PRODUTO
from .caminhos import pasta_atualizacoes
from .mt5 import ponte

TEMPO_LIMITE = 60
MAX_BYTES = 400 * 1024 * 1024
VERSAO = re.compile(r"^\d+(\.\d+){0,3}$")


class ErroAtualizacao(Exception):
    pass


@dataclass
class Versao:
    numero: str
    url: str
    sha256: str
    notas: str = ""
    tamanho: int = 0

    @classmethod
    def de_dict(cls, d: dict) -> "Versao":
        numero = str(d.get("versao") or "").strip()
        if not VERSAO.match(numero):
            raise ErroAtualizacao("o arquivo de versoes veio com um numero estranho.")
        url = str(d.get("url") or "")
        if not url.startswith("https://"):
            raise ErroAtualizacao("o arquivo de versoes aponta para um endereco que nao e https.")
        sha = str(d.get("sha256") or "").lower()
        if not re.match(r"^[0-9a-f]{64}$", sha):
            raise ErroAtualizacao("o arquivo de versoes veio sem a impressao digital do instalador.")
        return cls(numero, url, sha, str(d.get("notas") or ""), int(d.get("tamanho") or 0))

    def como_dict(self) -> dict:
        return {"versao": self.numero, "url": self.url, "sha256": self.sha256,
                "notas": self.notas, "tamanho": self.tamanho}


def _partes(v: str) -> tuple[list[int], int, str]:
    """Numeros da versao, e 0 quando ela tem sufixo (1.0.0-rc1 vem antes de 1.0.0).

    Nao levanta erro de proposito. O numero que vem do arquivo de versoes ja passou pela
    conferencia de Versao.de_dict, mas o numero da versao INSTALADA vem do proprio programa, e
    uma build de teste pode se chamar 1.0.0-rc1. Quebrar aqui tiraria do ar a procura de
    atualizacao inteira, que e justamente o que nao pode acontecer.
    """
    base, _, sufixo = str(v).strip().partition("-")
    numeros = []
    for pedaco in base.split("."):
        achado = re.match(r"\d+", pedaco.strip())
        numeros.append(int(achado.group()) if achado else 0)
    return numeros, (0 if sufixo else 1), sufixo


def maior(a: str, b: str) -> bool:
    """a e maior que b, comparando numero a numero."""
    pa, estavel_a, sufixo_a = _partes(a)
    pb, estavel_b, sufixo_b = _partes(b)
    while len(pa) < len(pb):
        pa.append(0)
    while len(pb) < len(pa):
        pb.append(0)
    return (pa, estavel_a, sufixo_a) > (pb, estavel_b, sufixo_b)


def procurar(url_versoes: str, versao_atual: str) -> Versao | None:
    """Le o arquivo de versoes. Devolve a nova, se houver."""
    try:
        req = urllib.request.Request(url_versoes, headers={"User-Agent": NOME_PRODUTO})
        with urllib.request.urlopen(req, timeout=TEMPO_LIMITE) as r:
            d = json.loads(r.read(1024 * 256).decode("utf-8"))
    except (urllib.error.URLError, OSError) as ex:
        raise ErroAtualizacao("nao consegui ver se tem versao nova agora.") from ex
    except (json.JSONDecodeError, UnicodeDecodeError) as ex:
        raise ErroAtualizacao("o arquivo de versoes veio quebrado.") from ex
    v = Versao.de_dict(d)
    return v if maior(v.numero, versao_atual) else None


def arquivo_baixado(v: Versao) -> Path:
    return pasta_atualizacoes() / f"{NOME_PRODUTO}-{v.numero}.exe"


def ja_baixada(v: Versao) -> bool:
    arq = arquivo_baixado(v)
    return arq.exists() and _hash(arq) == v.sha256


def _hash(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for pedaco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(pedaco)
    return h.hexdigest()


def baixar(v: Versao, progresso=None) -> Path:
    """PASSO 1. So baixa. Nao pausa nada: os robos seguem operando enquanto isso."""
    destino = arquivo_baixado(v)
    if ja_baixada(v):
        return destino
    parcial = destino.with_suffix(".parcial")
    try:
        req = urllib.request.Request(v.url, headers={"User-Agent": NOME_PRODUTO})
        with urllib.request.urlopen(req, timeout=TEMPO_LIMITE) as r:
            total = int(r.headers.get("Content-Length") or v.tamanho or 0)
            if total and total > MAX_BYTES:
                raise ErroAtualizacao("o instalador anunciado e grande demais; nao vou baixar.")
            lidos = 0
            with open(parcial, "wb") as f:
                while True:
                    pedaco = r.read(1024 * 256)
                    if not pedaco:
                        break
                    lidos += len(pedaco)
                    if lidos > MAX_BYTES:
                        raise ErroAtualizacao("o download passou do tamanho que aceito.")
                    f.write(pedaco)
                    if progresso and total:
                        progresso(lidos, total)
    except (urllib.error.URLError, OSError) as ex:
        parcial.unlink(missing_ok=True)
        raise ErroAtualizacao("o download falhou. Voce continua na versao atual.") from ex

    if _hash(parcial) != v.sha256:
        parcial.unlink(missing_ok=True)
        raise ErroAtualizacao("o arquivo baixado nao confere com a impressao digital anunciada. "
                              "Joguei fora e voce continua na versao atual.")
    os.replace(parcial, destino)
    return destino


def instalar(v: Versao, pausar: bool = True) -> None:
    """PASSO 2. Aqui sim entra a pausa, e so de ENTRADA NOVA.

    As posicoes abertas continuam: stop e alvo delas estao no servidor da corretora, nao aqui.
    Se a instalacao nao comecar, a pausa e solta na hora e nada muda.
    """
    arq = arquivo_baixado(v)
    if not arq.exists():
        raise ErroAtualizacao("essa versao ainda nao foi baixada.")
    if _hash(arq) != v.sha256:
        arq.unlink(missing_ok=True)
        raise ErroAtualizacao("o arquivo guardado nao confere mais. Baixe de novo.")
    if pausar:
        ponte.pausar_entradas(True, f"instalando a versao {v.numero}")
    try:
        if sys.platform.startswith("win"):
            subprocess.Popen([str(arq), "/SILENT"], close_fds=True)
        else:
            raise ErroAtualizacao("a instalacao automatica so existe no Windows.")
    except (OSError, ErroAtualizacao):
        ponte.pausar_entradas(False)
        raise


def cancelar_pausa() -> None:
    ponte.pausar_entradas(False)


@dataclass
class Estado:
    versao_atual: str
    nova: Versao | None = None
    baixada: bool = False
    erro: str = ""
    avisos: list[str] = field(default_factory=list)

    def como_dict(self) -> dict:
        return {"versao_atual": self.versao_atual,
                "nova": self.nova.como_dict() if self.nova else None,
                "baixada": self.baixada, "erro": self.erro, "avisos": self.avisos}
