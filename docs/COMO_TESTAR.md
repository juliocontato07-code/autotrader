# Como testar na sua maquina, Julio

A ordem importa: cada passo so faz sentido depois que o anterior deu certo. Nao pule para a
conta real, nem para a demo, antes do Testador de Estrategia.

## 1. Instalar

Baixe o `.exe` como esta em [`INSTALADOR.md`](INSTALADOR.md) e abra. Na primeira vez o Windows
mostra a tela azul do SmartScreen, porque o instalador ainda nao tem assinatura digital: clique em
**Mais informacoes** e depois em **Executar assim mesmo**.

O programa abre uma janela preta de console e, em seguida, o painel no navegador, em `127.0.0.1`
numa porta qualquer. A janela preta precisa ficar aberta: e ela que esta rodando o painel.

**O que conferir:** o painel abriu, mostra o escritorio vazio e nao acusa erro.

## 2. Conferir que o executor chegou no MetaTrader

O programa copia o `Executor_v1.ex5` para a pasta de Experts de cada MetaTrader 5 que achar na
maquina. No painel, veja a lista de instalacoes encontradas.

No MetaTrader, abra o **Navegador** (Ctrl+N) e procure **Expert Advisors > AutoTrader >
Executor_v1**. Se nao aparecer, clique com o botao direito no Navegador e mande atualizar, ou
feche e abra o MetaTrader.

**O que conferir:** o `Executor_v1` aparece no Navegador.

## 3. Criar uma estrategia

Dois caminhos, e vale testar os dois:

- **Com a chave do Google.** Configuracoes > cole a chave do Google AI Studio > converse no chat >
  **Enviar estrategia**.
- **Com outra IA.** Criar estrategia > **Criar com outra IA** > **Copiar prompt** > cole no
  ChatGPT, Claude ou Gemini > copie a resposta > cole no campo > **Importar estrategia**.

Vale tambem comecar de um exemplo, que ja esta validado, para separar "a estrategia esta errada"
de "o programa esta errado".

**O que conferir:** a estrategia passou na conferencia e o robo apareceu no escritorio.

## 4. Testador de Estrategia: o passo que nao da para pular

Este e o unico lugar onde da para ver o executor operando sem dinheiro e sem esperar. No
MetaTrader, abra o **Testador de Estrategia** (Ctrl+R):

1. Expert: `AutoTrader\Executor_v1`.
2. Simbolo e periodo: os mesmos que estao na estrategia do robo.
3. Em **Entradas**, cole o **Id do robo** (o painel mostra o Id em "Como por para rodar").
4. Periodo de teste: alguns meses.
5. Rode.

**O que conferir, na aba Diario e na aba Experts:**

- o executor achou a estrategia e disse qual carregou;
- ele abriu operacao;
- **toda operacao saiu com stop e alvo** (olhe a coluna de S/L e T/P nas operacoes);
- quando o drawdown maximo ou a perda maxima do dia estourou, ele parou de abrir;
- nao apareceu erro repetido no Diario.

Se alguma coisa aqui falhar, me mande o texto da aba Diario. E com ele que da para consertar.

## 5. Conta demo

So depois do passo 4. Abra o MetaTrader logado na conta demo, arraste o `Executor_v1` para o
grafico do ativo, cole o Id do robo e deixe rodar. O painel mostra o passo a passo pronto para
cada robo.

Confira que o **Algo Trading** esta ligado (o botao na barra do MetaTrader). Com ele desligado
nenhum robo opera, e o painel avisa isso em vermelho.

**O que conferir:** o painel comeca a mostrar saldo e posicoes desse robo, e o aviso de "sem
executor" some. Deixe rodar pelo menos alguns dias, em horario de mercado aberto.

## 6. Conta real

So depois que a demo tiver feito o que voce esperava, por tempo suficiente para voce ter opiniao
formada. No painel, no robo da demo, use **Mandar para a conta real**: nasce um robo novo, do
zero, e voce diz quanto ele pode usar.

Comece com um valor que voce nao se importaria de perder. Nao e pessimismo: e o unico jeito
honesto de testar um robo novo numa conta real.

## O que ainda nao foi testado por ninguem

Para eu nao te vender ilusao, isto aqui vale ser dito:

- O executor **compila** e **o instalador e gerado** numa maquina Windows de verdade, a cada
  envio de codigo. Isso esta conferido.
- O executor **nunca rodou dentro do MetaTrader**. Nao existe MetaTrader na maquina onde eu
  trabalho, e o compilador nao executa o robo, so compila. O passo 4 e a primeira vez que o codigo
  de operacao vai rodar.
- As estrategias de exemplo sao modelos classicos de estudo. **Nao sao estrategias que eu conferi
  que deram lucro.** Nao da para conferir isso daqui, e quem promete isso esta mentindo.
