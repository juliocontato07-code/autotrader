//+------------------------------------------------------------------+
//|                                                    Estrategia.mqh |
//|  Le a estrategia do cliente (JSON) e decide se ha sinal.          |
//|                                                                   |
//|  Regras que valem sempre, independente do que o JSON pedir:        |
//|   - só vela fechada: o menor deslocamento aceito e 1;              |
//|   - indicador sem dado pronto nao gera sinal e nao gera erro;      |
//|   - nome ou linha de indicador que nao existe para o robo.         |
//+------------------------------------------------------------------+
#property copyright "AutoTrader"
#property strict

#include <AutoTrader/Indicadores.mqh>

//--- resultado de uma leitura: dado pronto, dado ainda nao disponivel, ou erro de verdade
enum ENUM_AT_RES
  {
   AT_OK        = 0,
   AT_SEM_DADOS = 1,
   AT_ERRO      = 2
  };

#define AT_SHIFT_MIN 1       // vela 0 esta em formacao e nunca e lida
#define AT_MAX_IND   16      // indicadores por estrategia
#define AT_MAX_COND  20      // condicoes por bloco

struct ATIndicadorRef
  {
   string            id;
   string            funcao;
   int               handle;
   ENUM_TIMEFRAMES   tf;
  };

//+------------------------------------------------------------------+
class CEstrategia
  {
private:
   CJson            *m_raiz;
   CJsonLeitor       m_leitor;
   ATIndicadorRef    m_inds[AT_MAX_IND];
   int               m_qtd_inds;
   string            m_ativo;
   ENUM_TIMEFRAMES   m_tf;
   string            m_nome;
   string            m_erro;

   int               Indice(const string id) const
     {
      for(int i = 0; i < m_qtd_inds; i++)
         if(m_inds[i].id == id)
            return i;
      return -1;
     }

   ENUM_TIMEFRAMES   TfDeTexto(const string nome, bool &ok) const;
   bool              MontarIndicadores(void);
   ENUM_AT_RES       LerIndicador(const int idx, const int linha, const int shift, double &valor);
   ENUM_AT_RES       LerPreco(const string campo, const int shift, double &valor);
   ENUM_AT_RES       Valor(CJson *operando, const int extra, double &valor);
   ENUM_AT_RES       Condicao(CJson *c, bool &saida);
   ENUM_AT_RES       Grupo(CJson *g, bool &saida);
   CJson            *BlocoEntrada(const int lado) const;
   CJson            *BlocoSaida(const int lado) const;

public:
                     CEstrategia(void) { m_raiz = NULL; m_qtd_inds = 0; m_tf = PERIOD_CURRENT; m_erro = ""; }
                    ~CEstrategia(void) { Liberar(); }

   void              Liberar(void)
     {
      for(int i = 0; i < m_qtd_inds; i++)
         if(m_inds[i].handle != INVALID_HANDLE)
            IndicatorRelease(m_inds[i].handle);
      m_qtd_inds = 0;
      if(CheckPointer(m_raiz) == POINTER_DYNAMIC)
         delete m_raiz;
      m_raiz = NULL;
     }

   bool              Carregar(const string texto);
   string            Erro(void) const { return m_erro; }
   string            Nome(void) const { return m_nome; }
   string            Ativo(void) const { return m_ativo; }
   ENUM_TIMEFRAMES   Timeframe(void) const { return m_tf; }
   CJson            *Raiz(void) const { return m_raiz; }
   int               QtdIndicadores(void) const { return m_qtd_inds; }

   //--- lado: +1 compra, -1 venda
   ENUM_AT_RES       SinalEntrada(const int lado, bool &tem);
   ENUM_AT_RES       SinalSaida(const int lado, bool &tem);
   bool              LadoPermitido(const int lado) const { return BlocoEntrada(lado) != NULL; }

   //--- distancia em preco a partir de um bloco {tipo, valor|indicador+multiplicador}
   ENUM_AT_RES       Distancia(CJson *bloco, const double preco, double &distancia);
  };

//+------------------------------------------------------------------+
ENUM_TIMEFRAMES CEstrategia::TfDeTexto(const string nome, bool &ok) const
  {
   ok = true;
   if(nome == "M1")  return PERIOD_M1;
   if(nome == "M2")  return PERIOD_M2;
   if(nome == "M3")  return PERIOD_M3;
   if(nome == "M4")  return PERIOD_M4;
   if(nome == "M5")  return PERIOD_M5;
   if(nome == "M6")  return PERIOD_M6;
   if(nome == "M10") return PERIOD_M10;
   if(nome == "M12") return PERIOD_M12;
   if(nome == "M15") return PERIOD_M15;
   if(nome == "M20") return PERIOD_M20;
   if(nome == "M30") return PERIOD_M30;
   if(nome == "H1")  return PERIOD_H1;
   if(nome == "H2")  return PERIOD_H2;
   if(nome == "H3")  return PERIOD_H3;
   if(nome == "H4")  return PERIOD_H4;
   if(nome == "H6")  return PERIOD_H6;
   if(nome == "H8")  return PERIOD_H8;
   if(nome == "H12") return PERIOD_H12;
   if(nome == "D1")  return PERIOD_D1;
   if(nome == "W1")  return PERIOD_W1;
   if(nome == "MN1") return PERIOD_MN1;
   ok = false;
   return PERIOD_CURRENT;
  }

//+------------------------------------------------------------------+
bool CEstrategia::Carregar(const string texto)
  {
   Liberar();
   m_erro = "";
   m_raiz = m_leitor.Ler(texto);
   if(m_raiz == NULL)
     {
      m_erro = "estrategia ilegivel: " + m_leitor.Erro();
      return false;
     }
   if(m_raiz.tipo != JSON_OBJ)
     {
      m_erro = "a estrategia precisa ser um objeto JSON";
      Liberar();
      return false;
     }
   if(m_raiz.Int("schema_versao", -1) != 1)
     {
      m_erro = "versao de schema que este executor nao le: " + IntegerToString(m_raiz.Int("schema_versao", -1));
      Liberar();
      return false;
     }
   m_nome  = m_raiz.Str("nome", "sem nome");
   m_ativo = m_raiz.Str("ativo", "");
   if(m_ativo == "")
     {
      m_erro = "a estrategia nao diz o ativo";
      Liberar();
      return false;
     }
   bool ok;
   m_tf = TfDeTexto(m_raiz.Str("timeframe", ""), ok);
   if(!ok)
     {
      m_erro = "timeframe desconhecido: " + m_raiz.Str("timeframe", "");
      Liberar();
      return false;
     }
   if(m_raiz.No("entrada") == NULL)
     {
      m_erro = "a estrategia nao tem bloco de entrada";
      Liberar();
      return false;
     }
   if(!LadoPermitido(1) && !LadoPermitido(-1))
     {
      m_erro = "a estrategia nao tem nem compra nem venda";
      Liberar();
      return false;
     }
   if(m_raiz.No("saida") == NULL
      || m_raiz.No("saida").No("stop") == NULL
      || m_raiz.No("saida").No("alvo") == NULL)
     {
      m_erro = "estrategia sem stop e alvo nao roda";
      Liberar();
      return false;
     }
   if(!MontarIndicadores())
     {
      Liberar();
      return false;
     }
   return true;
  }

//+------------------------------------------------------------------+
bool CEstrategia::MontarIndicadores(void)
  {
   CJson *ind = m_raiz.No("indicadores");
   if(ind == NULL || ind.tipo != JSON_OBJ)
      return true;                        // estrategia so de preco
   int total = ArraySize(ind.chaves);
   if(total > AT_MAX_IND)
     {
      m_erro = "estrategia com " + IntegerToString(total) + " indicadores; o limite e "
               + IntegerToString(AT_MAX_IND);
      return false;
     }
   for(int i = 0; i < total; i++)
     {
      CJson *spec = ind.filhos[i];
      if(spec == NULL || spec.tipo != JSON_OBJ)
        {
         m_erro = "indicador '" + ind.chaves[i] + "' mal formado";
         return false;
        }
      string funcao = spec.Str("funcao", "");
      ENUM_TIMEFRAMES tf = m_tf;
      if(!spec.EhNulo("timeframe"))
        {
         bool ok;
         tf = TfDeTexto(spec.Str("timeframe", ""), ok);
         if(!ok)
           {
            m_erro = "timeframe desconhecido no indicador '" + ind.chaves[i] + "'";
            return false;
           }
        }
      string erro = "";
      int handle = ATCriarIndicador(funcao, m_ativo, tf, spec.No("params"), erro);
      if(handle == INVALID_HANDLE)
        {
         m_erro = "indicador '" + ind.chaves[i] + "': " + (erro == "" ? "o MetaTrader recusou" : erro);
         return false;
        }
      m_inds[m_qtd_inds].id     = ind.chaves[i];
      m_inds[m_qtd_inds].funcao = funcao;
      m_inds[m_qtd_inds].handle = handle;
      m_inds[m_qtd_inds].tf     = tf;
      m_qtd_inds++;
     }
   return true;
  }

//+------------------------------------------------------------------+
ENUM_AT_RES CEstrategia::LerIndicador(const int idx, const int linha, const int shift, double &valor)
  {
   if(idx < 0 || idx >= m_qtd_inds)
     {
      m_erro = "indicador inexistente";
      return AT_ERRO;
     }
   if(!ATLinhaValida(m_inds[idx].funcao, linha))
     {
      m_erro = m_inds[idx].funcao + " nao tem a linha " + IntegerToString(linha);
      return AT_ERRO;
     }
   double buf[];
   int lidos = CopyBuffer(m_inds[idx].handle, linha, shift, 1, buf);
   if(lidos != 1)
      return AT_SEM_DADOS;               // ainda calculando ou sem historico: nao e erro
   if(!MathIsValidNumber(buf[0]))
      return AT_SEM_DADOS;
   valor = buf[0];
   return AT_OK;
  }

//+------------------------------------------------------------------+
ENUM_AT_RES CEstrategia::LerPreco(const string campo, const int shift, double &valor)
  {
   if(Bars(m_ativo, m_tf) <= shift + 1)
      return AT_SEM_DADOS;
   if(campo == "open")
      valor = iOpen(m_ativo, m_tf, shift);
   else
      if(campo == "high")
         valor = iHigh(m_ativo, m_tf, shift);
      else
         if(campo == "low")
            valor = iLow(m_ativo, m_tf, shift);
         else
            if(campo == "close")
               valor = iClose(m_ativo, m_tf, shift);
            else
               if(campo == "medio")
                  valor = (iHigh(m_ativo, m_tf, shift) + iLow(m_ativo, m_tf, shift)) / 2.0;
               else
                  if(campo == "tipico")
                     valor = (iHigh(m_ativo, m_tf, shift) + iLow(m_ativo, m_tf, shift)
                              + iClose(m_ativo, m_tf, shift)) / 3.0;
                  else
                    {
                     m_erro = "campo de preco desconhecido: " + campo;
                     return AT_ERRO;
                    }
   if(valor == 0.0 || !MathIsValidNumber(valor))
      return AT_SEM_DADOS;
   return AT_OK;
  }

//+------------------------------------------------------------------+
//| extra = 0 le a vela da decisao; extra = 1 le a anterior, usada    |
//| pelo cruzamento.                                                   |
//+------------------------------------------------------------------+
ENUM_AT_RES CEstrategia::Valor(CJson *operando, const int extra, double &valor)
  {
   if(operando == NULL || operando.tipo != JSON_OBJ)
     {
      m_erro = "condicao sem valor";
      return AT_ERRO;
     }
   string tipo = operando.Str("tipo", "");
   if(tipo == "numero")
     {
      CJson *n = operando.No("valor");
      if(n == NULL || n.tipo != JSON_NUM)
        {
         m_erro = "numero invalido na condicao";
         return AT_ERRO;
        }
      valor = n.num;
      return AT_OK;
     }
   int shift = operando.Int("shift", AT_SHIFT_MIN);
   if(shift < AT_SHIFT_MIN)
     {
      m_erro = "a regra tentou ler a vela em formacao";
      return AT_ERRO;
     }
   shift += extra;
   if(tipo == "indicador")
      return LerIndicador(Indice(operando.Str("id", "")), operando.Int("linha", 0), shift, valor);
   if(tipo == "preco")
      return LerPreco(operando.Str("campo", ""), shift, valor);
   m_erro = "fonte de valor desconhecida: " + tipo;
   return AT_ERRO;
  }

//+------------------------------------------------------------------+
ENUM_AT_RES CEstrategia::Condicao(CJson *c, bool &saida)
  {
   saida = false;
   if(c == NULL || c.tipo != JSON_OBJ)
     {
      m_erro = "condicao mal formada";
      return AT_ERRO;
     }
   string op = c.Str("operador", "");
   CJson *esq = c.No("esquerda");
   CJson *dir = c.No("direita");

   double e0;
   ENUM_AT_RES r = Valor(esq, 0, e0);
   if(r != AT_OK)
      return r;

   if(op == "sobe" || op == "desce")
     {
      double e1;
      r = Valor(esq, 1, e1);
      if(r != AT_OK)
         return r;
      saida = (op == "sobe") ? (e0 > e1) : (e0 < e1);
      return AT_OK;
     }

   double d0;
   r = Valor(dir, 0, d0);
   if(r != AT_OK)
      return r;

   if(op == "maior")        { saida = (e0 >  d0); return AT_OK; }
   if(op == "menor")        { saida = (e0 <  d0); return AT_OK; }
   if(op == "maior_igual")  { saida = (e0 >= d0); return AT_OK; }
   if(op == "menor_igual")  { saida = (e0 <= d0); return AT_OK; }

   if(op == "cruza_acima" || op == "cruza_abaixo")
     {
      double e1, d1;
      r = Valor(esq, 1, e1);
      if(r != AT_OK)
         return r;
      r = Valor(dir, 1, d1);
      if(r != AT_OK)
         return r;
      if(op == "cruza_acima")
         saida = (e1 <= d1 && e0 > d0);
      else
         saida = (e1 >= d1 && e0 < d0);
      return AT_OK;
     }

   m_erro = "comparacao desconhecida: " + op;
   return AT_ERRO;
  }

//+------------------------------------------------------------------+
ENUM_AT_RES CEstrategia::Grupo(CJson *g, bool &saida)
  {
   saida = false;
   if(g == NULL || g.tipo != JSON_OBJ)
     {
      m_erro = "bloco de condicoes mal formado";
      return AT_ERRO;
     }
   CJson *lista = g.No("condicoes");
   if(lista == NULL || lista.tipo != JSON_ARR || lista.Tamanho() == 0)
     {
      m_erro = "bloco sem condicao";
      return AT_ERRO;
     }
   if(lista.Tamanho() > AT_MAX_COND)
     {
      m_erro = "bloco com condicoes demais";
      return AT_ERRO;
     }
   bool qualquer = (g.Str("juncao", "todas") == "qualquer");
   bool acumulado = !qualquer;            // 'todas' comeca verdadeiro, 'qualquer' comeca falso
   for(int i = 0; i < lista.Tamanho(); i++)
     {
      bool r1;
      ENUM_AT_RES r = Condicao(lista.Item(i), r1);
      if(r != AT_OK)
         return r;                        // sem dado em uma condicao invalida o bloco inteiro
      if(qualquer)
         acumulado = acumulado || r1;
      else
         acumulado = acumulado && r1;
     }
   saida = acumulado;
   return AT_OK;
  }

//+------------------------------------------------------------------+
CJson *CEstrategia::BlocoEntrada(const int lado) const
  {
   if(m_raiz == NULL)
      return NULL;
   CJson *e = m_raiz.No("entrada");
   if(e == NULL)
      return NULL;
   return e.No(lado > 0 ? "compra" : "venda");
  }

//+------------------------------------------------------------------+
CJson *CEstrategia::BlocoSaida(const int lado) const
  {
   if(m_raiz == NULL)
      return NULL;
   CJson *s = m_raiz.No("saida");
   if(s == NULL)
      return NULL;
   CJson *pl = s.No("por_logica");
   if(pl == NULL)
      return NULL;
   return pl.No(lado > 0 ? "compra" : "venda");
  }

//+------------------------------------------------------------------+
ENUM_AT_RES CEstrategia::SinalEntrada(const int lado, bool &tem)
  {
   tem = false;
   CJson *b = BlocoEntrada(lado);
   if(b == NULL)
      return AT_OK;                       // lado nao usado pela estrategia
   return Grupo(b, tem);
  }

//+------------------------------------------------------------------+
ENUM_AT_RES CEstrategia::SinalSaida(const int lado, bool &tem)
  {
   tem = false;
   CJson *b = BlocoSaida(lado);
   if(b == NULL)
      return AT_OK;
   return Grupo(b, tem);
  }

//+------------------------------------------------------------------+
//| bloco: {"tipo":"pontos","valor":N} | {"tipo":"percentual",...}    |
//|        {"tipo":"atr","indicador":"id","multiplicador":M}          |
//+------------------------------------------------------------------+
ENUM_AT_RES CEstrategia::Distancia(CJson *bloco, const double preco, double &distancia)
  {
   distancia = 0.0;
   if(bloco == NULL || bloco.tipo != JSON_OBJ)
     {
      m_erro = "distancia nao informada";
      return AT_ERRO;
     }
   string tipo = bloco.Str("tipo", "");
   if(tipo == "pontos")
     {
      double pontos = bloco.Num("valor", 0.0);
      if(pontos <= 0.0)
        {
         m_erro = "distancia em pontos tem que ser positiva";
         return AT_ERRO;
        }
      distancia = pontos * SymbolInfoDouble(m_ativo, SYMBOL_POINT);
      return AT_OK;
     }
   if(tipo == "percentual")
     {
      double pct = bloco.Num("valor", 0.0);
      if(pct <= 0.0)
        {
         m_erro = "distancia percentual tem que ser positiva";
         return AT_ERRO;
        }
      distancia = preco * pct / 100.0;
      return AT_OK;
     }
   if(tipo == "atr")
     {
      int idx = Indice(bloco.Str("indicador", ""));
      if(idx < 0)
        {
         m_erro = "a distancia aponta um indicador que nao existe";
         return AT_ERRO;
        }
      if(m_inds[idx].funcao != "iATR")
        {
         m_erro = "distancia em ATR aponta " + m_inds[idx].funcao;
         return AT_ERRO;
        }
      double atr;
      ENUM_AT_RES r = LerIndicador(idx, 0, AT_SHIFT_MIN, atr);
      if(r != AT_OK)
         return r;
      double mult = bloco.Num("multiplicador", 0.0);
      if(mult <= 0.0 || atr <= 0.0)
        {
         if(mult <= 0.0)
           {
            m_erro = "multiplicador do ATR tem que ser positivo";
            return AT_ERRO;
           }
         return AT_SEM_DADOS;
        }
      distancia = atr * mult;
      return AT_OK;
     }
   m_erro = "tipo de distancia desconhecido: " + tipo;
   return AT_ERRO;
  }
//+------------------------------------------------------------------+
