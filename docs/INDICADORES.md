# Indicadores do executor

Decisao do Julio: todos os indicadores do MetaTrader 5. O executor expoe os 38 indicadores embutidos da
documentacao MQL5, na mesma divisao do terminal. Nome entre parenteses e a funcao MQL5 que o executor chama.

## Tendencia (13)

Adaptive Moving Average (iAMA), Average Directional Movement Index (iADX), ADX de Wilder (iADXWilder),
Bollinger Bands (iBands), Double Exponential Moving Average (iDEMA), Envelopes (iEnvelopes),
Fractal Adaptive Moving Average (iFrAMA), Ichimoku Kinko Hyo (iIchimoku), Moving Average (iMA),
Parabolic SAR (iSAR), Standard Deviation (iStdDev), Triple Exponential Moving Average (iTEMA),
Variable Index Dynamic Average (iVIDyA).

## Osciladores (15)

Average True Range (iATR), Bears Power (iBearsPower), Bulls Power (iBullsPower),
Commodity Channel Index (iCCI), Chaikin Oscillator (iChaikin), DeMarker (iDeMarker), Force Index (iForce),
MACD (iMACD), Momentum (iMomentum), Moving Average of Oscillator / OsMA (iOsMA),
Relative Strength Index (iRSI), Relative Vigor Index (iRVI), Stochastic (iStochastic),
Triple Exponential Average / TRIX (iTriX), Williams Percent Range (iWPR).

## Volumes (4)

Accumulation/Distribution (iAD), Money Flow Index (iMFI), On Balance Volume (iOBV), Volumes (iVolumes).

## Bill Williams (6)

Accelerator Oscillator (iAC), Alligator (iAlligator), Awesome Oscillator (iAO),
Market Facilitation Index (iBWMFI), Fractals (iFractals), Gator Oscillator (iGator).

## Pontos que o schema tem que resolver

- **Varias linhas por indicador.** Boa parte nao devolve um numero so, e a condicao precisa dizer qual linha
  usa: MACD (principal e sinal), Bands (superior, media, inferior), ADX (principal, +DI, -DI),
  Ichimoku (tenkan, kijun, senkou A, senkou B, chikou), Alligator (tres), Gator (duas),
  Stochastic (principal e sinal), RVI (principal e sinal), Envelopes e Fractals (superior e inferior).
- **Volume.** iVolumes, iMFI, iOBV, iAD e iBWMFI usam volume de tick ou volume real. Volume real so existe
  em ativo de bolsa; em forex vem zerado. O schema escolhe qual, e o padrao e volume de tick.
- **Timeframe por indicador.** Cada indicador pode ler um timeframe diferente do grafico, para regra de
  tendencia maior.
- **Vela fechada.** Todo indicador e lido a partir do indice 1, nunca da vela em formacao, para a regra nao
  mudar de opiniao no meio da vela.
- **iCustom fica fora.** A documentacao tambem traz iCustom, para indicador de terceiros. Nao entra: dependeria
  de arquivo que o cliente instala, e nao da para validar nem garantir o que ele faz.

Fonte: https://www.mql5.com/en/docs/indicators e
https://www.mql5.com/en/book/applications/indicators_use/indicators_standard
