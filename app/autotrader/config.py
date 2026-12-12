"""Configuracao do programa, guardada no computador do cliente.

Fica em %APPDATA%\\AutoTrader\\config.json, fora da pasta de instalacao: atualizacao nenhuma apaga.
A chave da IA e do cliente, criada por ele no Google AI Studio. Nunca sai daqui para outro lugar
que nao seja a propria API do Google.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .caminhos import arquivo_config

PADRAO: dict[str, Any] = {
    "versao": 1,
    "ia": {
        "modo": "gemini",            # gemini | prompt
        "chave": "",                 # a chave do cliente, do Google AI Studio
        "modelo": "gemini-flash-latest",
    },
    "avisos": {
        "li_o_aviso_de_risco": False,
        "ja_vi_o_passo_a_passo_da_chave": False,
    },
    "atualizacao": {
        "checar": True,
        "versao_baixada": "",
    },
    "painel": {"tema": "escuro"},
}


def _mesclar(base: dict, novo: dict) -> dict:
    saida = dict(base)
    for k, v in (novo or {}).items():
        if isinstance(v, dict) and isinstance(saida.get(k), dict):
            saida[k] = _mesclar(saida[k], v)
        else:
            saida[k] = v
    return saida


def ler() -> dict:
    arq = arquivo_config()
    if not arq.exists():
        return json.loads(json.dumps(PADRAO))
    try:
        return _mesclar(PADRAO, json.loads(arq.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return json.loads(json.dumps(PADRAO))


def gravar(cfg: dict) -> None:
    arq = arquivo_config()
    arq.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(arq.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=1)
        os.replace(tmp, arq)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def mudar(caminho: str, valor: Any) -> dict:
    """mudar('ia.chave', 'AIza...') grava so aquele campo."""
    cfg = ler()
    alvo = cfg
    partes = caminho.split(".")
    for p in partes[:-1]:
        alvo = alvo.setdefault(p, {})
    alvo[partes[-1]] = valor
    gravar(cfg)
    return cfg


def chave_ia() -> str:
    return (ler().get("ia", {}).get("chave") or "").strip()


def sem_chave_para_mostrar(cfg: dict | None = None) -> dict:
    """A mesma configuracao, com a chave trocada por um resumo. E isso que vai para a tela."""
    cfg = json.loads(json.dumps(cfg or ler()))
    chave = (cfg.get("ia", {}).get("chave") or "").strip()
    cfg["ia"]["chave"] = ""
    cfg["ia"]["tem_chave"] = bool(chave)
    cfg["ia"]["chave_final"] = chave[-4:] if len(chave) >= 8 else ""
    return cfg
