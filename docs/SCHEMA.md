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
- Stop e alvo obrigatorios, em pontos, em multiplo de ATR ou em porcentagem do preco.
- Respeita a distancia minima de stop do ativo.
- Breakeven e trailing opcionais. Trailing nunca afrouxa o stop.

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
