# Schema da estrategia (o JSON que a IA preenche)

O executor le este JSON e opera. A IA preenche, o app valida antes de criar o robo e nada fora do schema
chega a virar operacao.

## Blocos

1. **identificacao**: nome do robo, ativo, timeframe do grafico.
2. **entrada**: condicoes que abrem posicao, por indicador e linha, com operador e valor ou cruzamento com
   outro indicador ou com o preco. Varias condicoes combinadas por E / OU. Lado permitido: compra, venda ou
   os dois.
3. **saida**: stop e alvo (obrigatorios), e as saidas opcionais por logica (condicao inversa, cruzamento,
   tempo maximo na posicao, horario).
4. **gestao** (abaixo).
5. **janela**: dias da semana, horario de inicio e fim, fuso do servidor, fechar antes do fim de semana,
   fechar antes do rollover.

## Gestao de conta e de risco

Isto e aplicado pelo executor, nao pela estrategia, e vale para todo robo.

**Conta e alocacao**
- Valor alocado ao robo, definido pelo usuario ao ligar. O robo nunca opera acima disso.
- O executor so enxerga e so mexe nas posicoes do proprio robo (magic number proprio). Posicao aberta a mao
  ou por outro robo nao e tocada.
- Saldo e patrimonio do robo sao contados a partir das operacoes dele, nao do saldo total da conta.

**Tamanho da posicao**
- Lote fixo, ou risco em porcentagem do valor alocado, ou lote minimo do ativo.
- No modo risco, o lote sai da distancia ate o stop. Se nem o lote minimo couber no risco, nao entra e
  registra o motivo.
- Respeita lote minimo, maximo e passo do ativo.

**Protecao por operacao**
- **Stop loss e stop gain obrigatorios em toda operacao de todo robo.** A distancia e o criterio sao do
  usuario (em pontos, em multiplo de ATR ou em porcentagem do preco); a obrigatoriedade e do executor.
  Nao existe estrategia sem stop e sem alvo, nem campo para desligar isso.
- Os dois vao junto com a ordem, para ficarem no servidor da corretora. Assim valem com o app fechado, o
  MT5 fechado ou o computador desligado, e e isso que permite atualizar o app sem mexer em posicao aberta.
- Respeita a distancia minima de stop do ativo (`SYMBOL_TRADE_STOPS_LEVEL`). Quando a corretora
  exige stop mais longe do que o da estrategia, o executor afasta o stop **e reduz o lote na mesma
  proporcao**, para o risco em dinheiro continuar sendo o que o cliente definiu; se o lote minimo
  deixar de caber nesse risco, ele nao entra, e escreve no log por que.
- Breakeven e trailing opcionais, definidos pelo usuario. Trailing nunca afrouxa o stop. Atencao: trailing
  e stop movido pelo executor, nao existe no servidor; com o executor parado o stop para de andar e fica
  valendo o ultimo nivel enviado.

**Limites do robo**
- Drawdown maximo em porcentagem do valor alocado: desliga o robo.
- Perda maxima no dia: para ate o dia seguinte.
- Sequencia maxima de perdas: pausa por um numero de velas ou ate o proximo dia.
- Numero maximo de posicoes abertas ao mesmo tempo.
- Numero maximo de operacoes por dia.
- Spread maximo aceito na hora de abrir.

**Desligamento**
- Botao desliga: para de abrir. O usuario escolhe se as posicoes abertas sao fechadas na hora ou mantidas
  ate o stop ou o alvo.
- Atingido o drawdown maximo, o robo fecha o que esta aberto, desliga e avisa no painel.

## Validacao antes de criar o robo

Rejeita o JSON quando: falta stop ou alvo; o ativo nao existe na conta; o indicador ou a linha nao existe;
o valor alocado passa do saldo disponivel; algum limite esta negativo ou fora de faixa; o timeframe nao e
um dos aceitos pelo MT5. O erro volta em portugues claro, com o campo.
