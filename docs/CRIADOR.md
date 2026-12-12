# Criador de estrategias: as duas portas

A estrategia entra no app por um de dois caminhos. Os dois terminam no mesmo lugar: JSON validado contra o
schema, robo criado no escritorio, fluxo normal de ligar, nomear e alocar valor.

## Porta 1: chat dentro do app (Gemini, chave do cliente)

Chat com a IA pela API do Gemini no plano gratuito, com a chave que o proprio cliente cria no Google AI
Studio e fica salva no computador dele. A IA conduz com perguntas simples, mostra no fim o resumo em
portugues claro e o botao **Enviar estrategia** finaliza. A conversa fica salva localmente.

## Porta 2: criar estrategia com outra IA

Tela **Criar estrategia com outra IA**, com as logos das IAs mais conhecidas (ChatGPT, Claude, Gemini e
outras) e um botao unico: **Copiar prompt**.

- Um clique copia o prompt. Nao tem campo para preencher, nem escolha de modelo, nem login.
- O prompt e autossuficiente: leva o schema completo, as regras, a lista de indicadores com as linhas de
  cada um, os limites de gestao e o formato exato da resposta. A IA do cliente nao precisa de mais nada.
- O cliente cola o prompt na IA que ja usa, descreve a estrategia dele ali e recebe o JSON.
- Na parte de baixo da mesma tela, area para colar o JSON e o botao **Importar estrategia**.
- O app valida contra o schema. Passou, o robo aparece no escritorio e segue o fluxo normal. Nao passou,
  mensagem em portugues claro dizendo o campo e o problema, e nada e criado.

A logo serve para o cliente reconhecer onde colar, nao para integrar: o app nao conversa com esses
servicos nem pede conta deles. Sem mini navegador interno e sem login de terceiro, pelos motivos em
RECOMENDACOES.md.

## Por que validar nos dois casos

A IA pode errar o schema, inventar indicador ou devolver texto no meio do JSON. A validacao e a unica
barreira entre o erro da IA e uma ordem na conta do cliente, e por isso ela roda igual nas duas portas,
sem excecao e sem modo avancado que pule.
