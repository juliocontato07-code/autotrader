"""Validacao do JSON de estrategia.

Esta e a unica barreira entre um erro da IA e uma ordem na conta do cliente. Roda igual nas duas portas do
criador (chat no app e importacao de JSON de outra IA), sem excecao e sem modo que pule.

Nao conserta nada e nao adivinha: devolve a lista de erros, cada um com o campo e a mensagem em portugues
claro. Estrategia com um erro nao vira robo.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .catalogo import CATALOGO, Catalogo

SCHEMA_VERSAO = 1

OPERADORES = {
    "maior": "maior que", "menor": "menor que", "maior_igual": "maior ou igual a",
    "menor_igual": "menor ou igual a", "cruza_acima": "cruza para cima de",
    "cruza_abaixo": "cruza para baixo de", "sobe": "subiu em relacao a vela anterior",
    "desce": "caiu em relacao a vela anterior",
}
OPERADORES_SEM_DIREITA = {"sobe", "desce"}
JUNCOES = {"todas", "qualquer"}
CAMPOS_PRECO = {"open", "high", "low", "close", "medio", "tipico"}
MODOS_LOTE = {"minimo", "fixo", "risco"}
TIPOS_DISTANCIA = {"pontos", "atr", "percentual"}
LADOS = ("compra", "venda")
HORA = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
ID_VALIDO = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
NOME_VALIDO = re.compile(r"^[^\x00-\x1f]{1,60}$")

SHIFT_MIN = 1  # vela 0 esta em formacao: a regra nunca le ela, para nao mudar de opiniao no meio da vela


@dataclass
class Erro:
    campo: str
    mensagem: str

    def __str__(self) -> str:
        return f"{self.campo}: {self.mensagem}"


@dataclass
class Resultado:
    erros: list[Erro] = field(default_factory=list)
    avisos: list[Erro] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.erros

    def texto(self) -> str:
        if self.ok and not self.avisos:
            return "Estrategia valida."
        linhas = [f"- {e}" for e in self.erros]
        if self.avisos:
            linhas += ["", "Avisos:"] + [f"- {a}" for a in self.avisos]
        return "\n".join(linhas)

    def como_dict(self) -> dict:
        return {"ok": self.ok,
                "erros": [{"campo": e.campo, "mensagem": e.mensagem} for e in self.erros],
                "avisos": [{"campo": a.campo, "mensagem": a.mensagem} for a in self.avisos]}


class _V:
    def __init__(self, cat: Catalogo):
        self.cat = cat
        self.r = Resultado()
        self.ids: dict[str, str] = {}   # id do indicador -> funcao

    def erro(self, campo: str, msg: str) -> None:
        self.r.erros.append(Erro(campo, msg))

    def aviso(self, campo: str, msg: str) -> None:
        self.r.avisos.append(Erro(campo, msg))

    # ---------- utilidades ----------

    def _dict(self, valor: Any, campo: str) -> dict | None:
        if not isinstance(valor, dict):
            self.erro(campo, "precisa ser um objeto.")
            return None
        return valor

    def _num(self, valor: Any, campo: str, minimo=None, maximo=None, inteiro=False) -> float | None:
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            self.erro(campo, "precisa ser um numero.")
            return None
        if inteiro and float(valor) != int(valor):
            self.erro(campo, "precisa ser um numero inteiro.")
            return None
        if minimo is not None and valor < minimo:
            self.erro(campo, f"nao pode ser menor que {minimo}.")
            return None
        if maximo is not None and valor > maximo:
            self.erro(campo, f"nao pode ser maior que {maximo}.")
            return None
        return float(valor)

    def _bool(self, valor: Any, campo: str) -> bool:
        if not isinstance(valor, bool):
            self.erro(campo, "precisa ser verdadeiro ou falso.")
            return False
        return valor

    def _timeframe(self, valor: Any, campo: str) -> None:
        if valor not in self.cat.timeframes:
            self.erro(campo, f"timeframe '{valor}' nao existe no MetaTrader 5. "
                             f"Use um destes: {', '.join(self.cat.timeframes)}.")

    # ---------- blocos ----------

    def identificacao(self, e: dict) -> None:
        v = e.get("schema_versao")
        if v != SCHEMA_VERSAO:
            self.erro("schema_versao", f"esta estrategia diz ser da versao {v!r} e este executor le a "
                                       f"versao {SCHEMA_VERSAO}.")
        if not isinstance(e.get("nome"), str) or not NOME_VALIDO.match(e.get("nome") or ""):
            self.erro("nome", "precisa ser um texto de 1 a 60 caracteres.")
        if not isinstance(e.get("ativo"), str) or not e["ativo"].strip():
            self.erro("ativo", "precisa ser o nome do ativo como aparece no MetaTrader 5, por exemplo EURUSD.")
        self._timeframe(e.get("timeframe"), "timeframe")

    def indicadores(self, e: dict) -> None:
        ind = e.get("indicadores")
        if ind in (None, {}):
            return  # estrategia so de preco e permitida
        ind = self._dict(ind, "indicadores")
        if ind is None:
            return
        for ident, spec in ind.items():
            campo = f"indicadores.{ident}"
            if not ID_VALIDO.match(str(ident)):
                self.erro(campo, "o apelido do indicador deve comecar com letra minuscula e usar so "
                                 "letras, numeros e _ (ate 32 caracteres).")
                continue
            spec = self._dict(spec, campo)
            if spec is None:
                continue
            fn = spec.get("funcao")
            if not self.cat.tem(fn):
                self.erro(f"{campo}.funcao", f"o indicador '{fn}' nao existe. "
                                             f"Veja a lista de indicadores aceitos.")
                continue
            self.ids[ident] = fn
            if "timeframe" in spec and spec["timeframe"] is not None:
                self._timeframe(spec["timeframe"], f"{campo}.timeframe")
            self._params(fn, spec.get("params") or {}, f"{campo}.params")

    def _params(self, fn: str, params: Any, campo: str) -> None:
        params = self._dict(params, campo)
        if params is None:
            return
        spec = self.cat.spec(fn)
        esperados = {p["nome"]: p for p in spec["parametros"]}
        sobrando = sorted(set(params) - set(esperados))
        if sobrando:
            self.erro(campo, f"{fn} nao tem o parametro {', '.join(sobrando)}. "
                             f"Parametros de {fn}: {', '.join(esperados) or 'nenhum'}.")
        for nome, p in esperados.items():
            if nome not in params:
                self.erro(f"{campo}.{nome}", f"falta o parametro '{nome}' ({p['rotulo']}) de {fn}.")
                continue
            valor = params[nome]
            if p["tipo"] in self.cat.enums:
                if valor not in p["opcoes"]:
                    self.erro(f"{campo}.{nome}", f"'{valor}' nao vale para {p['rotulo']}. "
                                                 f"Use: {', '.join(p['opcoes'])}.")
            elif p["tipo"] == "int":
                minimo = 0 if "shift" in nome else 1
                self._num(valor, f"{campo}.{nome}", minimo=minimo, maximo=100000, inteiro=True)
            elif p["tipo"] == "double":
                self._num(valor, f"{campo}.{nome}", minimo=0.0000001, maximo=100000)
            else:
                self.erro(f"{campo}.{nome}", f"tipo de parametro desconhecido: {p['tipo']}.")

    # ---------- condicoes ----------

    def operando(self, op: Any, campo: str) -> None:
        op = self._dict(op, campo)
        if op is None:
            return
        tipo = op.get("tipo")
        if tipo == "indicador":
            ident = op.get("id")
            if ident not in self.ids:
                self.erro(f"{campo}.id", f"nao existe indicador com o apelido '{ident}'. "
                                         f"Declare em 'indicadores' antes de usar.")
                return
            fn = self.ids[ident]
            linhas = self.cat.linhas(fn)
            linha = op.get("linha", 0)
            if linha not in linhas:
                nomes = ", ".join(f"{i} ({self.cat.nome_linha(fn, i)})" for i in linhas)
                self.erro(f"{campo}.linha", f"{fn} nao tem a linha {linha!r}. Linhas de {fn}: {nomes}.")
            self._num(op.get("shift", SHIFT_MIN), f"{campo}.shift", minimo=SHIFT_MIN, maximo=1000,
                      inteiro=True)
        elif tipo == "preco":
            if op.get("campo") not in CAMPOS_PRECO:
                self.erro(f"{campo}.campo", f"'{op.get('campo')}' nao e um preco. "
                                            f"Use: {', '.join(sorted(CAMPOS_PRECO))}.")
            self._num(op.get("shift", SHIFT_MIN), f"{campo}.shift", minimo=SHIFT_MIN, maximo=1000,
                      inteiro=True)
        elif tipo == "numero":
            self._num(op.get("valor"), f"{campo}.valor")
        else:
            self.erro(f"{campo}.tipo", f"'{tipo}' nao e uma fonte de valor. "
                                       f"Use: indicador, preco ou numero.")

    def condicao(self, c: Any, campo: str) -> None:
        c = self._dict(c, campo)
        if c is None:
            return
        operador = c.get("operador")
        if operador not in OPERADORES:
            self.erro(f"{campo}.operador", f"'{operador}' nao e uma comparacao aceita. "
                                           f"Use: {', '.join(OPERADORES)}.")
            return
        self.operando(c.get("esquerda"), f"{campo}.esquerda")
        if operador in OPERADORES_SEM_DIREITA:
            if c.get("direita") is not None:
                self.erro(f"{campo}.direita", f"a comparacao '{operador}' olha so um valor; "
                                              f"nao leva 'direita'.")
        else:
            if c.get("direita") is None:
                self.erro(f"{campo}.direita", f"a comparacao '{operador}' precisa do segundo valor.")
            else:
                self.operando(c["direita"], f"{campo}.direita")
                if (operador in ("cruza_acima", "cruza_abaixo")
                        and isinstance(c.get("esquerda"), dict)
                        and c["esquerda"].get("tipo") == "numero"):
                    self.erro(f"{campo}.esquerda", "um numero fixo nao cruza nada; do lado esquerdo de um "
                                                   "cruzamento use um indicador ou o preco.")

    def grupo_condicoes(self, g: Any, campo: str, obrigatorio: bool) -> bool:
        if g is None:
            if obrigatorio:
                self.erro(campo, "falta este bloco.")
            return False
        g = self._dict(g, campo)
        if g is None:
            return False
        juncao = g.get("juncao", "todas")
        if juncao not in JUNCOES:
            self.erro(f"{campo}.juncao", f"'{juncao}' nao vale. Use 'todas' (todas tem que ser "
                                         f"verdadeiras) ou 'qualquer' (basta uma).")
        conds = g.get("condicoes")
        if not isinstance(conds, list) or not conds:
            self.erro(f"{campo}.condicoes", "precisa ter pelo menos uma condicao.")
            return False
        if len(conds) > 20:
            self.erro(f"{campo}.condicoes", "no maximo 20 condicoes por bloco.")
        for i, c in enumerate(conds):
            self.condicao(c, f"{campo}.condicoes[{i}]")
        return True

    def entrada(self, e: dict) -> None:
        ent = self._dict(e.get("entrada"), "entrada")
        if ent is None:
            return
        tem = [lado for lado in LADOS if ent.get(lado) is not None]
        if not tem:
            self.erro("entrada", "a estrategia precisa de pelo menos um lado: 'compra' ou 'venda'.")
            return
        for lado in tem:
            self.grupo_condicoes(ent[lado], f"entrada.{lado}", obrigatorio=True)

    # ---------- saida ----------

    def distancia(self, d: Any, campo: str, obrigatorio: bool) -> None:
        if d is None:
            if obrigatorio:
                self.erro(campo, "e obrigatorio. Toda operacao de todo robo tem stop e alvo; "
                                 "nao existe estrategia sem os dois.")
            return
        d = self._dict(d, campo)
        if d is None:
            return
        tipo = d.get("tipo")
        if tipo not in TIPOS_DISTANCIA:
            self.erro(f"{campo}.tipo", f"'{tipo}' nao vale. Use 'pontos' (pontos do ativo), "
                                       f"'atr' (multiplo do ATR) ou 'percentual' (% do preco).")
            return
        if tipo == "atr":
            ident = d.get("indicador")
            if ident not in self.ids:
                self.erro(f"{campo}.indicador", f"para medir em ATR, declare um indicador iATR em "
                                                f"'indicadores' e aponte o apelido aqui "
                                                f"(recebido: {ident!r}).")
            elif self.ids[ident] != "iATR":
                self.erro(f"{campo}.indicador", f"'{ident}' e {self.ids[ident]}, nao iATR.")
            self._num(d.get("multiplicador"), f"{campo}.multiplicador", minimo=0.1, maximo=50)
        elif tipo == "pontos":
            self._num(d.get("valor"), f"{campo}.valor", minimo=1, maximo=1000000, inteiro=True)
        else:
            self._num(d.get("valor"), f"{campo}.valor", minimo=0.01, maximo=90)

    def saida(self, e: dict) -> None:
        s = self._dict(e.get("saida"), "saida")
        if s is None:
            return
        self.distancia(s.get("stop"), "saida.stop", obrigatorio=True)
        self.distancia(s.get("alvo"), "saida.alvo", obrigatorio=True)

        tr = s.get("trailing")
        if tr is not None:
            tr = self._dict(tr, "saida.trailing")
            if tr is not None and self._bool(tr.get("ligado", False), "saida.trailing.ligado"):
                self.distancia(tr.get("distancia"), "saida.trailing.distancia", obrigatorio=True)
                if tr.get("iniciar_em") is not None:
                    self.distancia(tr["iniciar_em"], "saida.trailing.iniciar_em", obrigatorio=False)
                self.aviso("saida.trailing", "trailing e stop movido pelo executor e nao existe no servidor "
                                             "da corretora: com o executor parado o stop para de andar e "
                                             "fica valendo o ultimo nivel enviado.")
        be = s.get("breakeven")
        if be is not None:
            be = self._dict(be, "saida.breakeven")
            if be is not None and self._bool(be.get("ligado", False), "saida.breakeven.ligado"):
                self.distancia(be.get("apos"), "saida.breakeven.apos", obrigatorio=True)

        pl = s.get("por_logica")
        if pl is not None:
            pl = self._dict(pl, "saida.por_logica")
            if pl is not None:
                for lado in LADOS:
                    if pl.get(lado) is not None:
                        self.grupo_condicoes(pl[lado], f"saida.por_logica.{lado}", obrigatorio=False)

        if s.get("tempo_maximo_horas") is not None:
            self._num(s["tempo_maximo_horas"], "saida.tempo_maximo_horas", minimo=1, maximo=24 * 365,
                      inteiro=True)

    # ---------- gestao ----------

    def gestao(self, e: dict) -> None:
        g = self._dict(e.get("gestao"), "gestao")
        if g is None:
            return
        lote = self._dict(g.get("lote"), "gestao.lote")
        if lote is not None:
            modo = lote.get("modo")
            if modo not in MODOS_LOTE:
                self.erro("gestao.lote.modo", f"'{modo}' nao vale. Use 'minimo' (lote minimo do ativo), "
                                              f"'fixo' (lote que voce escolher) ou 'risco' "
                                              f"(% do valor alocado por operacao).")
            elif modo == "fixo":
                self._num(lote.get("valor"), "gestao.lote.valor", minimo=0.001, maximo=1000)
            elif modo == "risco":
                self._num(lote.get("risco_pct"), "gestao.lote.risco_pct", minimo=0.01, maximo=100)

        self._num(g.get("max_posicoes", 1), "gestao.max_posicoes", minimo=1, maximo=100, inteiro=True)
        for nome, maximo in (("max_trades_dia", 10000), ("max_perdas_seguidas", 1000),
                             ("pausa_apos_perdas_minutos", 60 * 24 * 30), ("spread_maximo_pontos", 1000000)):
            if g.get(nome) is not None:
                self._num(g[nome], f"gestao.{nome}", minimo=0, maximo=maximo, inteiro=True)
        for nome in ("perda_maxima_dia_pct", "drawdown_maximo_pct"):
            if g.get(nome) is not None:
                self._num(g[nome], f"gestao.{nome}", minimo=0, maximo=100)
        if not g.get("drawdown_maximo_pct"):
            self.aviso("gestao.drawdown_maximo_pct", "sem drawdown maximo o robo so para quando voce "
                                                     "desligar ou o valor alocado acabar.")
        if g.get("max_perdas_seguidas") and not g.get("pausa_apos_perdas_minutos"):
            self.erro("gestao.pausa_apos_perdas_minutos", "voce definiu um limite de perdas seguidas; "
                                                          "diga por quantos minutos o robo pausa ao bater "
                                                          "nele.")

    # ---------- janela ----------

    def janela(self, e: dict) -> None:
        j = e.get("janela")
        if j is None:
            return
        j = self._dict(j, "janela")
        if j is None:
            return
        dias = j.get("dias_semana")
        if dias is not None:
            if (not isinstance(dias, list) or not dias
                    or any(not isinstance(d, int) or isinstance(d, bool) or not 0 <= d <= 6 for d in dias)):
                self.erro("janela.dias_semana", "use uma lista de dias de 0 (domingo) a 6 (sabado), "
                                                "por exemplo [1,2,3,4,5] para a semana util.")
            elif len(set(dias)) != len(dias):
                self.erro("janela.dias_semana", "tem dia repetido.")
        for nome in ("hora_inicio", "hora_fim"):
            if j.get(nome) is not None and not HORA.match(str(j[nome])):
                self.erro(f"janela.{nome}", f"use hora no formato HH:MM, por exemplo 09:30 "
                                            f"(recebido: {j[nome]!r}).")
        if j.get("fuso_servidor_utc") is not None:
            self._num(j["fuso_servidor_utc"], "janela.fuso_servidor_utc", minimo=-12, maximo=14)
        for nome in ("fechar_antes_fim_semana", "fechar_antes_rollover"):
            if j.get(nome) is not None:
                self._bool(j[nome], f"janela.{nome}")


def validar(estrategia: Any, catalogo: Catalogo | None = None) -> Resultado:
    """Confere o JSON inteiro e devolve todos os erros de uma vez."""
    v = _V(catalogo or CATALOGO)
    e = v._dict(estrategia, "estrategia")
    if e is None:
        return v.r
    conhecidos = {"schema_versao", "nome", "ativo", "timeframe", "indicadores", "entrada", "saida",
                  "gestao", "janela", "observacao"}
    sobrando = sorted(set(e) - conhecidos)
    if sobrando:
        v.erro("estrategia", f"campo que nao existe no schema: {', '.join(sobrando)}. "
                             f"Campos aceitos: {', '.join(sorted(conhecidos))}.")
    v.identificacao(e)
    v.indicadores(e)
    v.entrada(e)
    v.saida(e)
    v.gestao(e)
    v.janela(e)
    return v.r
