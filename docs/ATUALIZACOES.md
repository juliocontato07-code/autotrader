# Atualizacoes e lancamento de versoes

Regra que manda em tudo nesta pagina: **atualizacao nenhuma muda o robo de ninguem.** O cliente criou, o
robo fica como ele criou. Se ele quiser uma versao 2 do proprio robo, ele faz. Nos nao tocamos.

## Autorizacao do usuario: dois passos, como no celular

Nada se instala sozinho, e as duas decisoes sao separadas.

**Passo 1, baixar.** Caixa de notificacoes: "nova versao disponivel, deseja atualizar?", com o resumo do que
mudou. Disse sim, o app so **baixa**. Durante o download **nada e pausado**: os robos seguem abrindo e
fechando operacao normalmente, porque baixar arquivo nao mexe em nada do que esta rodando.

**Passo 2, instalar.** Download terminado e hash conferido, chega a segunda notificacao: "deseja instalar a
nova versao?". Junto dela o aviso: durante a instalacao nenhuma operacao nova sera aberta, e as operacoes
abertas continuarao. O cliente escolhe a hora. Pode instalar depois, no fim do dia ou no fim de semana; a
atualizacao fica baixada esperando e o app nao insiste.

Disse nao em qualquer um dos dois passos, segue na versao atual, sem insistir e sem degradar nada.

## O que acontece durante a instalacao (e so durante ela)

- **Nenhuma operacao nova e aberta.** O app marca pausa e os executores param de abrir.
- **As operacoes abertas continuam, sem nada mudar.** Elas nao dependem do nosso app, porque o stop e o
  alvo foram enviados junto com a ordem e ficam no servidor da corretora. Mesmo app fechado, MT5 fechado ou
  computador desligado, stop e alvo valem.
- Terminada a instalacao, a pausa sai, as entradas voltam e **nada mudou nos robos**.

A janela sem entradas e so a da instalacao, que e de segundos a poucos minutos, nao a do download.

Por isso **stop loss e stop gain sao obrigatorios em toda operacao de todo robo**. A regra e do usuario: ele
define a distancia e o criterio. A obrigatoriedade e nossa, e e ela que torna a atualizacao segura.

**Ressalva honesta sobre trailing stop.** O trailing e opcional e o usuario define. Mas trailing e stop
movido por programa, nao existe no servidor da corretora: quem anda com o stop e o executor, a cada vela.
Durante a pausa e enquanto o executor nao voltar, o trailing nao avanca. A posicao continua protegida pelo
ultimo stop que ficou no servidor, e nao fica descoberta, mas o stop para de subir ate o executor voltar.
Isso vale para o trailing do MT5 pelo menu tambem, que tambem e do terminal, nao do servidor.

## Robo antigo nunca muda de comportamento

O risco real nao e perder o arquivo do robo, e o executor novo interpretar o mesmo JSON de outra forma e o
robo passar a operar diferente do que o cliente montou. Duas saidas:

1. **Cada robo fixa a versao do executor com que foi criado.** Varios `.ex5` convivem no MT5 e o robo roda
   sempre no seu. Correcao nova nao chega sozinha a robo antigo.
2. **Um executor so, com a regra de nunca alterar comportamento existente**, somente acrescentar. Mais
   simples, mas depende de disciplina e um descuido muda robo de cliente.

**Recomendacao: a 1.** Cada robo fixo na sua versao, e um botao por robo, "atualizar o executor deste
robo", mostrando o que mudou, para quem quiser a correcao. Quem nao mexer continua rodando igual para
sempre. E o unico desenho que cumpre de fato o "nao mudamos robo de ninguem".

Todo JSON de estrategia carrega a versao do schema, so para o executor saber ler. Nao existe conversao,
migracao nem reescrita do arquivo do cliente.

## Como o app se atualiza

1. Ao abrir, le um arquivo de versao (JSON) numa URL fixa: versao, link do instalador, tamanho, hash e o
   texto do que mudou.
2. Versao maior, avisa na caixa de notificacoes. O usuario decide.
3. Autorizado o download: baixa e confere o hash, sem pausar nada. Arquivo guardado, pronto para instalar
   quando o cliente quiser.
4. Autorizada a instalacao: marca a pausa de entradas, roda o instalador em silencio (Inno Setup aceita
   `/SILENT`), reabre e solta a pausa.
5. Hash diferente, download pela metade ou instalacao que falhou: joga o arquivo fora, solta a pausa e
   continua na versao atual. Nunca fica meio instalado.
6. Sem internet, a checagem falha calada e o app abre normal.

## Onde ficam os arquivos (custo zero)

Repositorio publico separado, so com os instaladores e o arquivo de versao, sem nada do codigo. Arquivo de
Release em repositorio publico baixa sem login e sem chave. A banda do GitHub esta sujeita ao uso justo
deles; se crescer muito, o mesmo desenho aponta para outro lugar (Cloudflare R2, por exemplo).

## O que nunca pode ser apagado

Dados do usuario em `%APPDATA%`, fora da pasta do programa: robos, estrategias em JSON, historico das
conversas, chave do Gemini, valores alocados, logs e estado de cada robo. A pasta de instalacao pode ser
substituida inteira sem perder nada. Tem que estar certo na primeira versao.

## Processo de lancamento

Tag no repositorio privado, o runner Windows compila, publica o instalador no repositorio publico e
atualiza o arquivo de versao. O cliente ve o aviso na proxima abertura e decide.

## Pendencia: assinatura do executavel

Instalador sem assinatura digital faz o Windows mostrar aviso do SmartScreen, e isso reaparece a cada
versao nova porque a reputacao do arquivo comeca do zero. Ou aceitar e explicar no video de onboarding, ou
comprar certificado de assinatura de codigo, que e anual e pago, o unico custo recorrente que apareceu no
projeto. Conferir o preco atual antes de decidir.
