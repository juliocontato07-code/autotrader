//+------------------------------------------------------------------+
//|                                                        Ponte.mqh |
//|  Troca de arquivos entre o painel e o executor.                   |
//|                                                                   |
//|  Tudo na pasta comum do MT5 (FILE_COMMON), que e a mesma para     |
//|  todos os terminais da maquina. E isso que deixa o painel         |
//|  acompanhar varias contas, demo e real, ao mesmo tempo.           |
//|                                                                   |
//|    AutoTrader/robos/<id>/estrategia.json   painel grava, EA le    |
//|    AutoTrader/robos/<id>/comando.json      painel grava, EA le    |
//|    AutoTrader/robos/<id>/status.json       EA grava, painel le    |
//|    AutoTrader/pausa.json                   painel grava, EA le    |
//|                                                                   |
//|  O EA nunca apaga estrategia.json: a estrategia e do cliente.     |
//+------------------------------------------------------------------+
#property copyright "AutoTrader"
#property strict

#include <AutoTrader/Json.mqh>

#define AT_PASTA "AutoTrader"

//+------------------------------------------------------------------+
string ATCaminhoRobo(const string robo_id, const string arquivo)
  {
   return AT_PASTA + "\\robos\\" + robo_id + "\\" + arquivo;
  }

//+------------------------------------------------------------------+
//| Le um arquivo de texto da pasta comum. Arquivo que nao existe     |
//| nao e erro: devolve false com texto vazio.                        |
//+------------------------------------------------------------------+
bool ATLerArquivo(const string caminho, string &texto)
  {
   texto = "";
   int h = FileOpen(caminho, FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON | FILE_SHARE_READ
                    | FILE_SHARE_WRITE);
   if(h == INVALID_HANDLE)
      return false;
   while(!FileIsEnding(h))
      texto += FileReadString(h);
   FileClose(h);
   return true;
  }

//+------------------------------------------------------------------+
//| Grava texto na pasta comum. Grava num temporario e renomeia, para |
//| o painel nunca ler um arquivo pela metade.                        |
//+------------------------------------------------------------------+
bool ATGravarArquivo(const string caminho, const string texto)
  {
   string tmp = caminho + ".tmp";
   int h = FileOpen(tmp, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h == INVALID_HANDLE)
      return false;
   FileWriteString(h, texto);
   FileClose(h);
   if(FileIsExist(caminho, FILE_COMMON))
      FileDelete(caminho, FILE_COMMON);
   return FileMove(tmp, FILE_COMMON, caminho, FILE_COMMON);
  }

//+------------------------------------------------------------------+
//| Escape minimo para texto dentro de JSON.                          |
//+------------------------------------------------------------------+
string ATJsonTexto(const string bruto)
  {
   string saida = "";
   int n = StringLen(bruto);
   for(int i = 0; i < n; i++)
     {
      ushort c = StringGetCharacter(bruto, i);
      if(c == '"')
         saida += "\\\"";
      else
         if(c == '\\')
            saida += "\\\\";
         else
            if(c == '\n')
               saida += "\\n";
            else
               if(c == '\r')
                  saida += "\\r";
               else
                  if(c == '\t')
                     saida += "\\t";
                  else
                     if(c < 32 || c > 126)
                        saida += StringFormat("\\u%04x", c);   // deixa o arquivo em ASCII puro
                     else
                        saida += ShortToString(c);
     }
   return saida;
  }

//+------------------------------------------------------------------+
string ATJsonCampo(const string nome, const string valor)
  {
   return "\"" + nome + "\":\"" + ATJsonTexto(valor) + "\"";
  }
string ATJsonCampoNum(const string nome, const double valor, const int digitos = 2)
  {
   return "\"" + nome + "\":" + DoubleToString(valor, digitos);
  }
string ATJsonCampoInt(const string nome, const long valor)
  {
   return "\"" + nome + "\":" + IntegerToString(valor);
  }
string ATJsonCampoBool(const string nome, const bool valor)
  {
   return "\"" + nome + "\":" + (valor ? "true" : "false");
  }

//+------------------------------------------------------------------+
//| Pausa global: durante a instalacao de uma versao nova o painel    |
//| liga a pausa e nenhum robo abre operacao nova. As operacoes       |
//| abertas continuam, protegidas pelo stop que esta no servidor.     |
//+------------------------------------------------------------------+
bool ATPausaGlobal(string &motivo)
  {
   motivo = "";
   string texto;
   if(!ATLerArquivo(AT_PASTA + "\\pausa.json", texto) || StringLen(texto) == 0)
      return false;
   CJsonLeitor leitor;
   CJson *raiz = leitor.Ler(texto);
   if(raiz == NULL)
      return false;                       // arquivo torto nao pausa o robo do cliente
   bool pausado = raiz.Bool("pausar_entradas", false);
   motivo = raiz.Str("motivo", "");
   delete raiz;
   return pausado;
  }
//+------------------------------------------------------------------+
