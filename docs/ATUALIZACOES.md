# Atualizacoes e lancamento de versoes

Da para lancar versao nova depois de o produto estar na mao dos clientes, e sem custo recorrente. O que
segue e o desenho e os pontos que podem machucar.

## Como o app se atualiza

1. Ao abrir, o app le um arquivo de versao (JSON) numa URL fixa: versao mais nova, link do instalador,
   tamanho, hash e o texto do que mudou.
2. Se a versao de la for maior, avisa o usuario com o resumo das mudancas.
3. Baixa o instalador, confere o hash e roda em modo silencioso (o instalador Inno Setup aceita
   `/SILENT`), e reabre o app.
4. O usuario pode recusar e continuar na versao atual. Sem internet, o app abre normalmente: a checagem
   falha calada.

## Onde ficam os arquivos (custo zero)

Repositorio publico separado, so com os instaladores e o arquivo de versao, sem nada do codigo. O codigo
continua no repositorio privado. Arquivo de Release em repositorio publico baixa sem login e sem chave, o
que resolve hospedagem e banda de graca. A banda do GitHub esta sujeita ao uso justo deles; se um dia
crescer muito, o mesmo desenho funciona apontando a URL para outro lugar (Cloudflare R2, por exemplo).

## O que nunca pode ser apagado por uma atualizacao

Os dados do usuario ficam fora da pasta do programa, em `%APPDATA%`: robos criados, estrategias em JSON,
historico das conversas, chave do Gemini, valores alocados, logs e estado de cada robo. A pasta de
instalacao pode ser substituida inteira sem perder nada. Isso precisa estar certo desde a primeira versao,
porque depois de vender nao da para mudar de lugar sem migracao.

## O executor dentro do MT5

A atualizacao tambem troca o `.ex5` do operador oficial, e aqui tem tres cuidados:

- O arquivo vai para a pasta de cada instalacao do MT5 que o cliente tiver, nao so de uma.
- O MT5 so passa a usar a versao nova quando o EA e recarregado no grafico. O app avisa o que falta fazer,
  ou recarrega sozinho, mas **nunca com posicao aberta**: primeiro espera o robo ficar sem posicao, ou
  pergunta.
- **Compatibilidade do schema.** Todo JSON de estrategia carrega o numero da versao do schema. Um executor
  novo tem que continuar rodando os robos criados nas versoes antigas, ou converter na primeira abertura.
  Quebrar isso significa cliente perdendo robo que ele mesmo montou, e e o erro mais caro desse produto.

## Processo de lancamento

Tag de versao no repositorio privado, o runner Windows compila, publica o instalador no repositorio
publico e atualiza o arquivo de versao. O cliente recebe na proxima abertura do app.

## Pendencia honesta: assinatura do executavel

Instalador sem assinatura digital faz o Windows mostrar aviso do SmartScreen, e em app que se atualiza
sozinho isso aparece a cada versao nova, porque a reputacao do arquivo comeca do zero. As duas saidas:
aceitar o aviso e explicar no video de onboarding como passar dele, ou comprar certificado de assinatura
de codigo, que e anual e pago, o unico custo recorrente que apareceu no projeto ate agora. Vale conferir o
preco atual antes de decidir; nao e obrigatorio para funcionar, so para nao assustar o cliente.
