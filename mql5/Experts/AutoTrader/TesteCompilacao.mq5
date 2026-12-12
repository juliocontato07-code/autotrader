//+------------------------------------------------------------------+
//|                                            TesteCompilacao.mq5    |
//|  Canario de compilacao. Nao opera, nao envia ordem.               |
//|  Existe so para o MetaEditor conferir a sintaxe dos modulos do    |
//|  executor no CI, ja que nao existe MetaEditor em Linux.           |
//+------------------------------------------------------------------+
#property copyright "AutoTrader"
#property version   "1.00"
#property description "Canario de compilacao. Nao opera."
#property strict

#include <AutoTrader/Json.mqh>
#include <AutoTrader/Estrategia.mqh>
#include <AutoTrader/Gestao.mqh>
#include <AutoTrader/Ponte.mqh>
#include <AutoTrader/Ordens.mqh>

//+------------------------------------------------------------------+
int OnInit(void)
  {
   string amostra =
      "{\"schema_versao\":1,\"nome\":\"teste\",\"ativo\":\"EURUSD\",\"timeframe\":\"H1\","
      "\"indicadores\":{\"rapida\":{\"funcao\":\"iMA\",\"params\":{\"ma_period\":9,\"ma_shift\":0}}},"
      "\"entrada\":{\"compra\":{\"juncao\":\"todas\",\"condicoes\":["
      "{\"esquerda\":{\"tipo\":\"indicador\",\"id\":\"rapida\",\"linha\":0,\"shift\":1},"
      "\"operador\":\"cruza_acima\",\"direita\":{\"tipo\":\"numero\",\"valor\":-1.5e2}}]}},"
      "\"ligado\":true,\"nada\":null,\"vetor\":[1,2,3]}";

   CJsonLeitor leitor;
   CJson *raiz = leitor.Ler(amostra);
   if(raiz == NULL)
     {
      Print("falhou ao ler o JSON: ", leitor.Erro());
      return(INIT_FAILED);
     }

   int falhas = 0;
   if(raiz.tipo != JSON_OBJ)                       { Print("raiz nao e objeto"); falhas++; }
   if(raiz.Int("schema_versao") != 1)              { Print("schema_versao"); falhas++; }
   if(raiz.Str("nome") != "teste")                 { Print("nome"); falhas++; }
   if(!raiz.Bool("ligado"))                        { Print("ligado"); falhas++; }
   if(!raiz.EhNulo("nada"))                        { Print("nada"); falhas++; }
   if(!raiz.EhNulo("inexistente"))                 { Print("inexistente"); falhas++; }

   CJson *vetor = raiz.No("vetor");
   if(vetor == NULL || vetor.tipo != JSON_ARR || vetor.Tamanho() != 3)
     { Print("vetor"); falhas++; }
   else
     {
      CJson *item = vetor.Item(2);
      if(item == NULL || (int)MathRound(item.num) != 3) { Print("vetor[2]"); falhas++; }
     }

   CJson *ind = raiz.No("indicadores");
   if(ind == NULL || !ind.Tem("rapida"))           { Print("indicadores"); falhas++; }
   else
     {
      CJson *rapida = ind.No("rapida");
      if(rapida == NULL || rapida.Str("funcao") != "iMA") { Print("funcao"); falhas++; }
      else
        {
         CJson *params = rapida.No("params");
         if(params == NULL || params.Int("ma_period") != 9) { Print("ma_period"); falhas++; }
        }
     }

   CJson *cond = raiz.No("entrada");
   if(cond != NULL)
      cond = cond.No("compra");
   if(cond != NULL)
      cond = cond.No("condicoes");
   if(cond == NULL || cond.Tamanho() != 1)         { Print("condicoes"); falhas++; }
   else
     {
      CJson *c0 = cond.Item(0);
      if(c0 == NULL || c0.Str("operador") != "cruza_acima") { Print("operador"); falhas++; }
      else
        {
         CJson *dir = c0.No("direita");
         if(dir == NULL || MathAbs(dir.Num("valor") + 150.0) > 1e-9) { Print("notacao cientifica"); falhas++; }
        }
     }

   delete raiz;

   //--- JSON torto tem que ser recusado, nao aceito pela metade
   string tortos[6];
   tortos[0] = "{";
   tortos[1] = "{\"a\":}";
   tortos[2] = "{\"a\":1,}x";
   tortos[3] = "[1,2";
   tortos[4] = "{\"a\" 1}";
   tortos[5] = "";
   for(int i = 0; i < 6; i++)
     {
      CJsonLeitor l2;
      CJson *r2 = l2.Ler(tortos[i]);
      if(r2 != NULL)
        {
         Print("aceitou JSON torto: ", tortos[i]);
         falhas++;
         delete r2;
        }
     }

   //--- modulo da estrategia: recusa JSON que nao e estrategia valida
   CEstrategia est;
   if(est.Carregar("{\"schema_versao\":2}"))
     { Print("aceitou schema de outra versao"); falhas++; }
   if(est.Carregar("{\"schema_versao\":1,\"nome\":\"x\",\"ativo\":\"EURUSD\",\"timeframe\":\"H1\"}"))
     { Print("aceitou estrategia sem entrada"); falhas++; }
   if(est.Carregar("nao e json"))
     { Print("aceitou texto que nao e JSON"); falhas++; }
   est.Liberar();

   //--- gestao e ponte: so compilacao e escape de JSON
   CGestao g;
   g.Configurar("EURUSD", 123456, 100.0, NULL, NULL);
   if(ATTextoBloqueio(AT_BL_DRAWDOWN) == "") { Print("texto de bloqueio vazio"); falhas++; }
   if(ATJsonTexto("a\"b\\c") != "a\\\"b\\\\c") { Print("escape de JSON: ", ATJsonTexto("a\"b\\c")); falhas++; }
   if(ATCaminhoRobo("r1", "status.json") != "AutoTrader\\robos\\r1\\status.json")
     { Print("caminho do robo: ", ATCaminhoRobo("r1", "status.json")); falhas++; }

   //--- envio de ordens: nao manda nada, so confere a escolha de preenchimento e os textos
   COrdens ord;
   ord.Configurar(123456, 10, _Symbol);
   ENUM_ORDER_TYPE_FILLING f = ord.Filling();
   if(f != ORDER_FILLING_FOK && f != ORDER_FILLING_IOC && f != ORDER_FILLING_RETURN)
     { Print("preenchimento invalido: ", EnumToString(f)); falhas++; }
   if(ord.Retcode() != 0) { Print("retcode nao comeca em zero"); falhas++; }
   if(ord.RetcodeTexto() != "sem resposta do servidor")
     { Print("texto de retcode zero: ", ord.RetcodeTexto()); falhas++; }
   if(!ord.FecharPosicao(0) && ord.Retcode() != TRADE_RETCODE_POSITION_CLOSED)
     { Print("fechar ticket inexistente devia dar POSITION_CLOSED"); falhas++; }
   if(!ord.ModificarPosicao(0, 0.0, 0.0) && ord.Retcode() != TRADE_RETCODE_POSITION_CLOSED)
     { Print("modificar ticket inexistente devia dar POSITION_CLOSED"); falhas++; }

   if(falhas > 0)
     {
      Print("CANARIO: ", falhas, " falha(s)");
      return(INIT_FAILED);
     }
   Print("CANARIO: ok");
   return(INIT_SUCCEEDED);
  }
//+------------------------------------------------------------------+
void OnDeinit(const int motivo) { }
void OnTick(void) { }
//+------------------------------------------------------------------+
