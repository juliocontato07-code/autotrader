# Plataforma de criacao de robos (produto digital, compra unica)

Registro da especificacao ditada pelo Julio em 12/12/2026. O que esta aqui e decisao dele;
as recomendacoes tecnicas estao marcadas como tal.

## O que e

Software desktop, Windows, instalador unico, compra unica (preco pretendido R$ 99,97), sem assinatura
e sem custo recorrente para o vendedor. Nao e um robo que opera pelo cliente. E uma plataforma onde o
cliente cria o proprio algoritmo, com ajuda de IA, e roda na conta dele.

Nao vende algoritmo pronto, nao promete lucro. Algumas estrategias ja prontas vem como exemplo para o
cliente experimentar, com base em pesquisa do que teve resultado no passado, sempre rotuladas como
exemplo.

## Partes

1. **Operador oficial**: o executor que roda as estrategias do usuario, instalado junto com o programa.
2. **Criador de estrategias**: duas portas, detalhadas em CRIADOR.md. A IA nao decide a estrategia; ela
   traduz a ideia do usuario em algoritmo (gatilho de entrada, gatilho de saida, gestao de risco,
   drawdown, gestao financeira) e devolve sempre o JSON do schema, nunca codigo.
3. **Escritorio**: painel em HTML, visao isometrica em pixel art no estilo Habbo Hotel, estatico.
   Ate 10 robos por escritorio, uma tela de saldo por robo e uma tela de saldo total, mostrando quais
   estao lucrativos.
4. **Painel de contas**: topo com conta demo e conta real, cada uma com seta para escolher entre varias
   contas da mesma categoria (o usuario pode ter varias demos e varias reais, de corretoras diferentes).

## Usabilidade (filtro principal)

- A IA conduz a criacao com perguntas simples, pensadas para publico de todas as idades.
- No fim, resumo da estrategia em portugues claro, antes de virar robo.
- Erro de validacao volta em portugues claro, dizendo qual campo esta errado.

## Fluxo do robo

1. Usuario conversa no criador, define a estrategia e clica em enviar.
2. Aparece um robo no escritorio.
3. Botao na cabeca do robo: ligar. Pede o nome do robo.
4. Depois pede o valor alocado. Nao aceita valor maior que o saldo disponivel da conta.
5. Robo ligado opera. Botao desliga e ele para de operar.
6. A qualquer momento o usuario pode enviar um robo da demo para a real. Na real ele recomeca do zero
   e pede novo valor alocado, porque o saldo das duas contas e diferente.

## Regras de produto

- Liberdade total do usuario: sem trava de valor, de quantidade de robos ou de tipo de estrategia.
- Orientacao, nao bloqueio: testar primeiro em conta demo, confirmar que funciona como ele espera e so
  depois ligar na real. Vai em video no YouTube e na pagina de download.
- Somente MetaTrader 5.
- Aviso na interface quando o Algo Trading estiver desligado, em qualquer das contas.
- Pagina de download com lista de corretoras com MT5 e os ativos de cada uma, com link de afiliado.

## Pendencias de decisao

- Qual IA atende o criador de estrategias sem custo recorrente (ver RECOMENDACOES.md).
- Onde vender: plataforma de infoproduto ou site proprio.
- Licenciamento da compra unica.
