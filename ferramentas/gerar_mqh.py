"""Gera o codigo MQL5 que cria os indicadores, a partir do catalogo.

As 38 chamadas de indicador sao geradas do catalogo (que veio da documentacao oficial) em vez de
escritas a mao: errar a ordem de um parametro passa pelo compilador e quebra o robo do cliente em
silencio.

Saida: mql5/Include/AutoTrader/Indicadores.mqh
Uso:   python ferramentas/gerar_mqh.py
"""
from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CATALOGO = RAIZ / "app" / "autotrader" / "schema" / "indicadores.json"
SAIDA = RAIZ / "mql5" / "Include" / "AutoTrader" / "Indicadores.mqh"

CABECALHO = """//+------------------------------------------------------------------+
//|                                                 Indicadores.mqh   |
//|  GERADO por ferramentas/gerar_mqh.py. NAO EDITAR A MAO.           |
//|                                                                   |
//|  Cria o handle de qualquer um dos @N@ indicadores embutidos do     |
//|  MetaTrader 5 a partir do nome da funcao e dos parametros que      |
//|  vieram no JSON da estrategia.                                     |
//|                                                                   |
//|  Assinaturas e numeracao de linhas vem da documentacao oficial:    |
//|  @FONTE@
//+------------------------------------------------------------------+
#property copyright "AutoTrader"
#property strict

#include <AutoTrader/Json.mqh>

//--- declarado adiante: o MQL5 exige o prototipo antes do uso
bool ATEnumValor(const string tipo, const string nome, int &saida);

//+------------------------------------------------------------------+
//| Leitura exigente de parametro: o app ja validou, entao o que      |
//| falta aqui e erro de verdade e para o robo em vez de assumir      |
//| um valor qualquer.                                                 |
//+------------------------------------------------------------------+
bool ATParamInt(CJson *params, const string nome, int &saida, string &erro)
  {
   if(params == NULL) { erro = "faltam os parametros do indicador"; return false; }
   CJson *n = params.No(nome);
   if(n == NULL || n.tipo != JSON_NUM)
     {
      erro = "parametro '" + nome + "' faltando ou nao numerico";
      return false;
     }
   saida = (int)MathRound(n.num);
   return true;
  }

bool ATParamDouble(CJson *params, const string nome, double &saida, string &erro)
  {
   if(params == NULL) { erro = "faltam os parametros do indicador"; return false; }
   CJson *n = params.No(nome);
   if(n == NULL || n.tipo != JSON_NUM)
     {
      erro = "parametro '" + nome + "' faltando ou nao numerico";
      return false;
     }
   saida = n.num;
   return true;
  }

bool ATParamEnum(CJson *params, const string nome, const string tipo, int &saida, string &erro)
  {
   if(params == NULL) { erro = "faltam os parametros do indicador"; return false; }
   CJson *n = params.No(nome);
   if(n == NULL || n.tipo != JSON_STR)
     {
      erro = "parametro '" + nome + "' faltando ou nao textual";
      return false;
     }
   if(!ATEnumValor(tipo, n.txt, saida))
     {
      erro = "valor '" + n.txt + "' nao vale para " + nome;
      return false;
     }
   return true;
  }
"""


def gerar_enums(enums: dict) -> str:
    linhas = ["//+------------------------------------------------------------------+",
              "//| Nome textual -> valor da enumeracao do MQL5.                      |",
              "//+------------------------------------------------------------------+",
              "bool ATEnumValor(const string tipo, const string nome, int &saida)",
              "  {"]
    for tipo, valores in enums.items():
        linhas.append(f'   if(tipo == "{tipo}")')
        linhas.append("     {")
        for nome, valor in valores.items():
            linhas.append(f'      if(nome == "{nome}") {{ saida = {valor}; return true; }}')
        linhas.append("      return false;")
        linhas.append("     }")
    linhas += ["   return false;", "  }", ""]
    return "\n".join(linhas)


def gerar_fabrica(indicadores: dict, enums: dict) -> str:
    linhas = ["//+------------------------------------------------------------------+",
              "//| Cria o handle do indicador. Devolve INVALID_HANDLE e preenche     |",
              "//| 'erro' quando o nome nao existe ou um parametro esta errado.       |",
              "//+------------------------------------------------------------------+",
              "int ATCriarIndicador(const string funcao, const string simbolo,",
              "                     const ENUM_TIMEFRAMES tf, CJson *params, string &erro)",
              "  {"]
    for fn, spec in sorted(indicadores.items()):
        linhas.append(f'   if(funcao == "{fn}")')
        linhas.append("     {")
        args = []
        for p in spec["parametros"]:
            nome, tipo = p["nome"], p["tipo"]
            if tipo in enums:
                linhas.append(f"      int v_{nome};")
                linhas.append(f'      if(!ATParamEnum(params, "{nome}", "{tipo}", v_{nome}, erro))')
                linhas.append("         return INVALID_HANDLE;")
                args.append(f"({tipo})v_{nome}")
            elif tipo == "int":
                linhas.append(f"      int v_{nome};")
                linhas.append(f'      if(!ATParamInt(params, "{nome}", v_{nome}, erro))')
                linhas.append("         return INVALID_HANDLE;")
                args.append(f"v_{nome}")
            elif tipo == "double":
                linhas.append(f"      double v_{nome};")
                linhas.append(f'      if(!ATParamDouble(params, "{nome}", v_{nome}, erro))')
                linhas.append("         return INVALID_HANDLE;")
                args.append(f"v_{nome}")
            else:
                raise SystemExit(f"{fn}: tipo nao previsto {tipo}")
        chamada = ", ".join(["simbolo", "tf"] + args)
        linhas.append(f"      return {fn}({chamada});")
        linhas.append("     }")
    linhas += ['   erro = "indicador \'" + funcao + "\' nao existe";',
               "   return INVALID_HANDLE;", "  }", ""]
    return "\n".join(linhas)


def gerar_linhas(indicadores: dict) -> str:
    out = ["//+------------------------------------------------------------------+",
           "//| Linhas (buffers) que cada indicador realmente entrega. O iGator   |",
           "//| tem 4 buffers, mas 1 e 3 sao buffers de cor e nao servem de       |",
           "//| valor, por isso so 0 e 2 valem aqui.                              |",
           "//+------------------------------------------------------------------+",
           "bool ATLinhaValida(const string funcao, const int linha)",
           "  {"]
    multi = {fn: [l["indice"] for l in spec["linhas"]]
             for fn, spec in indicadores.items() if [l["indice"] for l in spec["linhas"]] != [0]}
    for fn, idxs in sorted(multi.items()):
        teste = " || ".join(f"linha == {i}" for i in idxs)
        out.append(f'   if(funcao == "{fn}")')
        out.append(f"      return ({teste});")
    out += ["   return (linha == 0);", "  }", ""]

    out += ["//+------------------------------------------------------------------+",
            "//| Nome da linha, para a mensagem de erro sair legivel.              |",
            "//+------------------------------------------------------------------+",
            "string ATNomeLinha(const string funcao, const int linha)",
            "  {"]
    for fn, spec in sorted(indicadores.items()):
        if [l["indice"] for l in spec["linhas"]] == [0]:
            continue
        out.append(f'   if(funcao == "{fn}")')
        out.append("     {")
        for l in spec["linhas"]:
            out.append(f'      if(linha == {l["indice"]}) return "{l["nome"]}";')
        out.append("     }")
    out += ['   return "valor";', "  }", ""]
    return "\n".join(out)


def main() -> None:
    cat = json.loads(CATALOGO.read_text(encoding="utf-8"))
    ind, enums = cat["indicadores"], cat["enums"]
    cabecalho = CABECALHO.replace("@N@", str(len(ind))).replace("@FONTE@", cat["fonte"])
    corpo = [cabecalho,
             gerar_enums(enums), gerar_fabrica(ind, enums), gerar_linhas(ind),
             "//+------------------------------------------------------------------+"]
    texto = "\n".join(corpo) + "\n"
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(texto, encoding="utf-8")
    print(f"{len(ind)} indicadores -> {SAIDA.relative_to(RAIZ)} ({len(texto.splitlines())} linhas)")


if __name__ == "__main__":
    main()
