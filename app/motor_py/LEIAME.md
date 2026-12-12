# motor_py: testador em Python (fora do caminho de execucao)

Este motor de backtest em Python veio da primeira versao do projeto. Ele **nao executa nada na conta do
cliente** e nao faz parte do produto instalado.

Quem executa e o `Executor.ex5` dentro do MetaTrader 5, e quem faz backtest e o Testador de Estrategia do
proprio MT5. Manter duas implementacoes da mesma semantica de estrategia e um risco: elas divergem, e a
divergencia aparece como robo operando diferente do que o cliente testou.

Fica aqui como referencia e para teste do schema fora do Windows. Se um dia virar testador dentro do app,
tem que passar a ler o mesmo JSON de estrategia e ser conferido contra o Testador do MT5 antes de mostrar
qualquer numero ao cliente.
