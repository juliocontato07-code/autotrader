//+------------------------------------------------------------------+
//|  Ordens.mqh - envio de ordens do AutoTrader.                     |
//|                                                                  |
//|  Escrito com OrderSend direto, sem <Trade/Trade.mqh>, por dois   |
//|  motivos:                                                        |
//|   1. a biblioteca padrao vem com o terminal, nao com o nosso     |
//|      codigo, e a compilacao nao pode depender de arquivo que     |
//|      talvez nao esteja la;                                       |
//|   2. o modo de preenchimento (filling) e a parte que mais recusa |
//|      ordem na pratica, e aqui ele e escolhido lendo o ativo.      |
//|                                                                  |
//|  Regras de filling, da documentacao oficial da MetaQuotes:        |
//|   - Instant e Request: FOK e IOC valem sempre.                    |
//|   - Market: so FOK/IOC, conforme as flags do ativo; RETURN nao.   |
//|   - Exchange: FOK/IOC conforme as flags; RETURN sempre.           |
//|   BOC e passivo (so entra no livro) e nunca serve para entrada.   |
//|   SYMBOL_FILLING_FOK=1, SYMBOL_FILLING_IOC=2, SYMBOL_FILLING_BOC=4|
//+------------------------------------------------------------------+
#property strict

#define AT_MAX_TENTATIVAS 3

class COrdens
{
private:
   ulong              m_magic;
   ulong              m_desvio;
   string             m_ativo;
   ENUM_ORDER_TYPE_FILLING m_filling;
   MqlTradeResult     m_res;

   ENUM_ORDER_TYPE_FILLING EscolherFilling(const string ativo)
   {
      long exec = 0, modos = 0;
      SymbolInfoInteger(ativo, SYMBOL_TRADE_EXEMODE, exec);
      SymbolInfoInteger(ativo, SYMBOL_FILLING_MODE, modos);
      bool fok = (modos & SYMBOL_FILLING_FOK) != 0;
      bool ioc = (modos & SYMBOL_FILLING_IOC) != 0;

      if(exec == SYMBOL_TRADE_EXECUTION_INSTANT || exec == SYMBOL_TRADE_EXECUTION_REQUEST)
         return(ORDER_FILLING_FOK);                 // vale sempre nesses dois modos

      if(fok) return(ORDER_FILLING_FOK);
      if(ioc) return(ORDER_FILLING_IOC);
      if(exec == SYMBOL_TRADE_EXECUTION_EXCHANGE)
         return(ORDER_FILLING_RETURN);              // na bolsa RETURN vale sempre
      return(ORDER_FILLING_FOK);                    // ultimo recurso: deixa o servidor dizer
   }

   // O proximo filling a tentar quando o servidor devolve INVALID_FILL.
   ENUM_ORDER_TYPE_FILLING ProximoFilling(const ENUM_ORDER_TYPE_FILLING atual)
   {
      if(atual == ORDER_FILLING_FOK)    return(ORDER_FILLING_IOC);
      if(atual == ORDER_FILLING_IOC)    return(ORDER_FILLING_RETURN);
      return(ORDER_FILLING_FOK);
   }

   bool Enviar(MqlTradeRequest &req)
   {
      ZeroMemory(m_res);
      for(int t = 0; t < AT_MAX_TENTATIVAS; t++)
      {
         if(req.action == TRADE_ACTION_DEAL)
         {
            req.type_filling = m_filling;
            // preco sempre fresco: requote e price changed sao as recusas mais comuns
            if(req.type == ORDER_TYPE_BUY)
               req.price = SymbolInfoDouble(req.symbol, SYMBOL_ASK);
            else if(req.type == ORDER_TYPE_SELL)
               req.price = SymbolInfoDouble(req.symbol, SYMBOL_BID);
         }
         ZeroMemory(m_res);
         bool enviou = OrderSend(req, m_res);
         if(enviou && (m_res.retcode == TRADE_RETCODE_DONE
                       || m_res.retcode == TRADE_RETCODE_DONE_PARTIAL
                       || m_res.retcode == TRADE_RETCODE_PLACED))
            return(true);

         uint rc = m_res.retcode;
         if(rc == TRADE_RETCODE_INVALID_FILL)
         {
            m_filling = ProximoFilling(m_filling);
            continue;
         }
         if(rc == TRADE_RETCODE_REQUOTE || rc == TRADE_RETCODE_PRICE_CHANGED
            || rc == TRADE_RETCODE_PRICE_OFF || rc == TRADE_RETCODE_TOO_MANY_REQUESTS)
         {
            Sleep(200);
            continue;
         }
         return(false);                              // o resto nao melhora tentando de novo
      }
      return(false);
   }

public:
   COrdens(): m_magic(0), m_desvio(10), m_ativo(""), m_filling(ORDER_FILLING_FOK) { ZeroMemory(m_res); }

   void Configurar(const ulong magic, const int desvio_pontos, const string ativo)
   {
      m_magic  = magic;
      m_desvio = (ulong)MathMax(1, desvio_pontos);
      m_ativo  = (ativo == "" ? _Symbol : ativo);
      m_filling = EscolherFilling(m_ativo);
   }

   ENUM_ORDER_TYPE_FILLING Filling(void) const { return(m_filling); }
   uint   Retcode(void)  const { return(m_res.retcode); }
   ulong  Ticket(void)   const { return(m_res.order); }
   double PrecoFeito(void) const { return(m_res.price); }

   string RetcodeTexto(void) const
   {
      switch(m_res.retcode)
      {
         case 0:                                 return("sem resposta do servidor");
         case TRADE_RETCODE_REQUOTE:              return("preco mudou (requote)");
         case TRADE_RETCODE_REJECT:               return("ordem rejeitada");
         case TRADE_RETCODE_CANCEL:               return("cancelada pelo operador");
         case TRADE_RETCODE_PLACED:               return("ordem colocada");
         case TRADE_RETCODE_DONE:                 return("executada");
         case TRADE_RETCODE_DONE_PARTIAL:         return("executada em parte");
         case TRADE_RETCODE_ERROR:                return("erro no processamento");
         case TRADE_RETCODE_TIMEOUT:              return("tempo esgotado");
         case TRADE_RETCODE_INVALID:              return("pedido invalido");
         case TRADE_RETCODE_INVALID_VOLUME:       return("volume invalido");
         case TRADE_RETCODE_INVALID_PRICE:        return("preco invalido");
         case TRADE_RETCODE_INVALID_STOPS:        return("stop ou alvo invalido (muito perto do preco)");
         case TRADE_RETCODE_TRADE_DISABLED:       return("negociacao desabilitada");
         case TRADE_RETCODE_MARKET_CLOSED:        return("mercado fechado");
         case TRADE_RETCODE_NO_MONEY:             return("saldo insuficiente na conta");
         case TRADE_RETCODE_PRICE_CHANGED:        return("preco mudou");
         case TRADE_RETCODE_PRICE_OFF:            return("sem preco no momento");
         case TRADE_RETCODE_INVALID_EXPIRATION:   return("validade invalida");
         case TRADE_RETCODE_ORDER_CHANGED:        return("a ordem mudou");
         case TRADE_RETCODE_TOO_MANY_REQUESTS:    return("pedidos demais, espere");
         case TRADE_RETCODE_NO_CHANGES:           return("nada para mudar");
         case TRADE_RETCODE_SERVER_DISABLES_AT:   return("a corretora desligou o automatico");
         case TRADE_RETCODE_CLIENT_DISABLES_AT:   return("o Algo Trading esta desligado no MetaTrader");
         case TRADE_RETCODE_LOCKED:               return("pedido travado pelo servidor");
         case TRADE_RETCODE_FROZEN:               return("ordem ou posicao congelada");
         case TRADE_RETCODE_INVALID_FILL:         return("modo de preenchimento nao aceito");
         case TRADE_RETCODE_CONNECTION:           return("sem conexao com o servidor");
         case TRADE_RETCODE_ONLY_REAL:            return("permitido so em conta real");
         case TRADE_RETCODE_LIMIT_ORDERS:         return("limite de ordens da conta");
         case TRADE_RETCODE_LIMIT_VOLUME:         return("limite de volume da conta");
         case TRADE_RETCODE_INVALID_ORDER:        return("ordem invalida");
         case TRADE_RETCODE_POSITION_CLOSED:      return("a posicao ja estava fechada");
         case TRADE_RETCODE_INVALID_CLOSE_VOLUME: return("volume de fechamento invalido");
         case TRADE_RETCODE_CLOSE_ORDER_EXIST:    return("ja existe ordem de fechamento");
         case TRADE_RETCODE_LIMIT_POSITIONS:      return("limite de posicoes da conta");
         case TRADE_RETCODE_REJECT_CANCEL:        return("cancelamento rejeitado");
         case TRADE_RETCODE_LONG_ONLY:            return("o ativo aceita so compra");
         case TRADE_RETCODE_SHORT_ONLY:           return("o ativo aceita so venda");
         case TRADE_RETCODE_CLOSE_ONLY:           return("o ativo aceita so fechamento");
         case TRADE_RETCODE_FIFO_CLOSE:           return("a conta exige fechar na ordem FIFO");
         case TRADE_RETCODE_HEDGE_PROHIBITED:     return("a conta nao aceita posicao contraria");
         default: break;
      }
      return("codigo " + IntegerToString(m_res.retcode));
   }

   bool Abrir(const int lado, const double lote, const double sl, const double tp,
              const string comentario)
   {
      MqlTradeRequest req;
      ZeroMemory(req);
      req.action       = TRADE_ACTION_DEAL;
      req.symbol       = m_ativo;
      req.volume       = lote;
      req.type         = (lado > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);
      req.sl           = sl;
      req.tp           = tp;
      req.deviation    = m_desvio;
      req.magic        = m_magic;
      req.type_time    = ORDER_TIME_GTC;
      req.comment      = comentario;
      return(Enviar(req));
   }

   bool Comprar(const double lote, const double sl, const double tp, const string comentario)
   { return(Abrir(1, lote, sl, tp, comentario)); }

   bool Vender(const double lote, const double sl, const double tp, const string comentario)
   { return(Abrir(-1, lote, sl, tp, comentario)); }

   bool FecharPosicao(const ulong ticket)
   {
      if(!PositionSelectByTicket(ticket))
      {
         ZeroMemory(m_res);
         m_res.retcode = TRADE_RETCODE_POSITION_CLOSED;
         return(false);
      }
      string ativo   = PositionGetString(POSITION_SYMBOL);
      double volume  = PositionGetDouble(POSITION_VOLUME);
      long   tipo    = PositionGetInteger(POSITION_TYPE);

      MqlTradeRequest req;
      ZeroMemory(req);
      req.action    = TRADE_ACTION_DEAL;
      req.position  = ticket;
      req.symbol    = ativo;
      req.volume    = volume;
      req.type      = (tipo == POSITION_TYPE_BUY ? ORDER_TYPE_SELL : ORDER_TYPE_BUY);
      req.deviation = m_desvio;
      req.magic     = m_magic;
      req.type_time = ORDER_TIME_GTC;
      req.comment   = "fechamento AutoTrader";
      return(Enviar(req));
   }

   bool ModificarPosicao(const ulong ticket, const double sl, const double tp)
   {
      if(!PositionSelectByTicket(ticket))
      {
         ZeroMemory(m_res);
         m_res.retcode = TRADE_RETCODE_POSITION_CLOSED;
         return(false);
      }
      MqlTradeRequest req;
      ZeroMemory(req);
      req.action   = TRADE_ACTION_SLTP;
      req.position = ticket;
      req.symbol   = PositionGetString(POSITION_SYMBOL);
      req.sl       = sl;
      req.tp       = tp;
      req.magic    = m_magic;
      return(Enviar(req));
   }
};
