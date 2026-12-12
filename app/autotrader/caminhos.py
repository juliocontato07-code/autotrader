"""Onde cada coisa mora.

Regra que nao pode ser quebrada: dado do usuario fica FORA da pasta de instalacao, para atualizacao
nenhuma apagar robo que o cliente montou (docs/ATUALIZACOES.md).

    %APPDATA%\\AutoTrader\\            dados do usuario (robos, estrategias, conversas, chave, logs)
    %APPDATA%\\MetaQuotes\\Terminal\\  instalacoes do MT5, uma pasta por instalacao
    ...\\Terminal\\Common\\Files\\      pasta comum, compartilhada por TODOS os terminais da maquina

A pasta comum e o que permite ao painel falar com varios terminais ao mesmo tempo (varias contas demo e
reais), porque no MQL5 ela e a mesma para todos quando se escreve com FILE_COMMON.
"""
from __future__ import annotations

import os
import platform
import re
from dataclasses import dataclass
from pathlib import Path

from . import NOME_PRODUTO

HEX32 = re.compile(r"^[0-9A-F]{32}$", re.IGNORECASE)


def _appdata() -> Path:
    # AUTOTRADER_APPDATA vale em qualquer sistema, Windows inclusive. E o que deixa a bateria de
    # testes rodar numa maquina Windows sem encostar na pasta real: sem isso, pasta_comum() cai na
    # pasta comum de verdade do MT5, e um teste poderia mexer no arquivo de um robo que esta
    # operando. Cliente nenhum tem essa variavel.
    forcado = os.environ.get("AUTOTRADER_APPDATA")
    if forcado:
        return Path(forcado)
    if platform.system() == "Windows":
        base = os.environ.get("APPDATA")
        if base:
            return Path(base)
        return Path.home() / "AppData" / "Roaming"
    # Fora do Windows (desenvolvimento e teste): tudo debaixo de uma raiz falsa.
    return Path.home() / ".autotrader_appdata"


def pasta_dados() -> Path:
    """Dados do usuario. Sobrevive a qualquer atualizacao."""
    p = Path(os.environ.get("AUTOTRADER_DADOS") or (_appdata() / NOME_PRODUTO))
    p.mkdir(parents=True, exist_ok=True)
    return p


def sub(nome: str) -> Path:
    p = pasta_dados() / nome
    p.mkdir(parents=True, exist_ok=True)
    return p


def pasta_estrategias() -> Path:
    return sub("estrategias")


def pasta_conversas() -> Path:
    return sub("conversas")


def pasta_logs() -> Path:
    return sub("logs")


def pasta_atualizacoes() -> Path:
    return sub("atualizacoes")


def arquivo_config() -> Path:
    return pasta_dados() / "config.json"


def arquivo_robos() -> Path:
    return pasta_dados() / "robos.json"


def raiz_metaquotes() -> Path:
    return _appdata() / "MetaQuotes" / "Terminal"


def pasta_comum() -> Path:
    """Pasta comum do MT5: a mesma para todos os terminais da maquina."""
    p = raiz_metaquotes() / "Common" / "Files"
    p.mkdir(parents=True, exist_ok=True)
    return p


def pasta_troca() -> Path:
    """Onde ficam os arquivos que o painel e os executores trocam."""
    p = pasta_comum() / NOME_PRODUTO
    p.mkdir(parents=True, exist_ok=True)
    return p


@dataclass(frozen=True)
class Instalacao:
    """Uma instalacao do MT5 encontrada na maquina."""
    id: str                 # nome da pasta (32 hex) ou 'portable:<caminho>'
    pasta_dados: Path       # pasta de dados do terminal
    origem: str | None      # caminho do terminal64.exe, quando o origin.txt existe

    @property
    def pasta_experts(self) -> Path:
        return self.pasta_dados / "MQL5" / "Experts"

    @property
    def pasta_arquivos(self) -> Path:
        return self.pasta_dados / "MQL5" / "Files"

    @property
    def terminal_exe(self) -> Path | None:
        if not self.origem:
            return None
        p = Path(self.origem) / "terminal64.exe"
        return p if p.exists() else None


def instalacoes_mt5() -> list[Instalacao]:
    """Acha as instalacoes do MT5 pela pasta de dados de cada uma.

    Cada instalacao tem uma pasta com nome de 32 caracteres hexadecimais debaixo de
    %APPDATA%\\MetaQuotes\\Terminal. 'Common' nao e instalacao. O origin.txt, quando existe, aponta a
    pasta do executavel daquela instalacao.
    """
    raiz = raiz_metaquotes()
    if not raiz.is_dir():
        return []
    achadas: list[Instalacao] = []
    for p in sorted(raiz.iterdir()):
        if not p.is_dir() or not HEX32.match(p.name):
            continue
        if not (p / "MQL5").is_dir():
            continue
        origem = None
        arq = p / "origin.txt"
        if arq.is_file():
            try:
                origem = arq.read_text(encoding="utf-16", errors="replace").strip() or None
            except OSError:
                origem = None
            if origem is None or not Path(origem).is_dir():
                try:
                    origem = arq.read_text(encoding="utf-8", errors="replace").strip() or None
                except OSError:
                    origem = None
        achadas.append(Instalacao(p.name, p, origem))
    return achadas
