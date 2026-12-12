"""Descoberta de contas do MetaTrader 5.

Duas fontes, porque uma so nao basta:

1. A biblioteca Python do MT5 enxerga a conta do terminal que esta aberto, uma por vez. E dela que sai o
   saldo disponivel na hora de alocar valor num robo.
2. Os arquivos de status escritos pelos executores, que contam de QUALQUER terminal da maquina. E por aqui
   que o painel mostra demo e real ao mesmo tempo, com varias contas de cada.

A fonte 1 so existe no Windows com o terminal aberto. Fora disso, o painel vive da fonte 2.

Duas regras que valem a pena nao esquecer:

- O painel NUNCA abre o MetaTrader sozinho. A biblioteca do MT5 abre o terminal quando a gente
  chama initialize() e ele nao esta rodando. Isso assusta o cliente, e nao resolve nada: com o MT5
  fechado nenhum robo esta operando mesmo. Entao a gente olha antes se ja existe terminal aberto.
- A tela pergunta o estado a cada 3 segundos. Fazer o aperto de mao com o terminal a cada 3
  segundos e caro e da erro a toa, entao a resposta fica guardada por alguns segundos.
"""
from __future__ import annotations

import platform
import subprocess
import time
from dataclasses import asdict, dataclass

from . import ponte

CACHE_SEGUNDOS = 10
PROCESSOS_MT5 = ("terminal64.exe", "terminal.exe")
_cache: dict = {"em": 0.0, "conta": None}


@dataclass
class Conta:
    login: int
    servidor: str
    moeda: str
    demo: bool
    nome: str = ""
    saldo: float | None = None
    patrimonio: float | None = None
    livre: float | None = None
    corretora: str = ""
    origem: str = "status"     # 'mt5' (terminal aberto agora) ou 'status' (visto pelos executores)
    algo_trading: bool | None = None   # o botao Algo Trading do terminal; None quando nao se sabe

    @property
    def chave(self) -> str:
        return f"{self.login}@{self.servidor}"

    @property
    def tipo(self) -> str:
        return "demo" if self.demo else "real"

    def como_dict(self) -> dict:
        d = asdict(self)
        d["chave"] = self.chave
        d["tipo"] = self.tipo
        return d


class SemMT5(RuntimeError):
    pass


def _mt5():
    if platform.system() != "Windows":
        raise SemMT5("a biblioteca do MetaTrader 5 so roda no Windows.")
    try:
        import MetaTrader5 as mt5  # noqa: PLC0415
    except ImportError as e:
        raise SemMT5("a biblioteca MetaTrader5 nao esta instalada.") from e
    return mt5


def terminal_aberto() -> bool:
    """Ja existe um MetaTrader 5 rodando? Se nao, a gente nem encosta na biblioteca dele."""
    if platform.system() != "Windows":
        return False
    for nome in PROCESSOS_MT5:
        try:
            r = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {nome}", "/NH"],
                               capture_output=True, text=True, timeout=10,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError):
            return True          # na duvida, deixa tentar: o pior caso e um erro tratado
        if nome.lower() in (r.stdout or "").lower():
            return True
    return False


def conta_do_terminal(caminho_terminal: str | None = None) -> Conta:
    """Conta do terminal MT5 aberto agora. Levanta SemMT5 fora do Windows."""
    mt5 = _mt5()
    if not caminho_terminal and not terminal_aberto():
        raise SemMT5("o MetaTrader 5 nao esta aberto. Abra o terminal e faca login na conta.")
    kw = {"path": caminho_terminal} if caminho_terminal else {}
    if not mt5.initialize(**kw):
        raise SemMT5(f"o MetaTrader 5 nao respondeu: {mt5.last_error()}. "
                     f"Abra o terminal e faca login na conta.")
    try:
        info = mt5.account_info()
        if info is None:
            raise SemMT5(f"o terminal esta aberto mas sem conta logada: {mt5.last_error()}")
        # trade_allowed do terminal e o estado do botao Algo Trading. E por aqui que o painel
        # sabe dizer se as entradas estao liberadas mesmo sem nenhum robo rodando ainda.
        term = mt5.terminal_info()
        algo = bool(term.trade_allowed) if term is not None else None
        return Conta(
            login=int(info.login), servidor=str(info.server), moeda=str(info.currency),
            demo=(info.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO),
            nome=str(info.name), saldo=float(info.balance), patrimonio=float(info.equity),
            livre=float(info.margin_free), corretora=str(info.company), origem="mt5",
            algo_trading=algo,
        )
    finally:
        mt5.shutdown()


def contas_vistas_pelos_executores(robo_ids: list[str]) -> list[Conta]:
    """Contas que aparecem nos status dos executores. Funciona com varios terminais ao mesmo tempo."""
    vistas: dict[str, Conta] = {}
    for rid in robo_ids:
        s = ponte.ler_status(rid)
        if not s or not s.get("conta_login"):
            continue
        c = Conta(login=int(s["conta_login"]), servidor=str(s.get("conta_servidor") or ""),
                  moeda=str(s.get("conta_moeda") or ""), demo=bool(s.get("conta_demo")),
                  origem="status")
        vistas.setdefault(c.chave, c)
    return list(vistas.values())


def conta_do_terminal_guardada() -> Conta | None:
    """A mesma coisa, mas sem repetir o aperto de mao a cada vez que a tela pergunta."""
    agora = time.monotonic()
    if agora - _cache["em"] < CACHE_SEGUNDOS:
        return _cache["conta"]
    try:
        conta = conta_do_terminal()
    except SemMT5:
        conta = None
    _cache["em"], _cache["conta"] = agora, conta
    return conta


def esquecer_cache() -> None:
    """Chamado depois de algo que muda a conta, para a proxima leitura ir no terminal."""
    _cache["em"], _cache["conta"] = 0.0, None


def listar(robo_ids: list[str] | None = None) -> list[Conta]:
    """Junta as duas fontes. A do terminal aberto tem prioridade, porque traz saldo."""
    achadas: dict[str, Conta] = {}
    for c in contas_vistas_pelos_executores(robo_ids or []):
        achadas[c.chave] = c
    c = conta_do_terminal_guardada()
    if c is not None:
        achadas[c.chave] = c
    return sorted(achadas.values(), key=lambda c: (c.demo is False, c.servidor, c.login))
