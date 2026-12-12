"""Gera o catalogo de indicadores a partir das assinaturas oficiais extraidas da documentacao MQL5.

Saida: app/autotrader/schema/indicadores.json, usado por tres lugares:
  - validador do app (confere indicador, parametro e linha do JSON da estrategia);
  - gerador do prompt (a IA precisa saber o que existe e como se chama);
  - gerador do codigo MQL5 (ferramentas/gerar_mqh.py).

Uso: python ferramentas/gerar_catalogo.py
"""
from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "ferramentas" / "dados_mql5"
SAIDA = RAIZ / "app" / "autotrader" / "schema" / "indicadores.json"

# Linhas (buffers) de cada indicador. Numero e constante vem da pagina de constantes de linha e da nota
# "buffer numbers" da pagina de cada funcao. Indicador que nao aparece aqui tem uma linha so (indice 0).
LINHAS = {
    "iADX":        [(0, "MAIN_LINE", "principal"), (1, "PLUSDI_LINE", "+DI"), (2, "MINUSDI_LINE", "-DI")],
    "iADXWilder":  [(0, "MAIN_LINE", "principal"), (1, "PLUSDI_LINE", "+DI"), (2, "MINUSDI_LINE", "-DI")],
    "iAlligator":  [(0, "GATORJAW_LINE", "maxilar"), (1, "GATORTEETH_LINE", "dentes"),
                    (2, "GATORLIPS_LINE", "labios")],
    "iBands":      [(0, "BASE_LINE", "media"), (1, "UPPER_BAND", "banda superior"),
                    (2, "LOWER_BAND", "banda inferior")],
    "iEnvelopes":  [(0, "UPPER_LINE", "superior"), (1, "LOWER_LINE", "inferior")],
    "iFractals":   [(0, "UPPER_LINE", "fractal de cima"), (1, "LOWER_LINE", "fractal de baixo")],
    # iGator tem 4 buffers: 1 e 3 sao buffers de cor e nao servem de valor.
    "iGator":      [(0, "UPPER_HISTOGRAM", "histograma superior"),
                    (2, "LOWER_HISTOGRAM", "histograma inferior")],
    "iIchimoku":   [(0, "TENKANSEN_LINE", "tenkan-sen"), (1, "KIJUNSEN_LINE", "kijun-sen"),
                    (2, "SENKOUSPANA_LINE", "senkou span A"), (3, "SENKOUSPANB_LINE", "senkou span B"),
                    (4, "CHIKOUSPAN_LINE", "chikou span")],
    "iMACD":       [(0, "MAIN_LINE", "principal"), (1, "SIGNAL_LINE", "sinal")],
    "iRVI":        [(0, "MAIN_LINE", "principal"), (1, "SIGNAL_LINE", "sinal")],
    "iStochastic": [(0, "MAIN_LINE", "%K"), (1, "SIGNAL_LINE", "%D")],
}

GRUPO = {
    "tendencia": ["iAMA", "iADX", "iADXWilder", "iBands", "iDEMA", "iEnvelopes", "iFrAMA", "iIchimoku",
                  "iMA", "iSAR", "iStdDev", "iTEMA", "iVIDyA"],
    "osciladores": ["iATR", "iBearsPower", "iBullsPower", "iCCI", "iChaikin", "iDeMarker", "iForce",
                    "iMACD", "iMomentum", "iOsMA", "iRSI", "iRVI", "iStochastic", "iTriX", "iWPR"],
    "volumes": ["iAD", "iMFI", "iOBV", "iVolumes"],
    "bill_williams": ["iAC", "iAlligator", "iAO", "iBWMFI", "iFractals", "iGator"],
}

NOMES = {
    "iAC": "Accelerator Oscillator", "iAD": "Acumulacao/Distribuicao",
    "iADX": "Average Directional Index", "iADXWilder": "ADX de Welles Wilder", "iAlligator": "Alligator",
    "iAMA": "Media Movel Adaptativa", "iAO": "Awesome Oscillator", "iATR": "Average True Range",
    "iBands": "Bandas de Bollinger", "iBearsPower": "Bears Power", "iBullsPower": "Bulls Power",
    "iBWMFI": "Indice de Facilitacao de Mercado", "iCCI": "Commodity Channel Index",
    "iChaikin": "Oscilador de Chaikin", "iDEMA": "Media Movel Exponencial Dupla", "iDeMarker": "DeMarker",
    "iEnvelopes": "Envelopes", "iForce": "Force Index", "iFractals": "Fractais",
    "iFrAMA": "Media Movel Adaptativa Fractal", "iGator": "Gator Oscillator", "iIchimoku": "Ichimoku Kinko Hyo",
    "iMA": "Media Movel", "iMACD": "MACD", "iMFI": "Money Flow Index", "iMomentum": "Momentum",
    "iOBV": "On Balance Volume", "iOsMA": "OsMA (histograma do MACD)", "iRSI": "Indice de Forca Relativa",
    "iRVI": "Relative Vigor Index", "iSAR": "Parabolic SAR", "iStdDev": "Desvio Padrao",
    "iStochastic": "Estocastico", "iTEMA": "Media Movel Exponencial Tripla",
    "iTriX": "TRIX", "iVIDyA": "VIDyA", "iVolumes": "Volumes", "iWPR": "Williams %R",
}

ROTULO = {
    "adx_period": "periodo", "ma_period": "periodo", "mom_period": "periodo", "calc_period": "periodo",
    "ama_period": "periodo", "bands_period": "periodo",
    "fast_ma_period": "periodo rapido", "slow_ma_period": "periodo lento",
    "fast_ema_period": "periodo rapido", "slow_ema_period": "periodo lento",
    "signal_period": "periodo do sinal", "ema_period": "periodo da EMA", "cmo_period": "periodo do CMO",
    "ma_shift": "deslocamento", "ama_shift": "deslocamento", "bands_shift": "deslocamento",
    "ma_method": "metodo de media", "applied_price": "preco aplicado", "applied_volume": "volume aplicado",
    "deviation": "desvio", "step": "passo", "maximum": "maximo",
    "jaw_period": "periodo do maxilar", "jaw_shift": "deslocamento do maxilar",
    "teeth_period": "periodo dos dentes", "teeth_shift": "deslocamento dos dentes",
    "lips_period": "periodo dos labios", "lips_shift": "deslocamento dos labios",
    "tenkan_sen": "tenkan-sen", "kijun_sen": "kijun-sen", "senkou_span_b": "senkou span B",
    "Kperiod": "periodo %K", "Dperiod": "periodo %D", "slowing": "suavizacao",
    "price_field": "calculo do estocastico",
}

# Valores de partida escolhidos por nos, convencionais no mercado. NAO sao "o padrao do MT5": sao sugestao
# para a IA e para a tela nao comecarem vazias. O usuario e a IA mudam a vontade.
SUGERIDO = {
    "iAD": {}, "iAC": {}, "iAO": {}, "iFractals": {},
    "iADX": {"adx_period": 14}, "iADXWilder": {"adx_period": 14}, "iATR": {"ma_period": 14},
    "iBearsPower": {"ma_period": 13}, "iBullsPower": {"ma_period": 13}, "iCCI": {"ma_period": 14},
    "iDeMarker": {"ma_period": 14}, "iForce": {"ma_period": 13}, "iMFI": {"ma_period": 14},
    "iMomentum": {"mom_period": 14}, "iRSI": {"ma_period": 14}, "iRVI": {"ma_period": 10},
    "iTriX": {"ma_period": 14}, "iWPR": {"calc_period": 14},
    "iMA": {"ma_period": 20, "ma_shift": 0}, "iDEMA": {"ma_period": 14, "ma_shift": 0},
    "iTEMA": {"ma_period": 14, "ma_shift": 0}, "iFrAMA": {"ma_period": 14, "ma_shift": 0},
    "iStdDev": {"ma_period": 20, "ma_shift": 0},
    "iBands": {"bands_period": 20, "bands_shift": 0, "deviation": 2.0},
    "iEnvelopes": {"ma_period": 14, "ma_shift": 0, "deviation": 0.1},
    "iAMA": {"ama_period": 9, "fast_ma_period": 2, "slow_ma_period": 30, "ama_shift": 0},
    "iVIDyA": {"cmo_period": 9, "ema_period": 12, "ma_shift": 0},
    "iMACD": {"fast_ema_period": 12, "slow_ema_period": 26, "signal_period": 9},
    "iOsMA": {"fast_ema_period": 12, "slow_ema_period": 26, "signal_period": 9},
    "iChaikin": {"fast_ma_period": 3, "slow_ma_period": 10},
    "iSAR": {"step": 0.02, "maximum": 0.2},
    "iIchimoku": {"tenkan_sen": 9, "kijun_sen": 26, "senkou_span_b": 52},
    "iStochastic": {"Kperiod": 5, "Dperiod": 3, "slowing": 3},
    "iAlligator": {"jaw_period": 13, "jaw_shift": 8, "teeth_period": 8, "teeth_shift": 5,
                   "lips_period": 5, "lips_shift": 3},
    "iGator": {"jaw_period": 13, "jaw_shift": 8, "teeth_period": 8, "teeth_shift": 5,
               "lips_period": 5, "lips_shift": 3},
    "iBWMFI": {}, "iOBV": {}, "iVolumes": {},
}

PADRAO_ENUM = {
    "ENUM_MA_METHOD": "MODE_SMA",
    "ENUM_APPLIED_PRICE": "PRICE_CLOSE",
    "ENUM_APPLIED_VOLUME": "VOLUME_TICK",
    "ENUM_STO_PRICE": "STO_LOWHIGH",
}
PADRAO_ENUM_POR_FUNCAO = {
    "iAlligator": {"ENUM_MA_METHOD": "MODE_SMMA", "ENUM_APPLIED_PRICE": "PRICE_MEDIAN"},
    "iGator": {"ENUM_MA_METHOD": "MODE_SMMA", "ENUM_APPLIED_PRICE": "PRICE_MEDIAN"},
    "iMACD": {"ENUM_APPLIED_PRICE": "PRICE_CLOSE"},
}

ENUMS = {
    "ENUM_MA_METHOD": {"MODE_SMA": 0, "MODE_EMA": 1, "MODE_SMMA": 2, "MODE_LWMA": 3},
    "ENUM_APPLIED_PRICE": {"PRICE_CLOSE": 1, "PRICE_OPEN": 2, "PRICE_HIGH": 3, "PRICE_LOW": 4,
                           "PRICE_MEDIAN": 5, "PRICE_TYPICAL": 6, "PRICE_WEIGHTED": 7},
    "ENUM_APPLIED_VOLUME": {"VOLUME_TICK": 0, "VOLUME_REAL": 1},
    "ENUM_STO_PRICE": {"STO_LOWHIGH": 0, "STO_CLOSECLOSE": 1},
}

TIMEFRAMES = ["M1", "M2", "M3", "M4", "M5", "M6", "M10", "M12", "M15", "M20", "M30",
              "H1", "H2", "H3", "H4", "H6", "H8", "H12", "D1", "W1", "MN1"]


def grupo_de(fn: str) -> str:
    for g, lista in GRUPO.items():
        if fn in lista:
            return g
    raise SystemExit(f"indicador {fn} sem grupo")


def main() -> None:
    assinaturas = json.loads((DADOS / "assinaturas.json").read_text(encoding="utf-8"))
    cat: dict = {}
    for fn, dados in sorted(assinaturas.items()):
        # symbol e period (timeframe) nao entram como parametro da estrategia: o ativo e sempre o do
        # grafico e o timeframe tem campo proprio em cada indicador do JSON.
        params = [p for p in dados["parametros"] if p["nome"] not in ("symbol", "period")]
        falta = [p["nome"] for p in params if p["nome"] not in SUGERIDO.get(fn, {})
                 and p["tipo"] not in ENUMS]
        if falta:
            raise SystemExit(f"{fn}: parametro sem valor sugerido: {falta}")
        campos = []
        for p in params:
            c = {"nome": p["nome"], "tipo": p["tipo"], "rotulo": ROTULO.get(p["nome"], p["nome"])}
            if p["tipo"] in ENUMS:
                esp = PADRAO_ENUM_POR_FUNCAO.get(fn, {})
                c["opcoes"] = list(ENUMS[p["tipo"]])
                c["sugerido"] = esp.get(p["tipo"], PADRAO_ENUM[p["tipo"]])
            else:
                c["sugerido"] = SUGERIDO[fn][p["nome"]]
            campos.append(c)
        linhas = LINHAS.get(fn, [(0, None, "valor")])
        cat[fn] = {
            "nome": NOMES[fn],
            "grupo": grupo_de(fn),
            "slug_doc": dados["slug"],
            "parametros": campos,
            "linhas": [{"indice": i, "constante": c, "nome": n} for i, c, n in linhas],
        }
    saida = {
        "_leiame": ("Catalogo gerado por ferramentas/gerar_catalogo.py a partir das assinaturas oficiais "
                    "em ferramentas/dados_mql5/. Nao editar a mao. 'sugerido' e valor de partida escolhido "
                    "por nos, nao o padrao do MetaTrader 5."),
        "fonte": "https://www.mql5.com/en/docs/indicators",
        "enums": ENUMS,
        "timeframes": TIMEFRAMES,
        "indicadores": cat,
    }
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(cat)} indicadores -> {SAIDA.relative_to(RAIZ)}")
    for g, lista in GRUPO.items():
        print(f"  {g}: {len(lista)}")
    assert sum(len(v) for v in GRUPO.values()) == len(cat) == 38


if __name__ == "__main__":
    main()
