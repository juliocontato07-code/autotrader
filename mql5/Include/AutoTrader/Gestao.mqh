//+------------------------------------------------------------------+
//|                                                       Gestao.mqh |
//|  Gestao de conta e de risco. Vale para todo robo, sempre, e nao   |
//|  depende do que a estrategia pediu.                               |
//|                                                                   |
//|  O robo so conhece o dinheiro dele: saldo e patrimonio saem das    |
//|  operacoes do proprio magic, nao do saldo da conta. Varios robos   |
//|  dividem a mesma conta sem se misturar, e posicao aberta a mao     |
//|  pelo cliente nunca e tocada.                                      |
//|                                                                   |
//|  Estado nao fica em variavel global: e recalculado do historico,   |
//|  porque o EA pode reiniciar a qualquer momento.                    |
//+------------------------------------------------------------------+
#property copyright "AutoTrader"
#property strict

#include <AutoTrader/Json.mqh>

//--- motivos para nao abrir agora
enum ENUM_AT_BLOQUEIO
  {
   AT_LIBERADO = 0,
   AT_BL_DESLIGADO,
   AT_BL_PAUSA_GLOBAL,
   AT_BL_MORTE,
   AT_BL_DRAWDOWN,
   AT_BL_PERDA_DIA,
   AT_BL_TRADES_DIA,
   AT_BL_PERDAS_SEGUIDAS,
   AT_BL_MAX_POSICOES,
   AT_BL_FORA_DA_JANELA,
   AT_BL_SPREAD,
   AT_BL_FIM_DE_SEMANA
  };

//+------------------------------------------------------------------+
string ATTextoBloqueio(const ENUM_AT_BLOQUEIO b)
  {
   switch(b)
     {
      case AT_LIBERADO:            return "liberado";
      case AT_BL_DESLIGADO:        return "robo desligado";
      case AT_BL_PAUSA_GLOBAL:     return "entradas pausadas pelo aplicativo";
      case AT_BL_MORTE:            return "valor alocado esgotado";
      case AT_BL_DRAWDOWN:         return "perda maxima do robo atingida";
      case AT_BL_PERDA_DIA:        return "perda maxima do dia atingida";
      case AT_BL_TRADES_DIA:       return "limite de operacoes do dia atingido";
      case AT_BL_PERDAS_SEGUIDAS:  return "pausa apos perdas seguidas";
      case AT_BL_MAX_POSICOES:     return "limite de posicoes abertas atingido";
      case AT_BL_FORA_DA_JANELA:   return "fora do horario da estrategia";
      case AT_BL_SPREAD:           return "spread acima do limite";
      case AT_BL_FIM_DE_SEMANA:    return "fechando antes do fim de semana";
     }
   return "motivo desconhecido";
  }

//+------------------------------------------------------------------+
struct ATContas
  {
   double            lucro_vida;        // soma de todas as operacoes fechadas do robo
   double            lucro_dia;         // so as fechadas hoje (hora do servidor)
   double            lucro_aberto;      // resultado das posicoes abertas agora
   int               trades_dia;
   int               perdas_seguidas;
   datetime          ultima_perda;
   int               posicoes;
   double            volume_aberto;
  };

//+------------------------------------------------------------------+
class CGestao
  {
private:
   string            m_ativo;
   long              m_magic;
   double            m_alocado;
   CJson            *m_gestao;           // bloco "gestao" da estrategia (nao e dono)
   CJson            *m_janela;           // bloco "janela" (pode ser NULL)
   ATContas          m_c;
   string            m_erro;

   double            ResultadoDoDeal(const ulong ticket) const
     {
      return HistoryDealGetDouble(ticket, DEAL_PROFIT)
             + HistoryDealGetDouble(ticket, DEAL_SWAP)
             + HistoryDealGetDouble(ticket, DEAL_COMMISSION);
     }
   datetime          InicioDoDia(void) const
     {
      MqlDateTime t;
      TimeToStruct(TimeCurrent(), t);
      t.hour = 0;
      t.min  = 0;
      t.sec  = 0;
      return StructToTime(t);
     }

public:
                     CGestao(void) { m_magic = 0; m_alocado = 0.0; m_gestao = NULL; m_janela = NULL; }

   void              Configurar(const string ativo, const long magic, const double alocado,
                                CJson *gestao, CJson *janela)
     {
      m_ativo   = ativo;
      m_magic   = magic;
      m_alocado = alocado;
      m_gestao  = gestao;
      m_janela  = janela;
     }

   ATContas          Contas(void) const { return m_c; }
   string            Erro(void) const { return m_erro; }
   double            SaldoRobo(void)     const { return m_alocado + m_c.lucro_vida; }
   double            PatrimonioRobo(void) const { return SaldoRobo() + m_c.lucro_aberto; }
   double            Alocado(void)       const { return m_alocado; }

   bool              Recalcular(void);
   ENUM_AT_BLOQUEIO  PodeAbrir(void);
   bool              DentroDaJanela(void) const;
   bool              HoraDeFecharPorFimDeSemana(void) const;
   double            CalcularLote(const double distancia_sl);
   double            AjustarLote(const double bruto) const;
  };

//+------------------------------------------------------------------+
//| Recalcula tudo do historico e das posicoes abertas.               |
//+------------------------------------------------------------------+
bool CGestao::Recalcular(void)
  {
   m_c.lucro_vida = 0.0;
   m_c.lucro_dia = 0.0;
   m_c.lucro_aberto = 0.0;
   m_c.trades_dia = 0;
   m_c.perdas_seguidas = 0;
   m_c.ultima_perda = 0;
   m_c.posicoes = 0;
   m_c.volume_aberto = 0.0;
   m_erro = "";

   //--- posicoes abertas do proprio robo
   int total = PositionsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong t = PositionGetTicket(i);
      if(t == 0)
         continue;
      if(PositionGetInteger(POSITION_MAGIC) != m_magic)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != m_ativo)
         continue;
      m_c.posicoes++;
      m_c.volume_aberto += PositionGetDouble(POSITION_VOLUME);
      m_c.lucro_aberto += PositionGetDouble(POSITION_PROFIT)
                          + PositionGetDouble(POSITION_SWAP);
     }

   //--- historico de operacoes fechadas do proprio robo
   if(!HistorySelect(0, TimeCurrent() + 86400))
     {
      m_erro = "nao consegui ler o historico da conta";
      return false;
     }
   datetime inicio_dia = InicioDoDia();
   int deals = HistoryDealsTotal();
   //--- a sequencia de perdas conta de tras para frente, ate achar um ganho
   bool parou_sequencia = false;
   for(int i = deals - 1; i >= 0; i--)
     {
      ulong t = HistoryDealGetTicket(i);
      if(t == 0)
         continue;
      if(HistoryDealGetInteger(t, DEAL_MAGIC) != m_magic)
         continue;
      if(HistoryDealGetString(t, DEAL_SYMBOL) != m_ativo)
         continue;
      long entrada = HistoryDealGetInteger(t, DEAL_ENTRY);
      if(entrada != DEAL_ENTRY_OUT && entrada != DEAL_ENTRY_OUT_BY)
         continue;
      double r = ResultadoDoDeal(t);
      datetime quando = (datetime)HistoryDealGetInteger(t, DEAL_TIME);
      m_c.lucro_vida += r;
      if(quando >= inicio_dia)
        {
         m_c.lucro_dia += r;
         m_c.trades_dia++;
        }
      if(!parou_sequencia)
        {
         if(r < 0.0)
           {
            m_c.perdas_seguidas++;
            if(m_c.ultima_perda == 0)
               m_c.ultima_perda = quando;
           }
         else
            parou_sequencia = true;
        }
     }
   return true;
  }

//+------------------------------------------------------------------+
bool CGestao::DentroDaJanela(void) const
  {
   if(m_janela == NULL)
      return true;
   MqlDateTime agora;
   TimeToStruct(TimeCurrent(), agora);

   CJson *dias = m_janela.No("dias_semana");
   if(dias != NULL && dias.tipo == JSON_ARR && dias.Tamanho() > 0)
     {
      bool achou = false;
      for(int i = 0; i < dias.Tamanho(); i++)
        {
         CJson *d = dias.Item(i);
         if(d != NULL && d.tipo == JSON_NUM && (int)MathRound(d.num) == agora.day_of_week)
           {
            achou = true;
            break;
           }
        }
      if(!achou)
         return false;
     }

   string ini = m_janela.Str("hora_inicio", "");
   string fim = m_janela.Str("hora_fim", "");
   if(ini == "" && fim == "")
      return true;
   int minutos = agora.hour * 60 + agora.min;
   int m_ini = 0;
   int m_fim = 24 * 60 - 1;
   if(ini != "")
      m_ini = (int)StringToInteger(StringSubstr(ini, 0, 2)) * 60 + (int)StringToInteger(StringSubstr(ini, 3, 2));
   if(fim != "")
      m_fim = (int)StringToInteger(StringSubstr(fim, 0, 2)) * 60 + (int)StringToInteger(StringSubstr(fim, 3, 2));
   if(m_ini <= m_fim)
      return (minutos >= m_ini && minutos <= m_fim);
   return (minutos >= m_ini || minutos <= m_fim);     // janela que atravessa a meia-noite
  }

//+------------------------------------------------------------------+
//| Sexta, perto do fechamento: fecha e nao abre mais. So quando a    |
//| estrategia pediu.                                                  |
//+------------------------------------------------------------------+
bool CGestao::HoraDeFecharPorFimDeSemana(void) const
  {
   if(m_janela == NULL || !m_janela.Bool("fechar_antes_fim_semana", false))
      return false;
   MqlDateTime agora;
   TimeToStruct(TimeCurrent(), agora);
   if(agora.day_of_week != 5)
      return false;
   return (agora.hour >= 20);
  }

//+------------------------------------------------------------------+
ENUM_AT_BLOQUEIO CGestao::PodeAbrir(void)
  {
   if(PatrimonioRobo() <= 0.0)
      return AT_BL_MORTE;

   if(m_gestao != NULL)
     {
      double dd = m_gestao.Num("drawdown_maximo_pct", 0.0);
      if(dd > 0.0 && PatrimonioRobo() <= m_alocado * (1.0 - dd / 100.0))
         return AT_BL_DRAWDOWN;

      double pd = m_gestao.Num("perda_maxima_dia_pct", 0.0);
      if(pd > 0.0 && m_c.lucro_dia <= -(m_alocado * pd / 100.0))
         return AT_BL_PERDA_DIA;

      int max_dia = m_gestao.Int("max_trades_dia", 0);
      if(max_dia > 0 && m_c.trades_dia >= max_dia)
         return AT_BL_TRADES_DIA;

      int max_perdas = m_gestao.Int("max_perdas_seguidas", 0);
      int pausa_min  = m_gestao.Int("pausa_apos_perdas_minutos", 0);
      if(max_perdas > 0 && m_c.perdas_seguidas >= max_perdas && pausa_min > 0
         && m_c.ultima_perda > 0
         && TimeCurrent() < m_c.ultima_perda + (datetime)(pausa_min * 60))
         return AT_BL_PERDAS_SEGUIDAS;

      int max_pos = m_gestao.Int("max_posicoes", 1);
      if(max_pos < 1)
         max_pos = 1;
      if(m_c.posicoes >= max_pos)
         return AT_BL_MAX_POSICOES;

      int spread_max = m_gestao.Int("spread_maximo_pontos", 0);
      if(spread_max > 0)
        {
         long spread = SymbolInfoInteger(m_ativo, SYMBOL_SPREAD);
         if(spread > (long)spread_max)
            return AT_BL_SPREAD;
        }
     }
   else
      if(m_c.posicoes >= 1)
         return AT_BL_MAX_POSICOES;

   if(HoraDeFecharPorFimDeSemana())
      return AT_BL_FIM_DE_SEMANA;
   if(!DentroDaJanela())
      return AT_BL_FORA_DA_JANELA;
   return AT_LIBERADO;
  }

//+------------------------------------------------------------------+
double CGestao::AjustarLote(const double bruto) const
  {
   double minimo = SymbolInfoDouble(m_ativo, SYMBOL_VOLUME_MIN);
   double maximo = SymbolInfoDouble(m_ativo, SYMBOL_VOLUME_MAX);
   double passo  = SymbolInfoDouble(m_ativo, SYMBOL_VOLUME_STEP);
   if(passo <= 0.0)
      passo = minimo > 0.0 ? minimo : 0.01;
   double lote = MathFloor(bruto / passo + 1e-9) * passo;
   if(lote > maximo)
      lote = maximo;
   if(lote < minimo)
      return 0.0;                         // nem o lote minimo cabe
   //--- arredonda na casa do passo para o servidor nao recusar por volume invalido
   int digitos = 0;
   double p = passo;
   while(p < 1.0 && digitos < 8)
     {
      p *= 10.0;
      digitos++;
     }
   return NormalizeDouble(lote, digitos);
  }

//+------------------------------------------------------------------+
//| minimo: lote minimo do ativo                                       |
//| fixo:   o lote que o cliente escolheu                              |
//| risco:  % do valor alocado por operacao, a partir da distancia     |
//|         ate o stop. Se nem o minimo couber no risco, nao entra.    |
//+------------------------------------------------------------------+
double CGestao::CalcularLote(const double distancia_sl)
  {
   double minimo = SymbolInfoDouble(m_ativo, SYMBOL_VOLUME_MIN);
   CJson *lote_cfg = (m_gestao == NULL) ? NULL : m_gestao.No("lote");
   string modo = (lote_cfg == NULL) ? "minimo" : lote_cfg.Str("modo", "minimo");

   if(modo == "fixo")
     {
      double v = lote_cfg.Num("valor", minimo);
      return AjustarLote(v < minimo ? minimo : v);
     }

   if(modo == "risco")
     {
      double pct = lote_cfg.Num("risco_pct", 0.0);
      if(pct <= 0.0 || distancia_sl <= 0.0)
         return 0.0;
      double tick_valor = SymbolInfoDouble(m_ativo, SYMBOL_TRADE_TICK_VALUE);
      double tick_tam   = SymbolInfoDouble(m_ativo, SYMBOL_TRADE_TICK_SIZE);
      if(tick_valor <= 0.0 || tick_tam <= 0.0)
        {
         m_erro = "o ativo nao informa valor do tick; nao da para calcular lote por risco";
         return 0.0;
        }
      double perda_por_lote = (distancia_sl / tick_tam) * tick_valor;
      if(perda_por_lote <= 0.0)
         return 0.0;
      double risco = SaldoRobo() * pct / 100.0;
      if(risco <= 0.0)
         return 0.0;
      return AjustarLote(risco / perda_por_lote);
     }

   return AjustarLote(minimo);
  }
//+------------------------------------------------------------------+
