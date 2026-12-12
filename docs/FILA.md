# Fila

O que falta, em ordem. Cada item diz o que trava, o que custa decidir errado e o que eu faco
assim que voce decidir.

## 1. Nome do produto

Hoje e **AutoTrader**, nome provisorio que eu escolhi para poder trabalhar.

Trocar agora e barato: duas linhas, `NOME_PRODUTO` em `app/autotrader/__init__.py` e o
`instalador/autotrader.iss`. Depois do primeiro cliente fica caro, porque o nome e a pasta
`%APPDATA%\AutoTrader` onde moram os robos dele: trocar depois significa escrever codigo de
mudanca para nao perder robo de ninguem.

**Decida antes de vender o primeiro.** Quando decidir, eu troco e gero um instalador novo.

## 2. Lista de corretoras com link de afiliado

`docs/CORRETORAS.md` tem os doze pontos a conferir em cada corretora e o que a lei pede do link
de afiliado. A tabela esta vazia de proposito: desta maquina nao da para abrir site de corretora,
entao qualquer nome, spread ou comissao que eu escrevesse ali seria chute.

Me traga o nome das corretoras e o que o suporte delas respondeu, principalmente se liberam
Expert Advisor na conta. Com isso eu monto a pagina de download no visual do programa, gero um
arquivo de ativos por corretora para o criador de estrategias sugerir o nome certo do simbolo em
vez de o cliente adivinhar, e escrevo o aviso de afiliado no texto que a lei exige.

## 3. Certificado de assinatura de codigo

Sem ele, o Windows mostra a tela azul do SmartScreen na primeira execucao de cada versao nova.
Nao e sinal de problema, acontece com todo instalador sem assinatura, mas assusta cliente e
derruba conversao.

E o **unico custo recorrente** que este produto teria, e e anual. Enquanto nao tiver, o certo e
explicar o aviso no video da pagina de download e mostrar os dois cliques.

## 4. Pagina de download e de vendas

Depende do item 2. A recomendacao ja esta em `docs/RECOMENDACOES.md`: Kiwify para lancar, site
proprio depois, so como pagina de vendas e de download. Confira as taxas atuais antes, porque os
numeros que estao la vieram de comparadores, nao das paginas oficiais.

## 5. Repositorio de versoes, para o aviso de atualizacao funcionar

O programa le um `versao.json` publicado num endereco fixo para saber que saiu versao nova. Esse
endereco esta em `URL_VERSOES`, em `app/autotrader/__init__.py`, e hoje aponta para um
repositorio que ainda nao existe. Enquanto nao existir, o programa simplesmente nao acha
atualizacao e segue funcionando: nada quebra.

Para ligar: crie um repositorio publico `autotrader-versoes`, ligue o GitHub Pages nele e ponha
la o `versao.json` que cada release gera. O `.exe` continua no release privado, que o
`versao.json` aponta pelo link direto.

## 6. Testar na sua maquina

Nao e decisao, e trabalho seu, e vem antes de qualquer venda. O roteiro esta em
[`COMO_TESTAR.md`](COMO_TESTAR.md). O passo que nao da para pular e o Testador de Estrategia: o
executor compila numa maquina Windows de verdade a cada envio, mas nunca rodou dentro do
MetaTrader, porque o compilador nao executa o robo.

## 7. Tratar o design

Vem depois do item 6, porque mexer no visual antes de o executor provar que opera certo e
trocar a ordem do risco. O que esta no ar hoje e o visual minimo que eu precisei para poder
testar o fluxo: cor, espacamento e tipografia foram escolhidos para a tela existir, nao para
ficar boa.

O que a passada de design pega, em ordem de impacto: o escritorio em pixel art, que hoje e
desenho de canvas feito na mao e e o que o cliente olha o dia inteiro; as fichas de robo e os
numeros de saldo, que sao a leitura rapida de ganho e perda; os modais de nome, valor e
importacao, que e onde o cliente decide dinheiro; e a tela de configuracao, a primeira que ele
ve depois de instalar.

Quando voce testar, me manda print do que te incomodou, com o nome da tela. Isso encurta a
passada de dias para horas, porque eu paro de adivinhar o que esta feio e vou no ponto. Nada
disso mexe em regra de operacao: e `estatico/css`, `estatico/js` e o desenho do canvas.

## 8. Tirar o gatilho por branch do workflow do instalador

Detalhe tecnico, para quando a branch virar `main`. Hoje o instalador e montado a cada envio de
codigo, porque e assim que voce consegue baixar o `.exe` enquanto o trabalho esta na branch. Isso
gasta minuto de runner Windows, que conta em dobro na cota. Quando este codigo estiver na branch
principal, o botao **Run workflow** passa a existir e o gatilho por branch pode sair de
`.github/workflows/release.yml`.
