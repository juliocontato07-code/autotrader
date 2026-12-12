# Recomendacoes tecnicas (12/12/2026)

Cada item diz o que foi verificado e onde. Numeros de terceiros estao marcados como nao oficiais.

## 1. IA do criador de estrategias

**Nao da para embutir uma API gratuita no programa.** Todo plano gratuito e por conta, nao por usuario:
o Groq fica em torno de 30 requisicoes por minuto e 1.000 por dia e conta por organizacao, nao por chave;
os modelos `:free` do OpenRouter ficam em 20 por minuto e 50 por dia, subindo para 1.000 por dia depois de
comprar 10 dolares em credito. Uma chave dentro de um executavel e extraivel por qualquer usuario, e a
cota seria compartilhada por todos os clientes. Esconder a chave exige servidor nosso, que e justamente o
custo recorrente que o produto nao quer ter.

**Recomendacao: IA local por padrao, mais a opcao de chave do proprio usuario.**

- Local: um modelo pequeno quantizado (faixa de 3 a 4 bilhoes de parametros, quantizacao Q4) roda em CPU
  com 4 a 8 GB de RAM, sem placa de video, via llama.cpp. Custo zero, funciona offline e nao depende de
  cota de ninguem. O modelo nao vai no instalador: baixa na primeira execucao.
- Chave propria (BYOK): campo para Claude, ChatGPT, Gemini, Groq ou OpenRouter. Quem quer qualidade maior
  usa a propria conta e paga a propria conta.

Isso so funciona bem por causa do item 2.

## 2. A IA escreve JSON, nao codigo

**Recomendacao central.** Um unico Expert Advisor ja compilado (.ex5) e instalado no MT5 do cliente: e o
operador oficial. Ele le a estrategia de um arquivo JSON e executa. A IA preenche esse JSON (gatilhos,
saidas, risco, drawdown, horario), nao escreve MQL5.

Ganhos:

- O cliente nao precisa de MetaEditor nem compilar nada.
- Nenhum codigo gerado por IA e executado na conta do cliente, o que elimina a parte mais perigosa.
- Um modelo pequeno local preenche um esquema fechado com confiabilidade muito maior do que escreve codigo.
- Uma correcao no executor vale para todos os robos de todos os clientes.

O preco disso e que o executor so faz o que ele sabe fazer. O conjunto de blocos (indicadores, condicoes,
tipos de saida, regras de risco) define o que o cliente pode criar, e ampliar esse conjunto significa nova
versao do executor.

## 3. Varias contas demo e reais ao mesmo tempo

Um terminal MT5 fica logado em uma conta por vez, e a biblioteca Python oficial do MT5 conversa com um
terminal por processo. Isso e relato de forum e de paginas de fornecedor, nao de documentacao da
MetaQuotes, mas e consistente entre as fontes.

Consequencia: se o nosso executor fosse um processo Python operando por fora, demo e real ao mesmo tempo
exigiriam varias instalacoes do MT5 e varios processos.

Com o executor rodando dentro do MT5 (item 2) o problema desaparece: o cliente abre quantos terminais
quiser, cada um logado na sua conta, e os EAs operam nativamente. Nosso programa vira painel: le os
arquivos de status que os EAs escrevem e manda comandos (ligar, desligar, alocar). Para o painel ver todos
os terminais de uma vez, os arquivos ficam na pasta comum do MT5, que e compartilhada entre os terminais da
mesma maquina.

## 4. Onde vender

Kiwify fica em torno de 8,99% mais R$ 2,49 por venda, com cartao liberado em cerca de 15 dias. Hotmart fica
em 9,9% mais um valor fixo entre R$ 1,00 e R$ 2,49 conforme a fonte, com 30 dias. Numeros de blogs
comparadores, nao das paginas oficiais: conferir antes de decidir. Em R$ 99,97 a diferenca e de poucos
reais por venda; o que pesa mais e o prazo de recebimento.

Recomendacao: Kiwify para lancar, porque e mais barata, paga antes e resolve checkout, nota e reembolso sem
infraestrutura nossa. Site proprio depois, so como pagina de vendas e de download.

## 5. Instalador unico

Instalador Windows (Inno Setup) com o painel, o executor .ex5 e a copia do EA para a pasta do MT5. O modelo
de IA local baixa na primeira execucao, para o instalador nao ficar com gigabytes.

## 6. Riscos a tratar antes de vender

- **Licenca de compra unica**: verificacao totalmente offline e quebravel. Uma ativacao online na primeira
  execucao resolve a maior parte, sem custo recorrente relevante.
- **Corretoras do link de afiliado**: os valores de comissao divergem muito entre fontes de afiliados.
  Confirmar nas paginas oficiais de cada programa. As corretoras de forex offshore mais comuns nesses
  programas nao sao autorizadas pela CVM, e isso e um risco a avaliar antes de recomenda-las a publico
  brasileiro. Para B3 (mini indice, mini dolar) existem corretoras com MT5, mas em geral sem programa de
  afiliado nesse formato.
- **Responsabilidade**: quem opera e o cliente, na conta dele, com a estrategia dele. O fluxo que comeca na
  demo e o aviso de Algo Trading sao parte disso.

## Fontes

Limites de plano gratuito e politica por organizacao ou por chave:
https://openrouter.ai/blog/tutorials/free-llm-apis-compared/ ,
https://llms.free/ , https://plugsky.com/free-llm-api
Modelos locais em CPU: https://daily.dev/blog/running-llms-locally-ollama-llama-cpp-self-hosted-ai-developers/ ,
https://www.popularai.org/p/best-cpu-only-local-llm-2026
Uma conta por terminal no MT5: https://www.mql5.com/en/forum/449894 ,
https://dev.to/thinkstak/metatrader-5-python-integration-what-the-metatrader5-package-can-and-cant-do-32je
Taxas de plataforma: https://viniensina.com.br/taxas-plataformas-infoproduto/ ,
https://kinescope.com/br/plataformas-de-infoprodutos/hotmart-ou-kiwify
Programas de afiliado e demo MT5: https://wrtrading.com/broker/ib-programs ,
https://wrtrading.com/trading-brokers/mt5-demo-accounts/
