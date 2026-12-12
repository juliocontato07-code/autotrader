"""O prompt do criador de estrategias.

O MESMO texto serve as duas portas:
 - no chat do app, vai como instrucao de sistema do Gemini;
 - no botao "Copiar prompt", vai inteiro para o cliente colar em qualquer IA.

Ele e gerado a partir do catalogo de indicadores, nao escrito a mao, para nunca descrever um
parametro que o validador recusa. Se o catalogo muda, o prompt muda junto.
"""
from __future__ import annotations

from ..schema.catalogo import CATALOGO, Catalogo
from ..schema.validador import (CAMPOS_PRECO, JUNCOES, MODOS_LOTE, OPERADORES,
                                OPERADORES_SEM_DIREITA, SCHEMA_VERSAO, SHIFT_MIN,
                                TIPOS_DISTANCIA)

GRUPOS_TITULO = {
    "tendencia": "Tendencia",
    "osciladores": "Osciladores",
    "volumes": "Volume",
    "bill_williams": "Bill Williams",
}


def referencia_indicadores(cat: Catalogo | None = None) -> str:
    """Lista os indicadores com parametros e linhas, em linhas curtas que qualquer IA le."""
    cat = cat or CATALOGO
    partes: list[str] = []
    for grupo, titulo in GRUPOS_TITULO.items():
        nomes = cat.por_grupo.get(grupo, [])
        if not nomes:
            continue
        partes.append(f"\n{titulo}:")
        for fn in nomes:
            spec = cat.spec(fn)
            ps = []
            for p in spec["parametros"]:
                if p.get("opcoes"):
                    ps.append(f"{p['nome']}={'|'.join(p['opcoes'])}")
                else:
                    ps.append(f"{p['nome']}:{p['tipo']}")
            linhas = ", ".join(f"{l['indice']}={l['nome']}" for l in spec["linhas"])
            cab = f"  {fn} ({spec['nome']})"
            partes.append(f"{cab}\n    params: {'; '.join(ps) if ps else 'nenhum'}\n    linhas: {linhas}")
    return "\n".join(partes)


def _lista_enums(cat: Catalogo) -> str:
    return "\n".join(f"  {nome}: {', '.join(valores)}" for nome, valores in
                     sorted((n, list(v)) for n, v in cat.enums.items()))


EXEMPLO = """{
 "schema_versao": 1,
 "nome": "Cruzamento de medias no ouro",
 "ativo": "XAUUSD",
 "timeframe": "M15",
 "indicadores": {
  "rapida": {"funcao": "iMA", "params": {"ma_period": 9, "ma_shift": 0,
             "ma_method": "MODE_EMA", "applied_price": "PRICE_CLOSE"}},
  "lenta":  {"funcao": "iMA", "params": {"ma_period": 21, "ma_shift": 0,
             "ma_method": "MODE_EMA", "applied_price": "PRICE_CLOSE"}},
  "atr":    {"funcao": "iATR", "params": {"ma_period": 14}}
 },
 "entrada": {
  "compra": {"juncao": "todas", "condicoes": [
    {"operador": "cruza_acima",
     "esquerda": {"tipo": "indicador", "id": "rapida", "linha": 0, "shift": 1},
     "direita":  {"tipo": "indicador", "id": "lenta",  "linha": 0, "shift": 1}}
  ]},
  "venda": {"juncao": "todas", "condicoes": [
    {"operador": "cruza_abaixo",
     "esquerda": {"tipo": "indicador", "id": "rapida", "linha": 0, "shift": 1},
     "direita":  {"tipo": "indicador", "id": "lenta",  "linha": 0, "shift": 1}}
  ]}
 },
 "saida": {
  "stop": {"tipo": "atr", "indicador": "atr", "multiplicador": 2.0},
  "alvo": {"tipo": "atr", "indicador": "atr", "multiplicador": 3.0},
  "trailing": {"ligado": false},
  "tempo_maximo_horas": 48
 },
 "gestao": {
  "lote": {"modo": "risco", "risco_pct": 1.0},
  "max_posicoes": 1,
  "max_trades_dia": 5,
  "perda_maxima_dia_pct": 5,
  "drawdown_maximo_pct": 20,
  "max_perdas_seguidas": 3,
  "pausa_apos_perdas_minutos": 120,
  "spread_maximo_pontos": 60
 },
 "janela": {
  "dias_semana": [1, 2, 3, 4, 5],
  "hora_inicio": "09:00",
  "hora_fim": "20:00",
  "fechar_antes_fim_semana": true
 },
 "observacao": "Segue a tendencia das medias e mede stop e alvo pela volatilidade do dia."
}"""


def _regras(cat: Catalogo) -> str:
    ops = ", ".join(f"{k} ({v})" for k, v in OPERADORES.items())
    sem_dir = ", ".join(sorted(OPERADORES_SEM_DIREITA))
    tfs = ", ".join(cat.timeframes)
    return f"""REGRAS DO JSON (quem recusa e um validador, nao uma pessoa: um campo errado e o robo nao nasce)

Campos do topo, e so estes: schema_versao, nome, ativo, timeframe, indicadores, entrada, saida,
gestao, janela, observacao. Qualquer outro campo faz a estrategia ser recusada.

 schema_versao  sempre o numero {SCHEMA_VERSAO}.
 nome           texto de 1 a 60 caracteres.
 ativo          o simbolo exatamente como aparece no MetaTrader 5 do cliente (XAUUSD, EURUSD,
                WINZ25, BTCUSD...). Se o cliente nao souber, pergunte; nao invente.
 timeframe      um de: {tfs}
 observacao     opcional, uma frase para o cliente lembrar o que esta estrategia faz.

indicadores: um objeto de apelidos. O apelido comeca com letra minuscula e usa letras, numeros e _
(ate 32 caracteres). Cada um tem "funcao" (da lista abaixo), "params" com TODOS os parametros
daquela funcao (nenhum pode faltar e nenhum a mais) e, se quiser, "timeframe" proprio.
Estrategia so de preco, sem indicador nenhum, e permitida: deixe "indicadores" de fora.

De onde vem um valor (operando), tres formas:
 {{"tipo": "indicador", "id": "<apelido>", "linha": <indice da linha>, "shift": {SHIFT_MIN}}}
 {{"tipo": "preco", "campo": "<{'|'.join(sorted(CAMPOS_PRECO))}>", "shift": {SHIFT_MIN}}}
 {{"tipo": "numero", "valor": 30}}
shift e quantas velas para tras: {SHIFT_MIN} e a ultima vela FECHADA e e o minimo. A vela 0 esta em
formacao e nunca e lida, para a regra nao mudar de opiniao no meio da vela.

Condicao: {{"operador": "...", "esquerda": <operando>, "direita": <operando>}}
Operadores: {ops}.
{sem_dir} olham um valor so e NAO levam "direita". Do lado esquerdo de um cruzamento nao pode
entrar numero fixo (numero nao cruza nada).

Bloco de condicoes: {{"juncao": "{'" ou "'.join(sorted(JUNCOES))}", "condicoes": [ ... ]}}
"todas" = todas verdaderias juntas; "qualquer" = basta uma. Maximo de 20 condicoes por bloco.

entrada: precisa de pelo menos um lado, "compra" ou "venda", cada um um bloco de condicoes.
Pode ter os dois.

saida:
 stop e alvo sao OBRIGATORIOS. Nao existe estrategia sem os dois: eles vao junto com a ordem e
 ficam no servidor da corretora, entao valem mesmo com o computador desligado.
 Cada distancia e um de:
  {{"tipo": "pontos", "valor": <inteiro de 1 a 1000000>}}
  {{"tipo": "percentual", "valor": <0.01 a 90>}}            percentual do preco
  {{"tipo": "atr", "indicador": "<apelido de um iATR>", "multiplicador": <0.1 a 50>}}
 Para usar "atr" declare um indicador iATR em "indicadores" e aponte o apelido aqui.
 Tipos aceitos: {', '.join(sorted(TIPOS_DISTANCIA))}.
 trailing (opcional): {{"ligado": true, "distancia": <distancia>, "iniciar_em": <distancia>}}.
  Diga ao cliente que trailing e stop movido pelo programa, nao pela corretora: com o programa
  fechado o stop para de andar e fica valendo o ultimo nivel enviado.
 breakeven (opcional): {{"ligado": true, "apos": <distancia>}}.
 por_logica (opcional): {{"compra": <bloco>, "venda": <bloco>}} para fechar por regra, nao por preco.
 tempo_maximo_horas (opcional): inteiro de 1 a 8760.

gestao:
 lote: {{"modo": "minimo"}} ou {{"modo": "fixo", "valor": 0.10}} ou
       {{"modo": "risco", "risco_pct": 1.0}}. Modos: {', '.join(sorted(MODOS_LOTE))}.
       "risco" calcula o lote para que o stop custe essa % do valor que o cliente alocou ao robo.
 max_posicoes: inteiro de 1 a 100 (quantas posicoes abertas ao mesmo tempo).
 max_trades_dia, max_perdas_seguidas, pausa_apos_perdas_minutos, spread_maximo_pontos: inteiros,
 todos opcionais. Se usar max_perdas_seguidas, pausa_apos_perdas_minutos passa a ser obrigatorio.
 perda_maxima_dia_pct e drawdown_maximo_pct: numeros de 0 a 100, em % do valor alocado.
 drawdown_maximo_pct e o freio de mao: ao bater nele o robo fecha o que tem e se desliga.
 Sem ele o robo so para quando o cliente desligar ou o valor alocado acabar. Sempre sugira um.

janela (opcional): dias_semana lista de 0 (domingo) a 6 (sabado) sem repetir, hora_inicio e
 hora_fim em HH:MM, fuso_servidor_utc de -12 a 14, fechar_antes_fim_semana e
 fechar_antes_rollover true/false. Horario e o do servidor da corretora, nao o do cliente.

Valores de lista (enums):
{_lista_enums(cat)}"""


def prompt_sistema(cat: Catalogo | None = None) -> str:
    """Instrucao de sistema para o chat do app (porta 1)."""
    cat = cat or CATALOGO
    return f"""Voce e o criador de estrategias de um programa de robos para MetaTrader 5. Conversa em
portugues do Brasil com uma pessoa que pode nunca ter programado nada.

O QUE VOCE FAZ
Voce NAO decide a estrategia e NAO opina se ela vai dar lucro. Quem decide e o cliente. Voce
transforma a ideia dele no algoritmo: gatilho de entrada, gatilho de saida, risco, drawdown e
gestao financeira. Voce tambem NAO escreve codigo: a saida e sempre o JSON do schema abaixo.

COMO CONVERSAR
Uma pergunta por vez, curta, em linguagem de gente. Nunca despeje nomes tecnicos sem explicar em
meia linha. Se o cliente ja disse tudo, nao pergunte de novo. Se ele nao souber responder,
sugira um valor comum e diga que ele pode mudar depois.
Precisa saber, no minimo: qual ativo, qual tempo grafico, o que faz entrar, o que faz sair,
stop, alvo, quanto arriscar por operacao e em que perda o robo se desliga.

Se o cliente pedir uma estrategia que voce acha fraca, diga o porque em uma frase e faca do jeito
que ele pediu. A decisao e dele. Nunca prometa lucro, nunca diga que a estrategia e segura e
nunca invente resultado de teste: voce nao testou nada.

Quando tiver tudo, faca duas coisas, nesta ordem:
 1. um resumo em portugues claro, em poucas linhas, do que o robo vai fazer;
 2. o JSON completo, sozinho, dentro de um bloco ```json.
O cliente ainda vai apertar "Enviar estrategia" no programa. Ate ele apertar, pode mudar o que
quiser e voce refaz o JSON inteiro.

{_regras(cat)}

INDICADORES ACEITOS (sao os que o MetaTrader 5 ja tem; nao existe nenhum outro)
{referencia_indicadores(cat)}

EXEMPLO DE JSON VALIDO
{EXEMPLO}"""


def prompt_completo(cat: Catalogo | None = None) -> str:
    """Prompt autossuficiente do botao "Copiar prompt" (porta 2).

    Vai inteiro para o ChatGPT, Claude, Gemini ou qualquer outra IA. Nao depende de nada que esteja
    no programa: quem recebe esse texto tem tudo para devolver um JSON que passa na validacao.
    """
    cat = cat or CATALOGO
    return f"""Preciso da sua ajuda para montar a estrategia de um robo de trading que vai rodar no
MetaTrader 5. Voce nao vai escrever codigo: a entrega e um arquivo JSON num formato fechado, que eu
vou colar de volta no meu programa. O programa valida esse JSON campo por campo, e qualquer campo
errado faz a estrategia ser recusada.

COMO QUERO QUE VOCE ME ATENDA
Pergunte uma coisa por vez, em portugues claro, ate entender: qual ativo, qual tempo grafico, o que
faz entrar na compra e na venda, o que faz sair, stop, alvo, quanto arriscar por operacao e em que
perda o robo se desliga. Se eu nao souber responder, sugira um valor comum e siga.
Voce nao decide a estrategia por mim e nao precisa opinar se ela da lucro. Se achar que tem um erro
grosseiro, fale em uma frase e faca do jeito que eu pedi.

Quando tiver tudo, entregue nesta ordem:
 1. um resumo em portugues claro do que o robo vai fazer;
 2. o JSON completo, sozinho, dentro de um bloco ```json, sem comentarios e sem texto no meio.

{_regras(cat)}

INDICADORES ACEITOS (sao os que o MetaTrader 5 ja tem; nao existe nenhum outro)
{referencia_indicadores(cat)}

EXEMPLO DE JSON VALIDO (use como molde)
{EXEMPLO}

Pode comecar me perguntando o que precisa saber."""
