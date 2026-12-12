//+------------------------------------------------------------------+
//|                                                          Json.mqh |
//|  Leitor de JSON para o executor do AutoTrader.                    |
//|                                                                   |
//|  O MQL5 nao tem leitor de JSON, e o executor precisa de um porque |
//|  a estrategia do cliente chega como JSON. E so leitura: nao       |
//|  escreve JSON e nao altera nada.                                  |
//|                                                                   |
//|  O app grava o arquivo em ASCII puro (nao-ASCII vira \uXXXX), por |
//|  isso aqui basta tratar as escapes da forma como elas chegam.     |
//+------------------------------------------------------------------+
#property copyright "AutoTrader"
#property strict

enum ENUM_JSON_TIPO
  {
   JSON_NULO = 0,
   JSON_BOOL = 1,
   JSON_NUM  = 2,
   JSON_STR  = 3,
   JSON_ARR  = 4,
   JSON_OBJ  = 5
  };

//+------------------------------------------------------------------+
//| Um no da arvore JSON. Objeto guarda chaves e filhos na mesma     |
//| ordem; vetor guarda so filhos.                                    |
//+------------------------------------------------------------------+
class CJson
  {
public:
   ENUM_JSON_TIPO    tipo;
   double            num;
   bool              bol;
   string            txt;
   string            chaves[];
   CJson            *filhos[];

                     CJson(void) { tipo = JSON_NULO; num = 0.0; bol = false; txt = ""; }
                    ~CJson(void)
     {
      for(int i = 0; i < ArraySize(filhos); i++)
         if(CheckPointer(filhos[i]) == POINTER_DYNAMIC)
            delete filhos[i];
      ArrayFree(filhos);
      ArrayFree(chaves);
     }

   int               Tamanho(void) const { return ArraySize(filhos); }

   //--- acesso a objeto
   bool              Tem(const string chave) const
     {
      for(int i = 0; i < ArraySize(chaves); i++)
         if(chaves[i] == chave)
            return true;
      return false;
     }
   CJson            *No(const string chave) const
     {
      for(int i = 0; i < ArraySize(chaves); i++)
         if(chaves[i] == chave)
            return filhos[i];
      return NULL;
     }
   //--- acesso a vetor
   CJson            *Item(const int i) const
     {
      if(i < 0 || i >= ArraySize(filhos))
         return NULL;
      return filhos[i];
     }

   //--- leitura com valor de reserva quando a chave nao existe
   double            Num(const string chave, const double reserva = 0.0) const
     {
      CJson *n = No(chave);
      if(n == NULL || n.tipo != JSON_NUM)
         return reserva;
      return n.num;
     }
   int               Int(const string chave, const int reserva = 0) const
     {
      CJson *n = No(chave);
      if(n == NULL || n.tipo != JSON_NUM)
         return reserva;
      return (int)MathRound(n.num);
     }
   long              Long(const string chave, const long reserva = 0) const
     {
      CJson *n = No(chave);
      if(n == NULL || n.tipo != JSON_NUM)
         return reserva;
      return (long)MathRound(n.num);
     }
   string            Str(const string chave, const string reserva = "") const
     {
      CJson *n = No(chave);
      if(n == NULL || n.tipo != JSON_STR)
         return reserva;
      return n.txt;
     }
   bool              Bool(const string chave, const bool reserva = false) const
     {
      CJson *n = No(chave);
      if(n == NULL || n.tipo != JSON_BOOL)
         return reserva;
      return n.bol;
     }
   bool              EhNulo(const string chave) const
     {
      CJson *n = No(chave);
      return (n == NULL || n.tipo == JSON_NULO);
     }
  };

//+------------------------------------------------------------------+
//| Leitor. Uso:                                                      |
//|   CJsonLeitor leitor;                                             |
//|   CJson *raiz = leitor.Ler(texto);                                |
//|   if(raiz == NULL) Print(leitor.Erro());                          |
//|   ... delete raiz;                                                |
//+------------------------------------------------------------------+
class CJsonLeitor
  {
private:
   string            m_src;
   int               m_i;
   int               m_n;
   int               m_prof;
   string            m_erro;

   void              Falha(const string msg)
     {
      if(m_erro == "")
         m_erro = msg + " (posicao " + IntegerToString(m_i) + ")";
     }
   void              PularBranco(void)
     {
      while(m_i < m_n)
        {
         ushort c = StringGetCharacter(m_src, m_i);
         if(c == ' ' || c == '\t' || c == '\n' || c == '\r')
            m_i++;
         else
            break;
        }
     }
   bool              Literal(const string palavra)
     {
      int L = StringLen(palavra);
      if(m_i + L > m_n)
         return false;
      if(StringSubstr(m_src, m_i, L) != palavra)
         return false;
      m_i += L;
      return true;
     }
   bool              Hex4(int &valor)
     {
      valor = 0;
      if(m_i + 4 > m_n)
         return false;
      for(int k = 0; k < 4; k++)
        {
         ushort c = StringGetCharacter(m_src, m_i + k);
         int d;
         if(c >= '0' && c <= '9')
            d = (int)(c - '0');
         else
            if(c >= 'a' && c <= 'f')
               d = 10 + (int)(c - 'a');
            else
               if(c >= 'A' && c <= 'F')
                  d = 10 + (int)(c - 'A');
               else
                  return false;
         valor = valor * 16 + d;
        }
      m_i += 4;
      return true;
     }
   bool              LerTexto(string &destino)
     {
      destino = "";
      if(m_i >= m_n || StringGetCharacter(m_src, m_i) != '"')
        {
         Falha("esperava texto entre aspas");
         return false;
        }
      m_i++;
      while(m_i < m_n)
        {
         ushort c = StringGetCharacter(m_src, m_i);
         m_i++;
         if(c == '"')
            return true;
         if(c == '\\')
           {
            if(m_i >= m_n)
               break;
            ushort e = StringGetCharacter(m_src, m_i);
            m_i++;
            if(e == 'n')
               destino += "\n";
            else
               if(e == 't')
                  destino += "\t";
               else
                  if(e == 'r')
                     destino += "\r";
                  else
                     if(e == 'b' || e == 'f')
                        destino += " ";
                     else
                        if(e == 'u')
                          {
                           int v;
                           if(!Hex4(v))
                             {
                              Falha("escape \\u invalido");
                              return false;
                             }
                           destino += ShortToString((ushort)v);
                          }
                        else
                           destino += ShortToString(e);   // " \ / e qualquer outro
            continue;
           }
         destino += ShortToString(c);
        }
      Falha("texto sem aspas de fechamento");
      return false;
     }
   bool              LerNumero(CJson *no)
     {
      int ini = m_i;
      if(m_i < m_n && (StringGetCharacter(m_src, m_i) == '-' || StringGetCharacter(m_src, m_i) == '+'))
         m_i++;
      bool digito = false;
      while(m_i < m_n)
        {
         ushort c = StringGetCharacter(m_src, m_i);
         if(c >= '0' && c <= '9')
           {
            digito = true;
            m_i++;
            continue;
           }
         if(c == '.' || c == 'e' || c == 'E' || c == '+' || c == '-')
           {
            m_i++;
            continue;
           }
         break;
        }
      if(!digito)
        {
         Falha("numero invalido");
         return false;
        }
      no.tipo = JSON_NUM;
      no.num  = StringToDouble(StringSubstr(m_src, ini, m_i - ini));
      return true;
     }
   CJson            *LerValor(void);

public:
                     CJsonLeitor(void) { m_src = ""; m_i = 0; m_n = 0; m_prof = 0; m_erro = ""; }
   string            Erro(void) const { return m_erro; }

   CJson            *Ler(const string texto)
     {
      m_src  = texto;
      m_i    = 0;
      m_n    = StringLen(texto);
      m_prof = 0;
      m_erro = "";
      PularBranco();
      CJson *raiz = LerValor();
      if(raiz == NULL)
         return NULL;
      PularBranco();
      if(m_i < m_n)
        {
         Falha("sobrou texto depois do fim do JSON");
         delete raiz;
         return NULL;
        }
      return raiz;
     }
  };

//+------------------------------------------------------------------+
CJson *CJsonLeitor::LerValor(void)
  {
   if(m_prof > 32)
     {
      Falha("JSON aninhado demais");
      return NULL;
     }
   PularBranco();
   if(m_i >= m_n)
     {
      Falha("JSON vazio ou cortado");
      return NULL;
     }
   ushort c = StringGetCharacter(m_src, m_i);
   CJson *no = new CJson();
   if(no == NULL)
     {
      Falha("sem memoria");
      return NULL;
     }

   if(c == '{' || c == '[')
     {
      bool objeto = (c == '{');
      ushort fecha = objeto ? '}' : ']';
      m_i++;
      m_prof++;
      no.tipo = objeto ? JSON_OBJ : JSON_ARR;
      PularBranco();
      if(m_i < m_n && StringGetCharacter(m_src, m_i) == fecha)
        {
         m_i++;
         m_prof--;
         return no;
        }
      while(true)
        {
         PularBranco();
         string chave = "";
         if(objeto)
           {
            if(!LerTexto(chave))
              {
               delete no;
               return NULL;
              }
            PularBranco();
            if(m_i >= m_n || StringGetCharacter(m_src, m_i) != ':')
              {
               Falha("esperava : depois da chave");
               delete no;
               return NULL;
              }
            m_i++;
           }
         CJson *filho = LerValor();
         if(filho == NULL)
           {
            delete no;
            return NULL;
           }
         int k = ArraySize(no.filhos);
         if(ArrayResize(no.filhos, k + 1) != k + 1)
           {
            Falha("sem memoria");
            delete filho;
            delete no;
            return NULL;
           }
         no.filhos[k] = filho;
         if(objeto)
           {
            if(ArrayResize(no.chaves, k + 1) != k + 1)
              {
               Falha("sem memoria");
               delete no;
               return NULL;
              }
            no.chaves[k] = chave;
           }
         PularBranco();
         if(m_i >= m_n)
           {
            Falha("JSON cortado antes de fechar");
            delete no;
            return NULL;
           }
         ushort d = StringGetCharacter(m_src, m_i);
         if(d == ',')
           {
            m_i++;
            continue;
           }
         if(d == fecha)
           {
            m_i++;
            m_prof--;
            return no;
           }
         Falha("esperava , ou fechamento");
         delete no;
         return NULL;
        }
     }

   if(c == '"')
     {
      string s;
      if(!LerTexto(s))
        {
         delete no;
         return NULL;
        }
      no.tipo = JSON_STR;
      no.txt  = s;
      return no;
     }
   if(Literal("true"))
     {
      no.tipo = JSON_BOOL;
      no.bol  = true;
      return no;
     }
   if(Literal("false"))
     {
      no.tipo = JSON_BOOL;
      no.bol  = false;
      return no;
     }
   if(Literal("null"))
     {
      no.tipo = JSON_NULO;
      return no;
     }
   if(LerNumero(no))
      return no;
   delete no;
   return NULL;
  }
//+------------------------------------------------------------------+
