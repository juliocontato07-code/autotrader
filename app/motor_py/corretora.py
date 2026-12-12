"""Corretoras: simulada (paper) e MetaTrader 5 (real).

A mesma interface serve para os dois, para a estrategia nao saber onde esta rodando:
    conta()                      -> {saldo, equity, moeda}
    especificacao(simbolo)       -> Ativo
    preco(simbolo)               -> (bid, ask)
    velas(simbolo, tf, n)        -> DataFrame
    posicoes(simbolo)            -> lista de dicts
    abrir(simbolo, lado, lote, sl, tp, comentario) -> dict
    fechar(ticket)               -> dict
"""
from __future__ import annotations

import itertools
import threading
from dataclasses import asdict

import pandas as pd

from .config import Ativo, ativo as spec_ativo

_lock = threading.Lock()
_mt5 = None


def conectar_mt5(cfg_mt5: dict | None = None):
    """Conecta no terminal MT5 (Windows). Reaproveita a conexao."""
    global _mt5
    with _lock:
        if _mt5 is not None:
            return _mt5
        try:
            import MetaTrader5 as mt5
        except ImportError as e:
            raise RuntimeError(
                "MetaTrader5 nao esta instalado. Ele so roda no Windows, com o terminal MT5 aberto: "
                "pip install MetaTrader5"
            ) from e
        cfg = cfg_mt5 or {}
        kw = {}
        if cfg.get("caminho_terminal"):
            kw["path"] = cfg["caminho_terminal"]
        if cfg.get("login"):
            kw.update(login=int(cfg["login"]), server=cfg.get("servidor"))
            if cfg.get("senha"):
                kw["password"] = cfg["senha"]
        if not mt5.initialize(**kw):
            raise RuntimeError(f"MT5 nao inicializou: {mt5.last_error()}. Abra o terminal e faca login.")
        _mt5 = mt5
        return _mt5


class CorretoraSimulada:
    """Paper trading: preco vem das velas, execucao no fechamento da vela, mesmos custos do backtest."""

    def __init__(self, cfg: dict, saldo: float | None = None):
        self.cfg = cfg
        self.saldo = float(saldo if saldo is not None else (cfg.get("conta", {}).get("saldo_inicial", 100.0)))
        self._pos: dict[int, dict] = {}
        self._ticket = itertools.count(1)
        self._ultimo: dict[str, float] = {}
        self._historico: list[dict] = []

    nome = "simulada"

    def especificacao(self, simbolo: str) -> Ativo:
        return spec_ativo(self.cfg, simbolo)

    def alimentar(self, simbolo: str, bid: float) -> None:
        self._ultimo[simbolo] = float(bid)

    def preco(self, simbolo: str):
        bid = self._ultimo.get(simbolo)
        if bid is None:
            raise RuntimeError(f"Sem preco de {simbolo} na corretora simulada (chame alimentar()).")
        return bid, bid + self.especificacao(simbolo).spread

    def velas(self, simbolo: str, tf: str, n: int = 1000) -> pd.DataFrame:
        raise RuntimeError("A corretora simulada nao tem historico: passe as velas pelo runner.")

    def conta(self) -> dict:
        return {"saldo": round(self.saldo, 2), "equity": round(self.equity(), 2), "moeda": "USD",
                "corretora": self.nome}

    def equity(self) -> float:
        total = self.saldo
        for p in self._pos.values():
            a = self.especificacao(p["simbolo"])
            bid = self._ultimo.get(p["simbolo"], p["entrada"])
            total += ((bid - p["entrada"]) if p["lado"] == 1 else (p["entrada"] - (bid + a.spread))) \
                * p["lote"] * a.contrato
        return total

    def posicoes(self, simbolo: str | None = None) -> list[dict]:
        return [dict(p) for p in self._pos.values() if simbolo is None or p["simbolo"] == simbolo]

    def abrir(self, simbolo: str, lado: int, lote: float, sl: float, tp: float, comentario: str = "") -> dict:
        a = self.especificacao(simbolo)
        bid, ask = self.preco(simbolo)
        entrada = ask if lado == 1 else bid
        t = next(self._ticket)
        self._pos[t] = {"ticket": t, "simbolo": simbolo, "lado": lado, "lote": lote, "entrada": entrada,
                        "sl": sl, "tp": tp, "comentario": comentario, "abertura": pd.Timestamp.utcnow().isoformat()}
        return {"ok": True, "ticket": t, "preco": entrada}

    def fechar(self, ticket: int) -> dict:
        p = self._pos.pop(ticket, None)
        if p is None:
            return {"ok": False, "erro": f"ticket {ticket} nao existe"}
        a = self.especificacao(p["simbolo"])
        bid, ask = self.preco(p["simbolo"])
        bruto = ((bid - p["entrada"]) if p["lado"] == 1 else (p["entrada"] - ask)) * p["lote"] * a.contrato
        custo = a.comissao_lote * p["lote"]
        self.saldo += bruto - custo
        reg = {**p, "saida": bid if p["lado"] == 1 else ask, "resultado": round(bruto - custo, 4),
               "fechamento": pd.Timestamp.utcnow().isoformat()}
        self._historico.append(reg)
        return {"ok": True, **reg}

    def historico(self) -> list[dict]:
        return list(self._historico)


class CorretoraMT5:
    """Execucao real no MetaTrader 5. So funciona no Windows com o terminal aberto e logado."""

    nome = "mt5"

    def __init__(self, cfg: dict, magic: int = 777001, desvio: int = 20):
        self.cfg = cfg
        self.magic = int(magic)
        self.desvio = int(desvio)
        self.mt5 = conectar_mt5(cfg.get("mt5"))

    def especificacao(self, simbolo: str) -> Ativo:
        mt5 = self.mt5
        if not mt5.symbol_select(simbolo, True):
            raise RuntimeError(f"Ativo {simbolo} indisponivel: {mt5.last_error()}")
        i = mt5.symbol_info(simbolo)
        if i is None:
            raise RuntimeError(f"Sem especificacao de {simbolo}: {mt5.last_error()}")
        spread = (i.ask - i.bid) if (i.ask and i.bid) else i.spread * i.point
        comissao = float((self.cfg.get("ativos", {}).get(simbolo, {}) or {}).get("comissao_lote", 0.0))
        return Ativo(simbolo, ponto=i.point, contrato=i.trade_contract_size, lote_min=i.volume_min,
                     lote_passo=i.volume_step, spread_pontos=round(spread / i.point, 2) if i.point else 0.0,
                     comissao_lote=comissao)

    def preco(self, simbolo: str):
        t = self.mt5.symbol_info_tick(simbolo)
        if t is None or not t.bid:
            raise RuntimeError(f"Sem cotacao de {simbolo}: {self.mt5.last_error()}")
        return t.bid, t.ask

    def velas(self, simbolo: str, tf: str, n: int = 1000) -> pd.DataFrame:
        from .dados import do_mt5
        return do_mt5(simbolo, tf, n, self.cfg.get("mt5"))

    def conta(self) -> dict:
        a = self.mt5.account_info()
        if a is None:
            raise RuntimeError(f"Sem dados da conta: {self.mt5.last_error()}")
        return {"saldo": a.balance, "equity": a.equity, "moeda": a.currency, "corretora": self.nome,
                "login": a.login, "servidor": a.server}

    def equity(self) -> float:
        return float(self.conta()["equity"])

    def posicoes(self, simbolo: str | None = None) -> list[dict]:
        ps = self.mt5.positions_get(symbol=simbolo) if simbolo else self.mt5.positions_get()
        out = []
        for p in ps or []:
            if p.magic != self.magic:
                continue
            out.append({"ticket": p.ticket, "simbolo": p.symbol, "lado": 1 if p.type == 0 else -1,
                        "lote": p.volume, "entrada": p.price_open, "sl": p.sl, "tp": p.tp,
                        "lucro": p.profit, "comentario": p.comment,
                        "abertura": pd.Timestamp(p.time, unit="s").isoformat()})
        return out

    def _normalizar(self, simbolo: str, preco: float) -> float:
        i = self.mt5.symbol_info(simbolo)
        return round(preco, i.digits)

    def abrir(self, simbolo: str, lado: int, lote: float, sl: float, tp: float, comentario: str = "") -> dict:
        mt5 = self.mt5
        i = mt5.symbol_info(simbolo)
        bid, ask = self.preco(simbolo)
        preco = ask if lado == 1 else bid
        minimo = i.trade_stops_level * i.point
        if minimo > 0:
            if lado == 1:
                sl, tp = min(sl, preco - minimo), max(tp, preco + minimo)
            else:
                sl, tp = max(sl, preco + minimo), min(tp, preco - minimo)
        pedido = {"action": mt5.TRADE_ACTION_DEAL, "symbol": simbolo, "volume": float(lote),
                  "type": mt5.ORDER_TYPE_BUY if lado == 1 else mt5.ORDER_TYPE_SELL, "price": preco,
                  "sl": self._normalizar(simbolo, sl), "tp": self._normalizar(simbolo, tp),
                  "deviation": self.desvio, "magic": self.magic, "comment": comentario[:31],
                  "type_time": mt5.ORDER_TIME_GTC, "type_filling": mt5.ORDER_FILLING_IOC}
        r = mt5.order_send(pedido)
        if r is None or r.retcode != mt5.TRADE_RETCODE_DONE:
            return {"ok": False, "erro": f"{getattr(r, 'retcode', '?')} {getattr(r, 'comment', mt5.last_error())}"}
        return {"ok": True, "ticket": r.order, "preco": r.price}

    def fechar(self, ticket: int) -> dict:
        mt5 = self.mt5
        ps = [p for p in (mt5.positions_get(ticket=ticket) or [])]
        if not ps:
            return {"ok": False, "erro": f"posicao {ticket} nao existe"}
        p = ps[0]
        bid, ask = self.preco(p.symbol)
        pedido = {"action": mt5.TRADE_ACTION_DEAL, "position": p.ticket, "symbol": p.symbol, "volume": p.volume,
                  "type": mt5.ORDER_TYPE_SELL if p.type == 0 else mt5.ORDER_TYPE_BUY,
                  "price": bid if p.type == 0 else ask, "deviation": self.desvio, "magic": self.magic,
                  "comment": "fecha", "type_time": mt5.ORDER_TIME_GTC, "type_filling": mt5.ORDER_FILLING_IOC}
        r = mt5.order_send(pedido)
        if r is None or r.retcode != mt5.TRADE_RETCODE_DONE:
            return {"ok": False, "erro": f"{getattr(r, 'retcode', '?')} {getattr(r, 'comment', mt5.last_error())}"}
        return {"ok": True, "ticket": ticket, "preco": r.price}


def criar(nome: str, cfg: dict, **kw):
    if nome in ("simulada", "paper"):
        return CorretoraSimulada(cfg, **kw)
    if nome == "mt5":
        return CorretoraMT5(cfg, **kw)
    raise KeyError(f"Corretora '{nome}' nao existe. Opcoes: simulada, mt5")
