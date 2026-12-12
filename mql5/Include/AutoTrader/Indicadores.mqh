//+------------------------------------------------------------------+
//|                                                 Indicadores.mqh   |
//|  GERADO por ferramentas/gerar_mqh.py. NAO EDITAR A MAO.           |
//|                                                                   |
//|  Cria o handle de qualquer um dos 38 indicadores embutidos do     |
//|  MetaTrader 5 a partir do nome da funcao e dos parametros que      |
//|  vieram no JSON da estrategia.                                     |
//|                                                                   |
//|  Assinaturas e numeracao de linhas vem da documentacao oficial:    |
//|  https://www.mql5.com/en/docs/indicators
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

//+------------------------------------------------------------------+
//| Nome textual -> valor da enumeracao do MQL5.                      |
//+------------------------------------------------------------------+
bool ATEnumValor(const string tipo, const string nome, int &saida)
  {
   if(tipo == "ENUM_MA_METHOD")
     {
      if(nome == "MODE_SMA") { saida = 0; return true; }
      if(nome == "MODE_EMA") { saida = 1; return true; }
      if(nome == "MODE_SMMA") { saida = 2; return true; }
      if(nome == "MODE_LWMA") { saida = 3; return true; }
      return false;
     }
   if(tipo == "ENUM_APPLIED_PRICE")
     {
      if(nome == "PRICE_CLOSE") { saida = 1; return true; }
      if(nome == "PRICE_OPEN") { saida = 2; return true; }
      if(nome == "PRICE_HIGH") { saida = 3; return true; }
      if(nome == "PRICE_LOW") { saida = 4; return true; }
      if(nome == "PRICE_MEDIAN") { saida = 5; return true; }
      if(nome == "PRICE_TYPICAL") { saida = 6; return true; }
      if(nome == "PRICE_WEIGHTED") { saida = 7; return true; }
      return false;
     }
   if(tipo == "ENUM_APPLIED_VOLUME")
     {
      if(nome == "VOLUME_TICK") { saida = 0; return true; }
      if(nome == "VOLUME_REAL") { saida = 1; return true; }
      return false;
     }
   if(tipo == "ENUM_STO_PRICE")
     {
      if(nome == "STO_LOWHIGH") { saida = 0; return true; }
      if(nome == "STO_CLOSECLOSE") { saida = 1; return true; }
      return false;
     }
   return false;
  }

//+------------------------------------------------------------------+
//| Cria o handle do indicador. Devolve INVALID_HANDLE e preenche     |
//| 'erro' quando o nome nao existe ou um parametro esta errado.       |
//+------------------------------------------------------------------+
int ATCriarIndicador(const string funcao, const string simbolo,
                     const ENUM_TIMEFRAMES tf, CJson *params, string &erro)
  {
   if(funcao == "iAC")
     {
      return iAC(simbolo, tf);
     }
   if(funcao == "iAD")
     {
      int v_applied_volume;
      if(!ATParamEnum(params, "applied_volume", "ENUM_APPLIED_VOLUME", v_applied_volume, erro))
         return INVALID_HANDLE;
      return iAD(simbolo, tf, (ENUM_APPLIED_VOLUME)v_applied_volume);
     }
   if(funcao == "iADX")
     {
      int v_adx_period;
      if(!ATParamInt(params, "adx_period", v_adx_period, erro))
         return INVALID_HANDLE;
      return iADX(simbolo, tf, v_adx_period);
     }
   if(funcao == "iADXWilder")
     {
      int v_adx_period;
      if(!ATParamInt(params, "adx_period", v_adx_period, erro))
         return INVALID_HANDLE;
      return iADXWilder(simbolo, tf, v_adx_period);
     }
   if(funcao == "iAMA")
     {
      int v_ama_period;
      if(!ATParamInt(params, "ama_period", v_ama_period, erro))
         return INVALID_HANDLE;
      int v_fast_ma_period;
      if(!ATParamInt(params, "fast_ma_period", v_fast_ma_period, erro))
         return INVALID_HANDLE;
      int v_slow_ma_period;
      if(!ATParamInt(params, "slow_ma_period", v_slow_ma_period, erro))
         return INVALID_HANDLE;
      int v_ama_shift;
      if(!ATParamInt(params, "ama_shift", v_ama_shift, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iAMA(simbolo, tf, v_ama_period, v_fast_ma_period, v_slow_ma_period, v_ama_shift, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iAO")
     {
      return iAO(simbolo, tf);
     }
   if(funcao == "iATR")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      return iATR(simbolo, tf, v_ma_period);
     }
   if(funcao == "iAlligator")
     {
      int v_jaw_period;
      if(!ATParamInt(params, "jaw_period", v_jaw_period, erro))
         return INVALID_HANDLE;
      int v_jaw_shift;
      if(!ATParamInt(params, "jaw_shift", v_jaw_shift, erro))
         return INVALID_HANDLE;
      int v_teeth_period;
      if(!ATParamInt(params, "teeth_period", v_teeth_period, erro))
         return INVALID_HANDLE;
      int v_teeth_shift;
      if(!ATParamInt(params, "teeth_shift", v_teeth_shift, erro))
         return INVALID_HANDLE;
      int v_lips_period;
      if(!ATParamInt(params, "lips_period", v_lips_period, erro))
         return INVALID_HANDLE;
      int v_lips_shift;
      if(!ATParamInt(params, "lips_shift", v_lips_shift, erro))
         return INVALID_HANDLE;
      int v_ma_method;
      if(!ATParamEnum(params, "ma_method", "ENUM_MA_METHOD", v_ma_method, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iAlligator(simbolo, tf, v_jaw_period, v_jaw_shift, v_teeth_period, v_teeth_shift, v_lips_period, v_lips_shift, (ENUM_MA_METHOD)v_ma_method, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iBWMFI")
     {
      int v_applied_volume;
      if(!ATParamEnum(params, "applied_volume", "ENUM_APPLIED_VOLUME", v_applied_volume, erro))
         return INVALID_HANDLE;
      return iBWMFI(simbolo, tf, (ENUM_APPLIED_VOLUME)v_applied_volume);
     }
   if(funcao == "iBands")
     {
      int v_bands_period;
      if(!ATParamInt(params, "bands_period", v_bands_period, erro))
         return INVALID_HANDLE;
      int v_bands_shift;
      if(!ATParamInt(params, "bands_shift", v_bands_shift, erro))
         return INVALID_HANDLE;
      double v_deviation;
      if(!ATParamDouble(params, "deviation", v_deviation, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iBands(simbolo, tf, v_bands_period, v_bands_shift, v_deviation, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iBearsPower")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      return iBearsPower(simbolo, tf, v_ma_period);
     }
   if(funcao == "iBullsPower")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      return iBullsPower(simbolo, tf, v_ma_period);
     }
   if(funcao == "iCCI")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iCCI(simbolo, tf, v_ma_period, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iChaikin")
     {
      int v_fast_ma_period;
      if(!ATParamInt(params, "fast_ma_period", v_fast_ma_period, erro))
         return INVALID_HANDLE;
      int v_slow_ma_period;
      if(!ATParamInt(params, "slow_ma_period", v_slow_ma_period, erro))
         return INVALID_HANDLE;
      int v_ma_method;
      if(!ATParamEnum(params, "ma_method", "ENUM_MA_METHOD", v_ma_method, erro))
         return INVALID_HANDLE;
      int v_applied_volume;
      if(!ATParamEnum(params, "applied_volume", "ENUM_APPLIED_VOLUME", v_applied_volume, erro))
         return INVALID_HANDLE;
      return iChaikin(simbolo, tf, v_fast_ma_period, v_slow_ma_period, (ENUM_MA_METHOD)v_ma_method, (ENUM_APPLIED_VOLUME)v_applied_volume);
     }
   if(funcao == "iDEMA")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      int v_ma_shift;
      if(!ATParamInt(params, "ma_shift", v_ma_shift, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iDEMA(simbolo, tf, v_ma_period, v_ma_shift, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iDeMarker")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      return iDeMarker(simbolo, tf, v_ma_period);
     }
   if(funcao == "iEnvelopes")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      int v_ma_shift;
      if(!ATParamInt(params, "ma_shift", v_ma_shift, erro))
         return INVALID_HANDLE;
      int v_ma_method;
      if(!ATParamEnum(params, "ma_method", "ENUM_MA_METHOD", v_ma_method, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      double v_deviation;
      if(!ATParamDouble(params, "deviation", v_deviation, erro))
         return INVALID_HANDLE;
      return iEnvelopes(simbolo, tf, v_ma_period, v_ma_shift, (ENUM_MA_METHOD)v_ma_method, (ENUM_APPLIED_PRICE)v_applied_price, v_deviation);
     }
   if(funcao == "iForce")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      int v_ma_method;
      if(!ATParamEnum(params, "ma_method", "ENUM_MA_METHOD", v_ma_method, erro))
         return INVALID_HANDLE;
      int v_applied_volume;
      if(!ATParamEnum(params, "applied_volume", "ENUM_APPLIED_VOLUME", v_applied_volume, erro))
         return INVALID_HANDLE;
      return iForce(simbolo, tf, v_ma_period, (ENUM_MA_METHOD)v_ma_method, (ENUM_APPLIED_VOLUME)v_applied_volume);
     }
   if(funcao == "iFrAMA")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      int v_ma_shift;
      if(!ATParamInt(params, "ma_shift", v_ma_shift, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iFrAMA(simbolo, tf, v_ma_period, v_ma_shift, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iFractals")
     {
      return iFractals(simbolo, tf);
     }
   if(funcao == "iGator")
     {
      int v_jaw_period;
      if(!ATParamInt(params, "jaw_period", v_jaw_period, erro))
         return INVALID_HANDLE;
      int v_jaw_shift;
      if(!ATParamInt(params, "jaw_shift", v_jaw_shift, erro))
         return INVALID_HANDLE;
      int v_teeth_period;
      if(!ATParamInt(params, "teeth_period", v_teeth_period, erro))
         return INVALID_HANDLE;
      int v_teeth_shift;
      if(!ATParamInt(params, "teeth_shift", v_teeth_shift, erro))
         return INVALID_HANDLE;
      int v_lips_period;
      if(!ATParamInt(params, "lips_period", v_lips_period, erro))
         return INVALID_HANDLE;
      int v_lips_shift;
      if(!ATParamInt(params, "lips_shift", v_lips_shift, erro))
         return INVALID_HANDLE;
      int v_ma_method;
      if(!ATParamEnum(params, "ma_method", "ENUM_MA_METHOD", v_ma_method, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iGator(simbolo, tf, v_jaw_period, v_jaw_shift, v_teeth_period, v_teeth_shift, v_lips_period, v_lips_shift, (ENUM_MA_METHOD)v_ma_method, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iIchimoku")
     {
      int v_tenkan_sen;
      if(!ATParamInt(params, "tenkan_sen", v_tenkan_sen, erro))
         return INVALID_HANDLE;
      int v_kijun_sen;
      if(!ATParamInt(params, "kijun_sen", v_kijun_sen, erro))
         return INVALID_HANDLE;
      int v_senkou_span_b;
      if(!ATParamInt(params, "senkou_span_b", v_senkou_span_b, erro))
         return INVALID_HANDLE;
      return iIchimoku(simbolo, tf, v_tenkan_sen, v_kijun_sen, v_senkou_span_b);
     }
   if(funcao == "iMA")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      int v_ma_shift;
      if(!ATParamInt(params, "ma_shift", v_ma_shift, erro))
         return INVALID_HANDLE;
      int v_ma_method;
      if(!ATParamEnum(params, "ma_method", "ENUM_MA_METHOD", v_ma_method, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iMA(simbolo, tf, v_ma_period, v_ma_shift, (ENUM_MA_METHOD)v_ma_method, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iMACD")
     {
      int v_fast_ema_period;
      if(!ATParamInt(params, "fast_ema_period", v_fast_ema_period, erro))
         return INVALID_HANDLE;
      int v_slow_ema_period;
      if(!ATParamInt(params, "slow_ema_period", v_slow_ema_period, erro))
         return INVALID_HANDLE;
      int v_signal_period;
      if(!ATParamInt(params, "signal_period", v_signal_period, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iMACD(simbolo, tf, v_fast_ema_period, v_slow_ema_period, v_signal_period, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iMFI")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      int v_applied_volume;
      if(!ATParamEnum(params, "applied_volume", "ENUM_APPLIED_VOLUME", v_applied_volume, erro))
         return INVALID_HANDLE;
      return iMFI(simbolo, tf, v_ma_period, (ENUM_APPLIED_VOLUME)v_applied_volume);
     }
   if(funcao == "iMomentum")
     {
      int v_mom_period;
      if(!ATParamInt(params, "mom_period", v_mom_period, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iMomentum(simbolo, tf, v_mom_period, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iOBV")
     {
      int v_applied_volume;
      if(!ATParamEnum(params, "applied_volume", "ENUM_APPLIED_VOLUME", v_applied_volume, erro))
         return INVALID_HANDLE;
      return iOBV(simbolo, tf, (ENUM_APPLIED_VOLUME)v_applied_volume);
     }
   if(funcao == "iOsMA")
     {
      int v_fast_ema_period;
      if(!ATParamInt(params, "fast_ema_period", v_fast_ema_period, erro))
         return INVALID_HANDLE;
      int v_slow_ema_period;
      if(!ATParamInt(params, "slow_ema_period", v_slow_ema_period, erro))
         return INVALID_HANDLE;
      int v_signal_period;
      if(!ATParamInt(params, "signal_period", v_signal_period, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iOsMA(simbolo, tf, v_fast_ema_period, v_slow_ema_period, v_signal_period, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iRSI")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iRSI(simbolo, tf, v_ma_period, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iRVI")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      return iRVI(simbolo, tf, v_ma_period);
     }
   if(funcao == "iSAR")
     {
      double v_step;
      if(!ATParamDouble(params, "step", v_step, erro))
         return INVALID_HANDLE;
      double v_maximum;
      if(!ATParamDouble(params, "maximum", v_maximum, erro))
         return INVALID_HANDLE;
      return iSAR(simbolo, tf, v_step, v_maximum);
     }
   if(funcao == "iStdDev")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      int v_ma_shift;
      if(!ATParamInt(params, "ma_shift", v_ma_shift, erro))
         return INVALID_HANDLE;
      int v_ma_method;
      if(!ATParamEnum(params, "ma_method", "ENUM_MA_METHOD", v_ma_method, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iStdDev(simbolo, tf, v_ma_period, v_ma_shift, (ENUM_MA_METHOD)v_ma_method, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iStochastic")
     {
      int v_Kperiod;
      if(!ATParamInt(params, "Kperiod", v_Kperiod, erro))
         return INVALID_HANDLE;
      int v_Dperiod;
      if(!ATParamInt(params, "Dperiod", v_Dperiod, erro))
         return INVALID_HANDLE;
      int v_slowing;
      if(!ATParamInt(params, "slowing", v_slowing, erro))
         return INVALID_HANDLE;
      int v_ma_method;
      if(!ATParamEnum(params, "ma_method", "ENUM_MA_METHOD", v_ma_method, erro))
         return INVALID_HANDLE;
      int v_price_field;
      if(!ATParamEnum(params, "price_field", "ENUM_STO_PRICE", v_price_field, erro))
         return INVALID_HANDLE;
      return iStochastic(simbolo, tf, v_Kperiod, v_Dperiod, v_slowing, (ENUM_MA_METHOD)v_ma_method, (ENUM_STO_PRICE)v_price_field);
     }
   if(funcao == "iTEMA")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      int v_ma_shift;
      if(!ATParamInt(params, "ma_shift", v_ma_shift, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iTEMA(simbolo, tf, v_ma_period, v_ma_shift, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iTriX")
     {
      int v_ma_period;
      if(!ATParamInt(params, "ma_period", v_ma_period, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iTriX(simbolo, tf, v_ma_period, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iVIDyA")
     {
      int v_cmo_period;
      if(!ATParamInt(params, "cmo_period", v_cmo_period, erro))
         return INVALID_HANDLE;
      int v_ema_period;
      if(!ATParamInt(params, "ema_period", v_ema_period, erro))
         return INVALID_HANDLE;
      int v_ma_shift;
      if(!ATParamInt(params, "ma_shift", v_ma_shift, erro))
         return INVALID_HANDLE;
      int v_applied_price;
      if(!ATParamEnum(params, "applied_price", "ENUM_APPLIED_PRICE", v_applied_price, erro))
         return INVALID_HANDLE;
      return iVIDyA(simbolo, tf, v_cmo_period, v_ema_period, v_ma_shift, (ENUM_APPLIED_PRICE)v_applied_price);
     }
   if(funcao == "iVolumes")
     {
      int v_applied_volume;
      if(!ATParamEnum(params, "applied_volume", "ENUM_APPLIED_VOLUME", v_applied_volume, erro))
         return INVALID_HANDLE;
      return iVolumes(simbolo, tf, (ENUM_APPLIED_VOLUME)v_applied_volume);
     }
   if(funcao == "iWPR")
     {
      int v_calc_period;
      if(!ATParamInt(params, "calc_period", v_calc_period, erro))
         return INVALID_HANDLE;
      return iWPR(simbolo, tf, v_calc_period);
     }
   erro = "indicador '" + funcao + "' nao existe";
   return INVALID_HANDLE;
  }

//+------------------------------------------------------------------+
//| Linhas (buffers) que cada indicador realmente entrega. O iGator   |
//| tem 4 buffers, mas 1 e 3 sao buffers de cor e nao servem de       |
//| valor, por isso so 0 e 2 valem aqui.                              |
//+------------------------------------------------------------------+
bool ATLinhaValida(const string funcao, const int linha)
  {
   if(funcao == "iADX")
      return (linha == 0 || linha == 1 || linha == 2);
   if(funcao == "iADXWilder")
      return (linha == 0 || linha == 1 || linha == 2);
   if(funcao == "iAlligator")
      return (linha == 0 || linha == 1 || linha == 2);
   if(funcao == "iBands")
      return (linha == 0 || linha == 1 || linha == 2);
   if(funcao == "iEnvelopes")
      return (linha == 0 || linha == 1);
   if(funcao == "iFractals")
      return (linha == 0 || linha == 1);
   if(funcao == "iGator")
      return (linha == 0 || linha == 2);
   if(funcao == "iIchimoku")
      return (linha == 0 || linha == 1 || linha == 2 || linha == 3 || linha == 4);
   if(funcao == "iMACD")
      return (linha == 0 || linha == 1);
   if(funcao == "iRVI")
      return (linha == 0 || linha == 1);
   if(funcao == "iStochastic")
      return (linha == 0 || linha == 1);
   return (linha == 0);
  }

//+------------------------------------------------------------------+
//| Nome da linha, para a mensagem de erro sair legivel.              |
//+------------------------------------------------------------------+
string ATNomeLinha(const string funcao, const int linha)
  {
   if(funcao == "iADX")
     {
      if(linha == 0) return "principal";
      if(linha == 1) return "+DI";
      if(linha == 2) return "-DI";
     }
   if(funcao == "iADXWilder")
     {
      if(linha == 0) return "principal";
      if(linha == 1) return "+DI";
      if(linha == 2) return "-DI";
     }
   if(funcao == "iAlligator")
     {
      if(linha == 0) return "maxilar";
      if(linha == 1) return "dentes";
      if(linha == 2) return "labios";
     }
   if(funcao == "iBands")
     {
      if(linha == 0) return "media";
      if(linha == 1) return "banda superior";
      if(linha == 2) return "banda inferior";
     }
   if(funcao == "iEnvelopes")
     {
      if(linha == 0) return "superior";
      if(linha == 1) return "inferior";
     }
   if(funcao == "iFractals")
     {
      if(linha == 0) return "fractal de cima";
      if(linha == 1) return "fractal de baixo";
     }
   if(funcao == "iGator")
     {
      if(linha == 0) return "histograma superior";
      if(linha == 2) return "histograma inferior";
     }
   if(funcao == "iIchimoku")
     {
      if(linha == 0) return "tenkan-sen";
      if(linha == 1) return "kijun-sen";
      if(linha == 2) return "senkou span A";
      if(linha == 3) return "senkou span B";
      if(linha == 4) return "chikou span";
     }
   if(funcao == "iMACD")
     {
      if(linha == 0) return "principal";
      if(linha == 1) return "sinal";
     }
   if(funcao == "iRVI")
     {
      if(linha == 0) return "principal";
      if(linha == 1) return "sinal";
     }
   if(funcao == "iStochastic")
     {
      if(linha == 0) return "%K";
      if(linha == 1) return "%D";
     }
   return "valor";
  }

//+------------------------------------------------------------------+
