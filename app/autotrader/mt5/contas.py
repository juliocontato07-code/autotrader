"""Descoberta de contas do MetaTrader 5.

Duas fontes, porque uma so nao basta:

1. A biblioteca Python do MT5 enxerga a conta do terminal que esta aberto, uma por vez. E dela que sai o
   saldo disponivel na hora de alocar valor num robo.
2. Os arquivos de status escritos pelos executores, que contam de QUALQUER terminal da maquina. E por aqui
   que o painel mostra demo e real ao mesmo tempo, com varias contas de cada.

A fonte 1 so existe no Windows com o terminal aberto. Fora disso, o painel vive da fonte 2.
"""
from __future__ import annotations

import platform
from dataclasses import asdict, dataclass

from . import ponte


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


def conta_do_terminal(caminho_terminal: str | None = None) -> Conta:
    """Conta do terminal MT5 aberto agora. Levanta SemMT5 fora do Windows."""
    mt5 = _mt5()
    kw = {"path": caminho_terminal} if caminho_terminal else {}
    if not mt5.initialize(**kw):
        raise SemMT5(f"o MetaTrader 5 nao respondeu: {mt5.last_error()}. "
                     f"Abra o terminal e faca login na conta.")
    try:
        info = mt5.account_info()
        if info is None:
            raise SemMT5(f"o terminal esta aberto mas sem conta logada: {mt5.last_error()}")
        return Conta(
            login=int(info.login), servidor=str(info.server), moeda=str(info.currency),
            demo=(info.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO),
            nome=str(info.name), saldo=float(info.balance), patrimonio=float(info.equity),
            livre=float(info.margin_free), corretora=str(info.company), origem="mt5",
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


def listar(robo_ids: list[str] | None = None) -> list[Conta]:
    """Junta as duas fontes. A do terminal aberto tem prioridade, porque traz saldo."""
    achadas: dict[str, Conta] = {}
    for c in contas_vistas_pelos_executores(robo_ids or []):
        achadas[c.chave] = c
    try:
        c = conta_do_terminal()
        achadas[c.chave] = c
    except SemMT5:
        pass
    return sorted(achadas.values(), key=lambda c: (c.demo is False, c.servidor, c.login))
