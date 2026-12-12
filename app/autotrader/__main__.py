"""Ponto de entrada do programa.

Sobe o painel em 127.0.0.1 numa porta livre, instala o executor nos MetaTrader encontrados e abre
a tela. O token da sessao vai so na URL que o programa mesmo abre: ninguem de fora entra.
"""
from __future__ import annotations

import argparse
import secrets
import socket
import sys
import threading
import time
import webbrowser

from . import NOME_PRODUTO, VERSAO
from .mt5 import instalar as mod_instalar
from .robos.registro import Registro
from .web.servidor import criar_app


def porta_livre(preferida: int = 8777) -> int:
    for porta in [preferida] + list(range(8800, 8900)):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", porta))
                return porta
            except OSError:
                continue
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def preparar() -> list[str]:
    """O que da para fazer sozinho no comeco: copiar o executor para os MetaTrader da maquina."""
    recados = []
    try:
        resultados = mod_instalar.instalar_em_todos()
    except Exception as ex:                         # nunca impede o programa de abrir
        return [f"nao consegui instalar o executor nos MetaTrader: {ex}"]
    if not resultados:
        recados.append("nenhuma instalacao do MetaTrader 5 encontrada nesta maquina.")
    for r in resultados:
        if r.erro:
            recados.append(r.erro)
        elif r.copiados:
            recados.append(f"executor instalado em {r.pasta}: {', '.join(r.copiados)}")
    return recados


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog=NOME_PRODUTO.lower(), description=f"{NOME_PRODUTO} {VERSAO}")
    ap.add_argument("--porta", type=int, default=0, help="porta do painel (0 = escolher sozinho)")
    ap.add_argument("--sem-navegador", action="store_true", help="nao abrir a tela sozinho")
    ap.add_argument("--janela", action="store_true",
                    help="abrir numa janela propria, se o sistema tiver suporte")
    ap.add_argument("--versao", action="store_true", help="mostrar a versao e sair")
    args = ap.parse_args(argv)

    if args.versao:
        print(f"{NOME_PRODUTO} {VERSAO}")
        return 0

    for recado in preparar():
        print(recado)

    registro = Registro()
    registro.sincronizar_todos()          # garante que o que esta no painel esta na pasta comum

    token = secrets.token_urlsafe(24)
    porta = args.porta or porta_livre()
    app = criar_app(registro, token=token)
    endereco = f"http://127.0.0.1:{porta}/"

    import uvicorn
    config = uvicorn.Config(app, host="127.0.0.1", port=porta, log_level="warning")
    servidor = uvicorn.Server(config)

    print(f"{NOME_PRODUTO} {VERSAO}")
    print(f"painel em {endereco}")
    print("feche esta janela para desligar o painel. Os robos ligados continuam no MetaTrader 5.")

    if args.janela:
        t = threading.Thread(target=servidor.run, daemon=True)
        t.start()
        time.sleep(1.0)
        try:
            import webview                                   # noqa: PLC0415
        except ImportError:
            print("janela propria nao disponivel; abrindo no navegador.")
            webbrowser.open(endereco)
            t.join()
            return 0
        janela = webview.create_window(NOME_PRODUTO, endereco, width=1280, height=840,
                                       min_size=(1024, 700))
        webview.start()
        del janela
        return 0

    if not args.sem_navegador:
        threading.Timer(1.2, lambda: webbrowser.open(endereco)).start()
    servidor.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
