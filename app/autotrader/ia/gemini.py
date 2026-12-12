"""Conversa com o Gemini usando a chave do proprio cliente (porta 1).

Plano gratuito, modelo Flash. A chave e criada pelo cliente no Google AI Studio e fica no
computador dele. Nao existe chave nossa embutida no programa: o limite do plano gratuito e por
projeto e travaria com varios clientes, e no plano gratuito o Google usa os dados.

Chamada feita com urllib, de proposito: o instalador nao precisa carregar mais nenhuma dependencia
para o chat funcionar.
"""
from __future__ import annotations

import json
import socket
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from .prompt import prompt_sistema

BASE = "https://generativelanguage.googleapis.com/v1beta/models"

# Nome de modelo e coisa que o Google troca. Este e so o primeiro palpite: na primeira vez que o
# cliente salva a chave, o programa chama listar_modelos() e grava o nome que existe de verdade na
# conta dele (escolher_modelo). Se um dia o nome gravado sair do ar, a resposta 404 manda o cliente
# para a lista. Nada aqui depende de o nome abaixo continuar valendo.
MODELO_PADRAO = "gemini-flash-latest"
# na falta de rede, a ordem de preferencia: o mais barato que aguenta o nosso prompt
PREFERENCIA = ("flash-latest", "flash", "flash-lite", "pro")
TEMPO_LIMITE = 120
MAX_TURNOS = 60          # a conversa inteira vai a cada pedido; mais que isso nao cabe no gratuito


class ErroIA(Exception):
    """Erro para mostrar ao cliente, ja em portugues."""


@dataclass
class Resposta:
    texto: str
    bruto: dict = field(default_factory=dict)


def _pedir(url: str, corpo: dict | None = None) -> dict:
    if corpo is None:
        req = urllib.request.Request(url, method="GET")
    else:
        dados = json.dumps(corpo).encode("utf-8")
        req = urllib.request.Request(url, data=dados, method="POST",
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TEMPO_LIMITE) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        corpo_erro = ""
        try:
            corpo_erro = ex.read().decode("utf-8", "replace")
        except Exception:
            pass
        raise ErroIA(_traduzir(ex.code, corpo_erro)) from ex
    except urllib.error.URLError as ex:
        raise ErroIA("nao consegui falar com o Google. Veja se o computador esta na internet.") from ex
    except socket.timeout as ex:
        raise ErroIA("o Google demorou demais para responder. Tente de novo.") from ex
    except json.JSONDecodeError as ex:
        raise ErroIA("o Google respondeu algo que eu nao entendi. Tente de novo.") from ex


def _traduzir(codigo: int, corpo: str) -> str:
    detalhe = ""
    try:
        detalhe = (json.loads(corpo).get("error", {}).get("message") or "").strip()
    except Exception:
        detalhe = ""
    if codigo in (400,) and "API key not valid" in detalhe:
        return ("essa chave nao foi aceita pelo Google. Confira se copiou a chave inteira do "
                "Google AI Studio.")
    if codigo in (401, 403):
        return ("o Google recusou a chave. Confira no Google AI Studio se ela esta ativa e se o "
                "modelo Gemini esta liberado para ela.")
    if codigo == 429:
        return ("voce bateu o limite do plano gratuito do Google por agora. Espere alguns minutos "
                "e continue a conversa, ou use o modo de copiar o prompt para outra IA.")
    if codigo == 404:
        return ("esse modelo nao existe mais ou nao esta liberado para a sua chave. Troque o modelo "
                "nas configuracoes.")
    if codigo >= 500:
        return "o servico do Google falhou agora. Tente de novo em instantes."
    return f"o Google recusou o pedido (codigo {codigo}){': ' + detalhe if detalhe else '.'}"


def _texto_da_resposta(d: dict) -> str:
    cands = d.get("candidates") or []
    if not cands:
        bloqueio = (d.get("promptFeedback") or {}).get("blockReason")
        if bloqueio:
            raise ErroIA("o Google bloqueou essa mensagem pelos filtros dele. Reescreva de outro jeito.")
        raise ItemVazio()
    c = cands[0]
    partes = ((c.get("content") or {}).get("parts") or [])
    texto = "".join(p.get("text", "") for p in partes).strip()
    if not texto:
        motivo = c.get("finishReason") or ""
        if motivo == "MAX_TOKENS":
            raise ErroIA("a resposta passou do tamanho que o plano gratuito deixa. Peca a estrategia "
                         "em partes, ou use o modo de copiar o prompt para outra IA.")
        if motivo in ("SAFETY", "BLOCKLIST", "PROHIBITED_CONTENT"):
            raise ErroIA("o Google bloqueou a resposta pelos filtros dele. Reescreva de outro jeito.")
        raise ItemVazio()
    return texto


class ItemVazio(ErroIA):
    def __init__(self) -> None:
        super().__init__("o Google respondeu em branco. Tente mandar a mensagem de novo.")


def conversar(mensagens: list[dict], chave: str, modelo: str = MODELO_PADRAO,
              sistema: str | None = None) -> Resposta:
    """Manda a conversa e devolve a proxima fala da IA.

    mensagens: [{"papel": "cliente"|"ia", "texto": "..."}], na ordem em que aconteceram.
    """
    chave = (chave or "").strip()
    if not chave:
        raise ErroIA("falta a sua chave do Google. Coloque em Configuracoes, ou use o modo de "
                     "copiar o prompt para outra IA.")
    if not mensagens:
        raise ErroIA("escreva algo para comecar.")
    conteudo = []
    for m in mensagens[-MAX_TURNOS:]:
        papel = "user" if m.get("papel") != "ia" else "model"
        texto = str(m.get("texto") or "")
        if not texto.strip():
            continue
        conteudo.append({"role": papel, "parts": [{"text": texto}]})
    if not conteudo:
        raise ErroIA("escreva algo para comecar.")

    corpo = {
        "systemInstruction": {"parts": [{"text": sistema or prompt_sistema()}]},
        "contents": conteudo,
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 8192},
    }
    url = f"{BASE}/{modelo}:generateContent?key={urllib.parse.quote(chave)}"
    d = _pedir(url, corpo)
    return Resposta(_texto_da_resposta(d), d)


def testar_chave(chave: str, modelo: str = MODELO_PADRAO) -> str:
    """Confere a chave com um pedido minimo. Devolve a resposta da IA ou levanta ErroIA."""
    r = conversar([{"papel": "cliente", "texto": "Responda apenas: ok"}], chave, modelo,
                  sistema="Responda apenas com a palavra ok.")
    return r.texto


def listar_modelos(chave: str) -> list[str]:
    """Os modelos que a chave do cliente pode usar para conversar, do jeito que o Google informa."""
    chave = (chave or "").strip()
    if not chave:
        raise ErroIA("falta a sua chave do Google.")
    d = _pedir(f"{BASE}?key={urllib.parse.quote(chave)}&pageSize=200")
    nomes = []
    for m in d.get("models") or []:
        if "generateContent" not in (m.get("supportedGenerationMethods") or []):
            continue
        nome = str(m.get("name") or "")
        if nome.startswith("models/"):
            nome = nome[len("models/"):]
        if nome:
            nomes.append(nome)
    return sorted(set(nomes))


def escolher_modelo(chave: str) -> str:
    """Pega da conta do cliente o modelo mais leve que serve. Chamado quando ele salva a chave."""
    try:
        nomes = listar_modelos(chave)
    except ErroIA:
        return MODELO_PADRAO
    for pedaco in PREFERENCIA:
        candidatos = [n for n in nomes if pedaco in n and "vision" not in n and "embedding" not in n]
        if candidatos:
            # entre iguais, o nome mais curto costuma ser o apelido estavel (sem data no fim)
            return sorted(candidatos, key=lambda n: (len(n), n))[0]
    return nomes[0] if nomes else MODELO_PADRAO
