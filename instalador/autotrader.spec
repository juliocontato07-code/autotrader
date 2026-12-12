# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller: junta o programa inteiro num executavel so.

O que entra: o codigo, a tela (HTML, CSS, JS), o catalogo de indicadores, as estrategias de
exemplo e os executores .ex5 ja compilados pelo MetaEditor no CI.

O que NAO entra: dado do cliente. Isso mora em %APPDATA%\\AutoTrader e nunca e tocado por uma
atualizacao.
"""
import os
from pathlib import Path

raiz = Path(os.environ.get("AT_RAIZ", ".")).resolve()
pkg = raiz / "app" / "autotrader"

dados = [
    (str(pkg / "web" / "estatico"), "autotrader/web/estatico"),
    (str(pkg / "schema" / "indicadores.json"), "autotrader/schema"),
    (str(pkg / "schema" / "exemplos"), "autotrader/schema/exemplos"),
]
if (pkg / "executores").exists():
    dados.append((str(pkg / "executores"), "autotrader/executores"))

escondidos = [
    "uvicorn.logging", "uvicorn.loops", "uvicorn.loops.auto", "uvicorn.protocols",
    "uvicorn.protocols.http", "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets", "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan", "uvicorn.lifespan.on", "uvicorn.lifespan.off",
]

# o import do MetaTrader5 esta dentro de um try, entao e melhor dizer na mao que ele entra
if os.name == "nt":
    escondidos.append("MetaTrader5")

a = Analysis(
    [str(raiz / "instalador" / "iniciar.py")],
    pathex=[str(raiz / "app")],
    binaries=[],
    datas=dados,
    hiddenimports=escondidos,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "pandas", "numpy", "pytest", "PIL"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="AutoTrader",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,            # a janela preta mostra o endereco do painel e os erros
    disable_windowed_traceback=False,
    icon=str(raiz / "instalador" / "icone.ico") if (raiz / "instalador" / "icone.ico").exists() else None,
)
