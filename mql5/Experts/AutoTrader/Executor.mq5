//+------------------------------------------------------------------+
//|                                                     Executor.mq5 |
//|  Operador oficial do AutoTrader.                                  |
//|                                                                   |
//|  Um unico EA, ja compilado, que executa qualquer estrategia do     |
//|  cliente lendo um JSON. O cliente nunca compila nada, e nenhum     |
//|  codigo gerado por IA roda na conta dele.                          |
//|                                                                   |
//|  O que este EA garante, independente do que o JSON pedir:          |
//|   - toda ordem sai com stop e alvo, enviados junto com a ordem,    |
//|     para ficarem no servidor da corretora;                         |
//|   - so toca posicao do proprio magic e do proprio ativo;           |
//|   - le so vela fechada;                                            |
//|   - com entradas pausadas pelo aplicativo, nao abre nada, e as     |
//|     posicoes abertas seguem protegidas pelo stop no servidor;      |
//|   - atingido o limite de perda, fecha o que esta aberto e desliga. |
//+------------------------------------------------------------------+
#property copyright "AutoTrader"
#property link      ""
#property version   "1.00"
#property description "Operador oficial do AutoTrader. Le a estrategia de um arquivo JSON."
#property strict

#include <AutoTrader/Ordens.mqh>
#include <AutoTrader/Json.mqh>
#include <AutoTrader/Estrategia.mqh>
#include <AutoTrader/Gestao.mqh>
#include <AutoTrader/Ponte.mqh>

#define AT_VERSAO_EXECUTOR "1"

input string InpRoboId      = "";     // Id do robo (o aplicativo preenche)
input int    InpDesvioPts   = 20;     // Desvio maximo aceito no preco, em pontos
input bool   InpVerboso     = false;  // Escrever cada decisao no Diario

//--- estado
COrdens       trade;
CEstrategia   estrategia;
CGestao       gestao;

string        g_robo_id       = "";
long          g_magic         = 0;
double        g_alocado       = 0.0;
bool          g_ligado        = false;
bool          g_fechar_ao_desligar = false;
bool          g_pronto        = false;
string        g_falha         = "";
datetime      g_ultima_vela   = 0;
datetime      g_ultimo_status = 0;
string        g_ultimo_evento = "";
int           g_desligou_por  = -1;

//--- declarada adiante: o MQL5 exige o prototipo antes do uso
void GravarStatus(void);

//+------------------------------------------------------------------+
void Registrar(const string texto)
  {
   g_ultimo_evento = texto;
   Print("[", g_robo_id, "] ", texto);
  }

//+------------------------------------------------------------------+
void RegistrarSeVerboso(const string texto)
  {
   if(InpVerboso)
      Print("[", g_robo_id, "] ", texto);
  }

//+------------------------------------------------------------------+
//| Le o config do robo (magic, valor alocado, ligado/desligado).     |
//+------------------------------------------------------------------+
bool LerConfig(string &erro)
  {
   erro = "";
   string texto;
   if(!ATLerArquivo(ATCaminhoRobo(g_robo_id, "config.json"), texto) || StringLen(texto) == 0)
     {
      erro = "nao achei o config do robo na pasta comum do MetaTrader";
      return false;
     }
   CJsonLeitor leitor;
   CJson *raiz = leitor.Ler(texto);
   if(raiz == NULL)
     {
      erro = "config do robo ilegivel: " + leitor.Erro();
      return false;
     }
   long   magic    = raiz.Long("magic", 0);
   double alocado  = raiz.Num("valor_alocado", 0.0);
   bool   ligado   = raiz.Bool("ligado", false);
   bool   fechar   = raiz.Bool("fechar_ao_desligar", false);
   delete raiz;

   if(magic <= 0)
     {
      erro = "o config do robo nao traz um magic valido";
      return false;
     }
   if(alocado <= 0.0)
     {
      erro = "o config do robo nao traz valor alocado";
      return false;
     }
   g_magic   = magic;
   g_alocado = alocado;
   g_ligado  = ligado;
   g_fechar_ao_desligar = fechar;
   return true;
  }

//+------------------------------------------------------------------+
bool CarregarEstrategia(string &erro)
  {
   erro = "";
   string texto;
   if(!ATLerArquivo(ATCaminhoRobo(g_robo_id, "estrategia.json"), texto) || StringLen(texto) == 0)
     {
      erro = "nao achei a estrategia do robo na pasta comum do MetaTrader";
      return false;
     }
   if(!estrategia.Carregar(texto))
     {
      erro = estrategia.Erro();
      return false;
     }
   if(estrategia.Ativo() != _Symbol)
     {
      erro = "esta estrategia e de " + estrategia.Ativo() + " e o grafico e de " + _Symbol;
      return false;
     }
   if(estrategia.Timeframe() != Period())
     {
      erro = "esta estrategia e de outro tempo grafico; mude o grafico para o tempo da estrategia";
      return false;
     }
   return true;
  }

//+------------------------------------------------------------------+
int OnInit(void)
  {
   g_robo_id = InpRoboId;
   StringTrimLeft(g_robo_id);
   StringTrimRight(g_robo_id);
   if(g_robo_id == "")
     {
      Print("Sem Id do robo. Ligue o robo pelo aplicativo AutoTrader, nao a mao.");
      return(INIT_PARAMETERS_INCORRECT);
     }

   string erro;
   if(!LerConfig(erro))
     {
      g_falha = erro;
      Print("[", g_robo_id, "] ", erro);
      return(INIT_FAILED);
     }
   if(!CarregarEstrategia(erro))
     {
      g_falha = erro;
      Print("[", g_robo_id, "] ", erro);
      return(INIT_FAILED);
     }

   trade.Configurar((ulong)g_magic, InpDesvioPts, _Symbol);

   CJson *raiz = estrategia.Raiz();
   gestao.Configurar(_Symbol, g_magic, g_alocado, raiz.No("gestao"), raiz.No("janela"));
   if(!gestao.Recalcular())
     {
      g_falha = gestao.Erro();
      Print("[", g_robo_id, "] ", g_falha);
      return(INIT_FAILED);
     }

   g_pronto = true;
   g_falha = "";
   g_ultima_vela = iTime(_Symbol, Period(), 0);
   EventSetTimer(2);
   GravarStatus();
   Registrar("executor pronto: " + estrategia.Nome() + " em " + _Symbol
             + ", alocado " + DoubleToString(g_alocado, 2));
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
void OnDeinit(const int motivo)
  {
   EventKillTimer();
   GravarStatus();
   estrategia.Liberar();
  }

//+------------------------------------------------------------------+
void OnTimer(void)
  {
   if(g_robo_id == "")
      return;
   string erro;
   LerConfig(erro);              // pega ligar/desligar e mudanca de valor alocado
   CJson *raiz = estrategia.Raiz();
   if(raiz != NULL)
      gestao.Configurar(_Symbol, g_magic, g_alocado, raiz.No("gestao"), raiz.No("janela"));
   gestao.Recalcular();
   GravarStatus();
  }

//+------------------------------------------------------------------+
//| Normaliza stop e alvo e respeita a distancia minima do ativo.     |
//+------------------------------------------------------------------+
void AjustarStops(const int lado, const double preco, double &sl, double &tp)
  {
   int    digitos = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double ponto   = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   long   nivel   = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   double minimo  = (double)nivel * ponto;
   if(minimo > 0.0)
     {
      if(lado > 0)
        {
         if(preco - sl < minimo)
            sl = preco - minimo;
         if(tp - preco < minimo)
            tp = preco + minimo;
        }
      else
        {
         if(sl - preco < minimo)
            sl = preco + minimo;
         if(preco - tp < minimo)
            tp = preco - minimo;
        }
     }
   sl = NormalizeDouble(sl, digitos);
   tp = NormalizeDouble(tp, digitos);
  }

//+------------------------------------------------------------------+
void FecharPosicoesDoRobo(const string motivo)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0)
         continue;
      if(PositionGetInteger(POSITION_MAGIC) != g_magic)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol)
         continue;
      if(!trade.FecharPosicao(t))
         Registrar("nao consegui fechar " + IntegerToString((long)t) + ": "
                   + IntegerToString(trade.Retcode()) + " "
                   + trade.RetcodeTexto());
      else
         Registrar("fechei " + IntegerToString((long)t) + " (" + motivo + ")");
     }
  }

//+------------------------------------------------------------------+
//| Cuida das posicoes abertas. Roda mesmo com entradas pausadas.     |
//+------------------------------------------------------------------+
void CuidarDasPosicoes(const bool vela_nova)
  {
   CJson *saida = estrategia.Raiz().No("saida");
   if(saida == NULL)
      return;
   CJson *trailing  = saida.No("trailing");
   CJson *breakeven = saida.No("breakeven");
   int    horas_max = saida.Int("tempo_maximo_horas", 0);
   int    digitos   = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);

   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0)
         continue;
      if(PositionGetInteger(POSITION_MAGIC) != g_magic)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol)
         continue;

      bool   compra  = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
      int    lado    = compra ? 1 : -1;
      double abertura = PositionGetDouble(POSITION_PRICE_OPEN);
      double sl      = PositionGetDouble(POSITION_SL);
      double tp      = PositionGetDouble(POSITION_TP);
      double atual   = compra ? SymbolInfoDouble(_Symbol, SYMBOL_BID)
                       : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      datetime desde = (datetime)PositionGetInteger(POSITION_TIME);

      //--- tempo maximo na posicao
      if(horas_max > 0 && TimeCurrent() >= desde + (datetime)(horas_max * 3600))
        {
         if(trade.FecharPosicao(t))
            Registrar("fechei por tempo maximo na posicao");
         continue;
        }

      //--- saida pela logica da estrategia, so em vela nova
      if(vela_nova)
        {
         bool sair = false;
         if(estrategia.SinalSaida(lado, sair) == AT_OK && sair)
           {
            if(trade.FecharPosicao(t))
               Registrar("fechei pela regra de saida da estrategia");
            continue;
           }
        }

      double novo_sl = sl;

      //--- breakeven: depois de X de lucro, stop vai para o preco de entrada
      if(breakeven != NULL && breakeven.Bool("ligado", false))
        {
         double gatilho;
         if(estrategia.Distancia(breakeven.No("apos"), abertura, gatilho) == AT_OK && gatilho > 0.0)
           {
            double lucro = compra ? (atual - abertura) : (abertura - atual);
            if(lucro >= gatilho)
              {
               if(compra && (novo_sl < abertura))
                  novo_sl = abertura;
               if(!compra && (novo_sl > abertura || novo_sl == 0.0))
                  novo_sl = abertura;
              }
           }
        }

      //--- trailing: anda com o preco e nunca afrouxa
      if(trailing != NULL && trailing.Bool("ligado", false))
        {
         double dist;
         if(estrategia.Distancia(trailing.No("distancia"), atual, dist) == AT_OK && dist > 0.0)
           {
            bool pode = true;
            CJson *iniciar = trailing.No("iniciar_em");
            if(iniciar != NULL)
              {
               double minimo_lucro;
               if(estrategia.Distancia(iniciar, abertura, minimo_lucro) == AT_OK && minimo_lucro > 0.0)
                 {
                  double lucro = compra ? (atual - abertura) : (abertura - atual);
                  pode = (lucro >= minimo_lucro);
                 }
              }
            if(pode)
              {
               double alvo_sl = compra ? (atual - dist) : (atual + dist);
               if(compra && alvo_sl > novo_sl)
                  novo_sl = alvo_sl;
               if(!compra && (alvo_sl < novo_sl || novo_sl == 0.0))
                  novo_sl = alvo_sl;
              }
           }
        }

      if(NormalizeDouble(novo_sl, digitos) != NormalizeDouble(sl, digitos))
        {
         double ajustado = novo_sl;
         double tp_ajustado = tp;
         AjustarStops(lado, abertura, ajustado, tp_ajustado);
         //--- nunca afrouxa
         bool melhora = compra ? (sl == 0.0 || ajustado > sl) : (sl == 0.0 || ajustado < sl);
         if(melhora && !trade.ModificarPosicao(t, ajustado, tp))
            RegistrarSeVerboso("nao consegui mover o stop: "
                               + IntegerToString(trade.Retcode()));
        }
     }
  }

//+------------------------------------------------------------------+
void TentarEntrar(void)
  {
   CJson *saida = estrategia.Raiz().No("saida");
   if(saida == NULL)
      return;

   for(int passo = 0; passo < 2; passo++)
     {
      int lado = (passo == 0) ? 1 : -1;
      if(!estrategia.LadoPermitido(lado))
         continue;
      bool tem = false;
      ENUM_AT_RES r = estrategia.SinalEntrada(lado, tem);
      if(r == AT_ERRO)
        {
         g_falha = estrategia.Erro();
         Registrar("parei: " + g_falha);
         g_pronto = false;
         return;
        }
      if(r != AT_OK || !tem)
         continue;

      double preco = (lado > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK)
                     : SymbolInfoDouble(_Symbol, SYMBOL_BID);
      if(preco <= 0.0)
         return;

      double dist_sl, dist_tp;
      if(estrategia.Distancia(saida.No("stop"), preco, dist_sl) != AT_OK)
         return;
      if(estrategia.Distancia(saida.No("alvo"), preco, dist_tp) != AT_OK)
         return;
      if(dist_sl <= 0.0 || dist_tp <= 0.0)
         return;

      double sl = (lado > 0) ? preco - dist_sl : preco + dist_sl;
      double tp = (lado > 0) ? preco + dist_tp : preco - dist_tp;
      AjustarStops(lado, preco, sl, tp);

      // A corretora pode exigir stop mais longe do que o da estrategia. Quando ela afasta o
      // stop, o lote tem que diminuir junto: senao o cliente arrisca mais dinheiro do que
      // definiu, sem ter pedido. Por isso o lote sai da distancia que vai REALMENTE para o
      // servidor, nao da que a estrategia pediu.
      double dist_real = MathAbs(preco - sl);
      if(dist_real <= 0.0)
         return;
      if(dist_real > dist_sl * 1.0001)
         RegistrarSeVerboso("a corretora exige stop mais longe: " + DoubleToString(dist_sl, _Digits)
                            + " virou " + DoubleToString(dist_real, _Digits)
                            + "; o lote foi reduzido para manter o risco");

      double lote = gestao.CalcularLote(dist_real);
      if(lote <= 0.0)
        {
         RegistrarSeVerboso("nao entrei: nem o lote minimo cabe no risco definido");
         return;
        }

      string comentario = StringSubstr("AT " + g_robo_id, 0, 31);
      bool ok = trade.Abrir(lado, lote, sl, tp, comentario);
      if(!ok)
         Registrar("ordem recusada: " + IntegerToString(trade.Retcode()) + " "
                   + trade.RetcodeTexto());
      else
         Registrar((lado > 0 ? "comprei " : "vendi ") + DoubleToString(lote, 2)
                   + " stop " + DoubleToString(sl, _Digits) + " alvo " + DoubleToString(tp, _Digits));
      return;                            // uma entrada por vela
     }
  }

//+------------------------------------------------------------------+
void OnTick(void)
  {
   if(!g_pronto)
      return;

   datetime vela = iTime(_Symbol, Period(), 0);
   bool vela_nova = (vela != g_ultima_vela && vela > 0);
   if(vela_nova)
      g_ultima_vela = vela;

   //--- cuidar do que esta aberto acontece sempre, inclusive pausado ou desligado
   CuidarDasPosicoes(vela_nova);

   if(!gestao.Recalcular())
      return;

   //--- limite de perda: fecha o que esta aberto e desliga de verdade
   ENUM_AT_BLOQUEIO b = gestao.PodeAbrir();
   if(b == AT_BL_DRAWDOWN || b == AT_BL_MORTE)
     {
      if(g_desligou_por != (int)b)
        {
         g_desligou_por = (int)b;
         Registrar(ATTextoBloqueio(b) + ": fechando tudo e desligando");
         FecharPosicoesDoRobo(ATTextoBloqueio(b));
         GravarStatus();
        }
      return;
     }
   if(b == AT_BL_FIM_DE_SEMANA)
     {
      FecharPosicoesDoRobo("fim de semana");
      return;
     }

   if(!g_ligado)
     {
      if(g_fechar_ao_desligar)
         FecharPosicoesDoRobo("robo desligado pelo cliente");
      return;
     }

   string motivo_pausa;
   if(ATPausaGlobal(motivo_pausa))
      return;                            // nao abre nada; o que esta aberto segue com stop no servidor

   if(b != AT_LIBERADO)
      return;
   if(!vela_nova)
      return;                            // decide uma vez por vela fechada

   TentarEntrar();
  }

//+------------------------------------------------------------------+
void GravarStatus(void)
  {
   if(g_robo_id == "")
      return;
   ATContas c = gestao.Contas();
   ENUM_AT_BLOQUEIO b = g_pronto ? gestao.PodeAbrir() : AT_BL_DESLIGADO;
   string pausa_motivo;
   bool pausado = ATPausaGlobal(pausa_motivo);

   string j = "{";
   j += ATJsonCampo("robo_id", g_robo_id) + ",";
   j += ATJsonCampo("versao_executor", AT_VERSAO_EXECUTOR) + ",";
   j += ATJsonCampoInt("magic", g_magic) + ",";
   j += ATJsonCampo("ativo", _Symbol) + ",";
   j += ATJsonCampo("estrategia", estrategia.Nome()) + ",";
   j += ATJsonCampoBool("pronto", g_pronto) + ",";
   j += ATJsonCampoBool("ligado", g_ligado) + ",";
   j += ATJsonCampoBool("entradas_pausadas", pausado) + ",";
   j += ATJsonCampo("bloqueio", ATTextoBloqueio(b)) + ",";
   j += ATJsonCampoNum("valor_alocado", gestao.Alocado()) + ",";
   j += ATJsonCampoNum("saldo", gestao.SaldoRobo()) + ",";
   j += ATJsonCampoNum("patrimonio", gestao.PatrimonioRobo()) + ",";
   j += ATJsonCampoNum("lucro_vida", c.lucro_vida) + ",";
   j += ATJsonCampoNum("lucro_dia", c.lucro_dia) + ",";
   j += ATJsonCampoNum("lucro_aberto", c.lucro_aberto) + ",";
   j += ATJsonCampoInt("posicoes", c.posicoes) + ",";
   j += ATJsonCampoNum("volume_aberto", c.volume_aberto) + ",";
   j += ATJsonCampoInt("trades_dia", c.trades_dia) + ",";
   j += ATJsonCampoInt("perdas_seguidas", c.perdas_seguidas) + ",";
   j += ATJsonCampoInt("conta_login", AccountInfoInteger(ACCOUNT_LOGIN)) + ",";
   j += ATJsonCampo("conta_servidor", AccountInfoString(ACCOUNT_SERVER)) + ",";
   j += ATJsonCampo("conta_moeda", AccountInfoString(ACCOUNT_CURRENCY)) + ",";
   j += ATJsonCampoBool("conta_demo",
                        AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO) + ",";
   j += ATJsonCampoBool("algo_trading_ligado",
                        (bool)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED)
                        && (bool)MQLInfoInteger(MQL_TRADE_ALLOWED)) + ",";
   j += ATJsonCampo("ultimo_evento", g_ultimo_evento) + ",";
   j += ATJsonCampo("falha", g_falha) + ",";
   j += ATJsonCampoInt("atualizado_em", (long)TimeCurrent());
   j += "}";

   ATGravarArquivo(ATCaminhoRobo(g_robo_id, "status.json"), j);
   g_ultimo_status = TimeCurrent();
  }
//+------------------------------------------------------------------+
