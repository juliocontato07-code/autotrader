# Lista de corretoras da pagina de download

Esta pagina e a sua, Julio, e ela ainda esta vazia de proposito: **eu nao consigo verificar
corretora daqui.** A rede desta maquina so deixa passar um punhado de enderecos (GitHub,
repositorios de pacote, a documentacao do MQL5). Site de corretora e pagina de programa de
afiliado nao abrem. Entao qualquer nome, spread, ativo ou comissao que eu escrevesse aqui seria
chute, e chute em pagina de venda vira problema seu depois.

O que da para fazer daqui e o resto: deixar pronto **o que conferir em cada corretora**, para
voce preencher a tabela em meia hora, e deixar escrito **o que a lei pede** quando o link e de
afiliado.

## O que conferir em cada corretora, antes de por na lista

Tecnico, e nesta ordem, porque os tres primeiros derrubam a corretora na hora:

1. **Tem MetaTrader 5?** Nao serve MT4, nao serve plataforma propria. O executor e um `.ex5`, so
   roda no 5.
2. **Deixa rodar Expert Advisor na conta?** Algumas corretoras liberam o MT5 mas bloqueiam EA em
   conta cent, conta promocional ou conta de bonus. Pergunte no suporte por escrito e guarde a
   resposta.
3. **Deixa abrir conta demo sem limite de prazo?** A nossa recomendacao principal e "teste na demo
   primeiro". Corretora cuja demo expira em 30 dias atrapalha o produto.
4. **Hedge ou netting?** No netting, duas compras no mesmo ativo viram uma posicao so, e o robo
   que abre duas perde o controle de cada uma. O executor funciona nos dois, mas o cliente precisa
   saber qual conta ele abriu.
5. **Como o ativo se chama la dentro.** Ouro e `XAUUSD` numa corretora, `GOLD` noutra, `XAUUSD.r`
   numa terceira. O cliente digita o nome do ativo na estrategia, entao a sua lista precisa trazer
   o nome exato de cada corretora, senao o robo nao acha o simbolo e nao opera.
6. **Lote minimo e passo do lote.** 0.01 e o comum em forex; em indice e cripto varia muito. Lote
   minimo alto limita quem tem conta pequena.
7. **Stop level.** Distancia minima que a corretora exige entre o preco e o stop. Se for alta, as
   estrategias de stop curto nao entram, e o cliente vai achar que o robo esta quebrado.
8. **Quais ativos ela realmente tem.** Forex, metal, indice, cripto, B3 (mini indice e mini dolar).
   E o que o cliente vai olhar primeiro.

## Programa de afiliado

9. **Tem programa de afiliado proprio, com cadastro direto?** Prefira o programa da propria
   corretora a rede de afiliado de terceiro: paga melhor e some menos.
10. **O que o programa paga e quando.** CPA (valor fixo por cliente que deposita), revenue share
    (parte do spread), ou hibrido.
11. **O programa aceita o Brasil?** Varios excluem brasileiro e so avisam na hora do saque.
12. **O programa aceita o seu canal?** Alguns proibem divulgacao dentro de software. Voce vai por
    o link dentro de um programa instalado: pergunte por escrito antes.

## O que a lei pede do link de afiliado

Nao e detalhe. O CDC (Lei 8.078/90, art. 36) e o CONAR exigem que publicidade seja identificavel
como publicidade. Na pratica, para a pagina de download:

- Escreva, perto da lista, em texto que da para ler: **"Os links abaixo sao links de afiliado.
  Se voce abrir conta por eles, eu recebo uma comissao da corretora, sem custo a mais para voce."**
- Nao chame a lista de "corretoras recomendadas" se o criterio foi a comissao. Chame de
  "corretoras com MetaTrader 5 compativeis", que e verdade e e o que interessa.
- Nao prometa lucro, nao diga que a corretora e segura, e nao fale em rendimento. Voce esta
  dizendo que a plataforma roda la, so isso.
- Deixe claro que a escolha da corretora e do cliente e que o programa funciona em qualquer
  corretora com MT5, inclusive uma que nao esteja na sua lista. Isso tambem te protege.

## Tabela para preencher

| Corretora | MT5 | EA liberado | Demo | Hedge/Netting | Ativos | Nome do ouro | Lote min | Afiliado | Paga |
|---|---|---|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |  |  |  |

## O que eu posso fazer quando voce trouxer a lista

Me mande o nome das corretoras e o que o suporte delas respondeu. Eu:

- transformo isso na pagina de download, em HTML, no mesmo visual do programa;
- gero um arquivo de ativos por corretora que o criador de estrategias usa para sugerir o nome
  certo do simbolo ao cliente, em vez de ele adivinhar;
- escrevo o aviso de afiliado no texto que a lei pede.
