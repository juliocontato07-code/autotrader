"""Servidor local do painel.

Roda em 127.0.0.1 na maquina do cliente. Nao abre porta para a rede e nao fala com servidor nosso:
tudo que ele toca e o computador do cliente (arquivos em %APPDATA% e a pasta comum do MT5) e, quando
o cliente usa o chat, a API do Google com a chave dele.
"""
from __future__ import annotations

import json
import re
import secrets
from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from .. import NOME_PRODUTO, URL_VERSOES, VERSAO, atualizacao, config
from ..ia import conversas as cv
from ..ia import gemini, importar, prompt_completo
from ..ia.conversas import ErroConversa
from ..mt5 import contas as mod_contas
from ..mt5 import instalar as mod_instalar
from ..mt5 import ponte
from ..robos.registro import (MAX_ROBOS_POR_ESCRITORIO, ErroRegistro, Registro,
                              VERSAO_EXECUTOR_ATUAL)
from ..schema import CATALOGO

ESTATICO = Path(__file__).parent / "estatico"
TOKEN = secrets.token_urlsafe(24)      # trava simples: so quem abriu o programa tem este token

# Nomes pelos quais o painel aceita ser chamado. Conferir o cabecalho Host, e nao so de onde a
# conexao veio, e o que barra o truque do DNS: um site qualquer aponta o proprio dominio para
# 127.0.0.1, e dai o navegador trata a pagina dele como se fosse a nossa e entrega o token a ele.
# Com a conferencia abaixo, pedido que chega com outro nome e recusado antes de qualquer coisa.
HOSTS_LOCAIS = {"127.0.0.1", "localhost", "::1", "[::1]", "0.0.0.0"}


def _host_local(cabecalho: str | None) -> bool:
    h = (cabecalho or "").strip().lower()
    if not h:
        return False
    nome = h.split("]")[0] + "]" if h.startswith("[") else h.split(":")[0]
    return nome in HOSTS_LOCAIS


def _erro(ex: Exception, codigo: int = 400) -> JSONResponse:
    return JSONResponse({"ok": False, "erro": str(ex)}, status_code=codigo)


def _diagnostico(lista_contas, erro_contas: str, algo_dos_robos: list) -> dict:
    """Semaforo permanente do topo do painel: o cliente ve se esta tudo de pe sem ter
    que criar robo nem ir conferir no MetaTrader.

    Cada item vira uma luz: 'ok' verde, 'atencao' amarelo, 'parado' vermelho, 'nao_sei' cinza.
    """
    from ..caminhos import instalacoes_mt5

    try:
        instalado = bool(instalacoes_mt5())
    except Exception:
        instalado = False

    do_terminal = next((c for c in lista_contas if c.origem == "mt5"), None)
    aberto = mod_contas.terminal_aberto()

    if do_terminal is not None:
        algo = do_terminal.algo_trading
    elif algo_dos_robos:
        algo = False if any(a is False for a in algo_dos_robos) else True
    else:
        algo = None

    if not instalado:
        mt5_luz, mt5_txt = "parado", "MetaTrader 5 nao encontrado nesta maquina"
    elif do_terminal is not None:
        mt5_luz, mt5_txt = "ok", f"MetaTrader 5 conectado: {do_terminal.corretora or do_terminal.servidor}"
    elif aberto:
        mt5_luz, mt5_txt = "atencao", (erro_contas or "MetaTrader 5 aberto, mas sem conta logada")
    else:
        mt5_luz, mt5_txt = "atencao", "MetaTrader 5 instalado, mas fechado. Abra o terminal."

    if do_terminal is None:
        conta_luz, conta_txt = ("nao_sei", "Nenhuma conta lida ainda")
    else:
        conta_luz = "ok"
        conta_txt = (f"Conta {do_terminal.login} ({do_terminal.tipo}) "
                     f"{do_terminal.moeda} {do_terminal.saldo:,.2f}".replace(",", "@")
                     .replace(".", ",").replace("@", "."))

    if algo is True:
        algo_luz, algo_txt = "ok", "Algo Trading ligado: os robos podem abrir operacao"
    elif algo is False:
        algo_luz, algo_txt = "parado", ("Algo Trading DESLIGADO no MetaTrader. Nenhum robo opera "
                                        "assim. Ligue no botao da barra do MT5 ou aperte Ctrl+E.")
    else:
        algo_luz, algo_txt = "nao_sei", "Algo Trading: sem leitura (abra o MetaTrader e logue)"

    return {
        "itens": [
            {"chave": "mt5", "rotulo": "MetaTrader 5", "luz": mt5_luz, "texto": mt5_txt},
            {"chave": "conta", "rotulo": "Conta", "luz": conta_luz, "texto": conta_txt},
            {"chave": "algo", "rotulo": "Algo Trading", "luz": algo_luz, "texto": algo_txt},
        ],
        "tudo_ok": mt5_luz == "ok" and conta_luz == "ok" and algo_luz == "ok",
    }


def _estado_robo(r, status: dict | None) -> dict:
    d = r.como_dict()
    d["status"] = status
    vivo = bool(status and status.get("vivo"))
    d["executor_vivo"] = vivo
    if status:
        d["saldo"] = status.get("saldo_robo")
        d["patrimonio"] = status.get("patrimonio_robo")
        d["lucro_vida"] = status.get("lucro_vida")
        d["lucro_dia"] = status.get("lucro_dia")
        d["lucro_aberto"] = status.get("lucro_aberto")
        d["posicoes"] = status.get("posicoes")
        d["bloqueio"] = status.get("bloqueio")
        d["morto"] = bool(status.get("morto"))
        d["algo_trading_ligado"] = status.get("algo_trading_ligado")
    else:
        d["saldo"] = r.valor_alocado
        d["patrimonio"] = r.valor_alocado
        d["lucro_vida"] = 0.0
        d["lucro_dia"] = 0.0
        d["lucro_aberto"] = 0.0
        d["posicoes"] = 0
        d["bloqueio"] = "executor nao esta rodando neste terminal"
        d["morto"] = False
        d["algo_trading_ligado"] = None
    return d


def criar_app(registro: Registro | None = None, token: str | None = None) -> FastAPI:
    reg = registro or Registro()
    tok = token or TOKEN
    app = FastAPI(title=f"{NOME_PRODUTO} - painel", docs_url=None, redoc_url=None,
                  openapi_url=None)
    estado_att = atualizacao.Estado(versao_atual=VERSAO)

    @app.middleware("http")
    async def so_local(request: Request, chamar):
        cliente = request.client.host if request.client else ""
        if cliente not in ("127.0.0.1", "::1", "localhost", "testclient"):
            return JSONResponse({"ok": False, "erro": "acesso so pela propria maquina."},
                                status_code=403)
        if not _host_local(request.headers.get("host")):
            return JSONResponse({"ok": False, "erro": "o painel so atende por 127.0.0.1."},
                                status_code=403)
        if request.url.path.startswith("/api/"):
            enviado = request.headers.get("x-token") or request.query_params.get("token")
            if enviado != tok:
                return JSONResponse({"ok": False, "erro": "token invalido."}, status_code=403)
        return await chamar(request)

    # ---------------- tela ----------------

    @app.get("/", response_class=HTMLResponse)
    def inicio():
        arq = ESTATICO / "index.html"
        if not arq.exists():
            return HTMLResponse(f"<h1>{NOME_PRODUTO}</h1><p>tela nao instalada.</p>", 500)
        html = arq.read_text(encoding="utf-8").replace("{{TOKEN}}", tok)
        return HTMLResponse(html)

    if ESTATICO.exists():
        app.mount("/estatico", StaticFiles(directory=str(ESTATICO)), name="estatico")

    # ---------------- estado ----------------

    @app.get("/api/estado")
    def estado():
        reg.carregar()
        robos = reg.todos()
        status = {r.id: ponte.ler_status(r.id) for r in robos}
        try:
            lista_contas = mod_contas.listar([r.id for r in robos])
        except Exception as ex:                      # nunca derruba o painel por causa do MT5
            lista_contas, erro_contas = [], str(ex)
        else:
            erro_contas = ""
        pausado, motivo = ponte.entradas_pausadas()
        algo = [s.get("algo_trading_ligado") for s in status.values() if s and s.get("vivo")]
        diag = _diagnostico(lista_contas, erro_contas, algo)
        return {
            "ok": True,
            "produto": NOME_PRODUTO,
            "versao": VERSAO,
            "versao_executor": VERSAO_EXECUTOR_ATUAL,
            "atualizacao": estado_att.como_dict(),
            "max_robos_escritorio": MAX_ROBOS_POR_ESCRITORIO,
            "contas": [c.como_dict() for c in lista_contas],
            "erro_contas": erro_contas,
            "robos": [_estado_robo(r, status.get(r.id)) for r in robos],
            "pausa": {"pausado": pausado, "motivo": motivo},
            "algo_trading_desligado_em_algum": any(a is False for a in algo),
            "diagnostico": diag,
            "config": config.sem_chave_para_mostrar(),
        }

    @app.get("/api/contas")
    def listar_contas():
        mod_contas.esquecer_cache()      # pedido direto: vale ir no terminal de novo
        reg.carregar()
        try:
            return {"ok": True, "contas": [c.como_dict()
                                           for c in mod_contas.listar(reg.ids())]}
        except Exception as ex:
            return _erro(ex)

    # ---------------- robos ----------------

    def _saldo_da_conta(chave: str) -> float | None:
        try:
            for c in mod_contas.listar(reg.ids()):
                if c.chave == chave:
                    return c.livre if c.livre is not None else c.saldo
        except Exception:
            return None
        return None

    @app.post("/api/robos")
    def criar_robo(corpo: dict = Body(...)):
        try:
            login = int(corpo["conta_login"])
            servidor = str(corpo["conta_servidor"])
            r = reg.criar(nome=str(corpo.get("nome") or ""),
                          estrategia=corpo["estrategia"],
                          conta_login=login, conta_servidor=servidor,
                          demo=bool(corpo.get("demo", True)),
                          valor_alocado=float(corpo.get("valor_alocado") or 0),
                          saldo_disponivel=_saldo_da_conta(f"{login}@{servidor}"))
        except (KeyError, TypeError, ValueError) as ex:
            return _erro(ErroRegistro(f"faltou informacao para criar o robo: {ex}"))
        except ErroRegistro as ex:
            return _erro(ex)
        if corpo.get("conversa_id"):
            try:
                cv.marcar_enviada(str(corpo["conversa_id"]), r.id)
            except ErroConversa:
                pass
        return {"ok": True, "robo": _estado_robo(r, None)}

    @app.post("/api/robos/{robo_id}/ligar")
    def ligar(robo_id: str, corpo: dict = Body(default={})):
        try:
            r = reg.ligar(robo_id, bool(corpo.get("ligado", True)),
                          fechar_ao_desligar=corpo.get("fechar_ao_desligar"))
        except ErroRegistro as ex:
            return _erro(ex)
        return {"ok": True, "robo": _estado_robo(r, ponte.ler_status(r.id))}

    @app.post("/api/robos/{robo_id}/valor")
    def valor(robo_id: str, corpo: dict = Body(...)):
        try:
            r = reg.pegar(robo_id)
            r = reg.realocar(robo_id, float(corpo["valor_alocado"]),
                             saldo_disponivel=_saldo_da_conta(r.conta_chave))
        except (KeyError, TypeError, ValueError):
            return _erro(ErroRegistro("diga o valor que o robo pode usar."))
        except ErroRegistro as ex:
            return _erro(ex)
        return {"ok": True, "robo": _estado_robo(r, ponte.ler_status(r.id))}

    @app.post("/api/robos/{robo_id}/nome")
    def nome(robo_id: str, corpo: dict = Body(...)):
        try:
            r = reg.renomear(robo_id, str(corpo.get("nome") or ""))
        except ErroRegistro as ex:
            return _erro(ex)
        return {"ok": True, "robo": _estado_robo(r, ponte.ler_status(r.id))}

    @app.post("/api/robos/{robo_id}/para_real")
    def para_real(robo_id: str, corpo: dict = Body(...)):
        try:
            login = int(corpo["conta_login"])
            servidor = str(corpo["conta_servidor"])
            r = reg.enviar_para_real(robo_id, conta_login=login, conta_servidor=servidor,
                                     valor_alocado=float(corpo["valor_alocado"]),
                                     saldo_disponivel=_saldo_da_conta(f"{login}@{servidor}"),
                                     nome=corpo.get("nome"))
        except (KeyError, TypeError, ValueError):
            return _erro(ErroRegistro("escolha a conta real e o valor para o robo."))
        except ErroRegistro as ex:
            return _erro(ex)
        return {"ok": True, "robo": _estado_robo(r, None)}

    @app.post("/api/robos/{robo_id}/versao_executor")
    def versao_executor(robo_id: str, corpo: dict = Body(...)):
        try:
            r = reg.trocar_versao_executor(robo_id, str(corpo.get("versao") or ""))
        except ErroRegistro as ex:
            return _erro(ex)
        return {"ok": True, "robo": _estado_robo(r, ponte.ler_status(r.id))}

    @app.delete("/api/robos/{robo_id}")
    def apagar_robo(robo_id: str):
        try:
            reg.apagar(robo_id)
        except ErroRegistro as ex:
            return _erro(ex)
        return {"ok": True}

    @app.get("/api/robos/{robo_id}/estrategia")
    def estrategia_do_robo(robo_id: str):
        try:
            r = reg.pegar(robo_id)
        except ErroRegistro as ex:
            return _erro(ex, 404)
        try:
            return {"ok": True, "estrategia": json.loads(
                Path(r.arquivo_estrategia).read_text(encoding="utf-8"))}
        except (OSError, json.JSONDecodeError) as ex:
            return _erro(ErroRegistro(f"nao consegui ler a estrategia deste robo: {ex}"))

    # ---------------- criador de estrategias ----------------

    @app.get("/api/prompt", response_class=PlainTextResponse)
    def prompt():
        return prompt_completo()

    @app.post("/api/importar")
    def importar_json(corpo: dict = Body(...)):
        imp = importar(str(corpo.get("texto") or ""))
        return {"ok": imp.ok, **imp.como_dict()}

    @app.get("/api/exemplos")
    def exemplos():
        pasta = Path(__file__).resolve().parent.parent / "schema" / "exemplos"
        arq = pasta / "indice.json"
        if not arq.exists():
            return {"ok": True, "exemplos": []}
        try:
            return {"ok": True, **json.loads(arq.read_text(encoding="utf-8"))}
        except (OSError, json.JSONDecodeError) as ex:
            return _erro(ValueError(f"nao consegui ler os exemplos: {ex}"))

    @app.get("/api/exemplos/{arquivo}")
    def exemplo(arquivo: str):
        if not re.match(r"^[a-z0-9_]+\.json$", arquivo) or arquivo == "indice.json":
            return _erro(ValueError("exemplo desconhecido."), 404)
        caminho = Path(__file__).resolve().parent.parent / "schema" / "exemplos" / arquivo
        if not caminho.exists():
            return _erro(ValueError("exemplo desconhecido."), 404)
        try:
            return {"ok": True, "estrategia": json.loads(caminho.read_text(encoding="utf-8"))}
        except (OSError, json.JSONDecodeError) as ex:
            return _erro(ValueError(f"nao consegui ler o exemplo: {ex}"))

    @app.get("/api/indicadores")
    def indicadores():
        return {"ok": True, **CATALOGO.dados}

    @app.get("/api/conversas")
    def listar_conversas():
        return {"ok": True, "conversas": cv.listar()}

    @app.post("/api/conversas")
    def nova_conversa(corpo: dict = Body(default={})):
        c = cv.criar(modo=str(corpo.get("modo") or "gemini"))
        return {"ok": True, "conversa": c.como_dict()}

    @app.get("/api/conversas/{conversa_id}")
    def abrir_conversa(conversa_id: str):
        try:
            return {"ok": True, "conversa": cv.ler(conversa_id).como_dict()}
        except ErroConversa as ex:
            return _erro(ex, 404)

    @app.delete("/api/conversas/{conversa_id}")
    def apagar_conversa(conversa_id: str):
        try:
            cv.apagar(conversa_id)
        except ErroConversa as ex:
            return _erro(ex)
        return {"ok": True}

    @app.post("/api/conversas/{conversa_id}/mensagem")
    def mensagem(conversa_id: str, corpo: dict = Body(...)):
        cfg = config.ler()
        try:
            c = cv.adicionar(conversa_id, "cliente", str(corpo.get("texto") or ""))
        except ErroConversa as ex:
            return _erro(ex)
        try:
            resposta = gemini.conversar(
                [{"papel": m.papel, "texto": m.texto} for m in c.mensagens],
                chave=cfg["ia"].get("chave") or "",
                modelo=cfg["ia"].get("modelo") or gemini.MODELO_PADRAO)
        except gemini.ErroIA as ex:
            return JSONResponse({"ok": False, "erro": str(ex),
                                 "conversa": cv.ler(conversa_id).como_dict()}, status_code=400)
        c = cv.adicionar(conversa_id, "ia", resposta.texto)
        return {"ok": True, "conversa": c.como_dict()}

    # ---------------- configuracao ----------------

    @app.get("/api/config")
    def ler_config():
        return {"ok": True, "config": config.sem_chave_para_mostrar()}

    @app.post("/api/config")
    def gravar_config(corpo: dict = Body(...)):
        mudancas: dict[str, Any] = corpo.get("mudancas") or {}
        for caminho, valor in mudancas.items():
            if not isinstance(caminho, str) or caminho.count(".") > 2:
                return _erro(ValueError(f"campo de configuracao invalido: {caminho!r}"))
            config.mudar(caminho, valor)
        return {"ok": True, "config": config.sem_chave_para_mostrar()}

    @app.post("/api/ia/chave")
    def salvar_chave(corpo: dict = Body(...)):
        chave = str(corpo.get("chave") or "").strip()
        if not chave:
            config.mudar("ia.chave", "")
            return {"ok": True, "config": config.sem_chave_para_mostrar()}
        try:
            gemini.testar_chave(chave, config.ler()["ia"].get("modelo")
                                or gemini.MODELO_PADRAO)
        except gemini.ErroIA as ex:
            modelo = gemini.escolher_modelo(chave)       # talvez so o modelo esteja errado
            try:
                gemini.testar_chave(chave, modelo)
            except gemini.ErroIA:
                return _erro(ex)
            config.mudar("ia.modelo", modelo)
        config.mudar("ia.chave", chave)
        return {"ok": True, "config": config.sem_chave_para_mostrar()}

    @app.get("/api/ia/modelos")
    def modelos():
        chave = config.chave_ia()
        try:
            return {"ok": True, "modelos": gemini.listar_modelos(chave)}
        except gemini.ErroIA as ex:
            return _erro(ex)

    # ---------------- instalacao nos MetaTrader ----------------

    @app.get("/api/mt5/instalacoes")
    def mt5_instalacoes():
        from ..caminhos import instalacoes_mt5
        return {"ok": True,
                "versoes_executor": mod_instalar.versoes_disponiveis(),
                "instalacoes": [{"id": i.id, "pasta": str(i.pasta_dados),
                                 "experts": str(i.pasta_experts), "origem": i.origem}
                                for i in instalacoes_mt5()]}

    @app.post("/api/mt5/instalar")
    def mt5_instalar():
        res = mod_instalar.instalar_em_todos()
        return {"ok": all(r.ok for r in res) and bool(res),
                "resultados": [r.como_dict() for r in res]}

    @app.get("/api/robos/{robo_id}/passos")
    def passos(robo_id: str):
        try:
            r = reg.pegar(robo_id)
        except ErroRegistro as ex:
            return _erro(ex, 404)
        return {"ok": True, "passos": mod_instalar.passos_para_ligar(r)}

    # ---------------- atualizacao, em dois passos ----------------

    @app.post("/api/atualizacao/procurar")
    def att_procurar():
        estado_att.erro = ""
        try:
            estado_att.nova = atualizacao.procurar(URL_VERSOES, VERSAO)
        except atualizacao.ErroAtualizacao as ex:
            estado_att.erro = str(ex)
            estado_att.nova = None
        estado_att.baixada = bool(estado_att.nova and atualizacao.ja_baixada(estado_att.nova))
        return {"ok": not estado_att.erro, **estado_att.como_dict()}

    @app.post("/api/atualizacao/baixar")
    def att_baixar():
        """PASSO 1: so baixa. Nada e pausado; os robos seguem operando."""
        if not estado_att.nova:
            return _erro(atualizacao.ErroAtualizacao("nao tem versao nova para baixar."))
        try:
            atualizacao.baixar(estado_att.nova)
        except atualizacao.ErroAtualizacao as ex:
            estado_att.erro = str(ex)
            return _erro(ex)
        estado_att.baixada = True
        estado_att.erro = ""
        return {"ok": True, **estado_att.como_dict()}

    @app.post("/api/atualizacao/instalar")
    def att_instalar():
        """PASSO 2: aqui comeca a pausa, e so de entrada nova. Posicao aberta continua."""
        if not estado_att.nova or not estado_att.baixada:
            return _erro(atualizacao.ErroAtualizacao("baixe a nova versao primeiro."))
        try:
            atualizacao.instalar(estado_att.nova)
        except atualizacao.ErroAtualizacao as ex:
            estado_att.erro = str(ex)
            return _erro(ex)
        return {"ok": True, "instalando": True, **estado_att.como_dict()}

    @app.post("/api/atualizacao/cancelar_pausa")
    def att_cancelar():
        atualizacao.cancelar_pausa()
        return {"ok": True}

    return app
