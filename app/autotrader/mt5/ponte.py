"""Ponte de arquivos entre o painel e os executores.

Os arquivos ficam na pasta comum do MT5, que e a mesma para todos os terminais da maquina. E isso que
deixa o painel acompanhar varias contas, demo e real, ao mesmo tempo, sem depender da biblioteca Python do
MT5 (que fala com um terminal por vez).

    <comum>/AutoTrader/robos/<id>/estrategia.json   painel grava uma vez, executor le
    <comum>/AutoTrader/robos/<id>/config.json       painel grava, executor le
    <comum>/AutoTrader/robos/<id>/status.json       executor grava, painel le
    <comum>/AutoTrader/pausa.json                   painel grava, executor le

O JSON vai em ASCII puro porque o leitor do executor le o arquivo como ANSI.
"""
from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any

from ..caminhos import pasta_troca

STATUS_VELHO_SEGUNDOS = 30  # status mais antigo que isso = executor provavelmente parado


def pasta_robo(robo_id: str) -> Path:
    p = pasta_troca() / "robos" / robo_id
    p.mkdir(parents=True, exist_ok=True)
    return p


def _gravar(caminho: Path, dados: Any) -> None:
    """Grava num temporario e renomeia, para o executor nunca ler arquivo pela metade."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(dados, ensure_ascii=True, indent=1)
    fd, tmp = tempfile.mkstemp(dir=str(caminho.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="ascii", newline="\n") as f:
            f.write(texto)
        os.replace(tmp, caminho)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _ler(caminho: Path) -> dict | None:
    try:
        texto = caminho.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if not texto.strip():
        return None
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError:
        return None
    return dados if isinstance(dados, dict) else None


def gravar_estrategia(robo_id: str, estrategia: dict) -> Path:
    """Grava a estrategia do robo. Chamado uma vez, na criacao: a estrategia do cliente nao muda depois."""
    caminho = pasta_robo(robo_id) / "estrategia.json"
    _gravar(caminho, estrategia)
    return caminho


def ler_estrategia(robo_id: str) -> dict | None:
    return _ler(pasta_robo(robo_id) / "estrategia.json")


def gravar_config(robo_id: str, *, magic: int, valor_alocado: float, ligado: bool,
                  fechar_ao_desligar: bool = False, versao_executor: str = "1") -> Path:
    caminho = pasta_robo(robo_id) / "config.json"
    _gravar(caminho, {
        "robo_id": robo_id,
        "magic": int(magic),
        "valor_alocado": round(float(valor_alocado), 2),
        "ligado": bool(ligado),
        "fechar_ao_desligar": bool(fechar_ao_desligar),
        "versao_executor": str(versao_executor),
        "gravado_em": int(time.time()),
    })
    return caminho


def ler_status(robo_id: str) -> dict | None:
    """Status escrito pelo executor. Acrescenta 'vivo': se o executor escreveu agora pouco."""
    s = _ler(pasta_robo(robo_id) / "status.json")
    if s is None:
        return None
    arq = pasta_robo(robo_id) / "status.json"
    try:
        idade = max(0.0, time.time() - arq.stat().st_mtime)
    except OSError:
        idade = float("inf")
    s["idade_segundos"] = round(idade, 1)
    s["vivo"] = idade <= STATUS_VELHO_SEGUNDOS
    return s


def pausar_entradas(pausar: bool, motivo: str = "") -> Path:
    """Liga/desliga a pausa global. Usada so durante a instalacao de uma versao nova:
    nenhuma entrada nova, e as posicoes abertas seguem protegidas pelo stop no servidor."""
    caminho = pasta_troca() / "pausa.json"
    _gravar(caminho, {"pausar_entradas": bool(pausar), "motivo": motivo,
                      "gravado_em": int(time.time())})
    return caminho


def entradas_pausadas() -> tuple[bool, str]:
    d = _ler(pasta_troca() / "pausa.json")
    if not d:
        return False, ""
    return bool(d.get("pausar_entradas")), str(d.get("motivo") or "")


def apagar_robo(robo_id: str) -> None:
    """Remove os arquivos de troca de um robo. Nao e usado em atualizacao: so quando o cliente
    apaga o robo de proposito."""
    p = pasta_troca() / "robos" / robo_id
    if not p.is_dir():
        return
    for arq in p.iterdir():
        arq.unlink(missing_ok=True)
    p.rmdir()
