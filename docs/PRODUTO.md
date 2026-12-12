# AutoTrader: especificação do produto

## Produto
Software desktop Windows, venda única a R$ 99,97, sem assinatura e sem nenhum custo recorrente para o dono por cliente. O usuário cria os próprios robôs de trading para MetaTrader 5 (só MT5) conversando com uma IA. Não vendemos estratégia pronta nem prometemos lucro (posição ética do produto). Usuário tem liberdade total, sem travas. Público de todas as idades e níveis de tecnologia: tudo precisa ser extremamente simples (régua: um senhor de 65 anos usa sem ajuda).

## Instalação
Um único .exe instalador que instala todas as dependências e o "operador oficial" no MT5.

## Arquitetura
1. Estratégia = JSON validado (gatilho de entrada, gatilho de saída, gestão de risco, drawdown, gestão financeira). A IA só preenche esse JSON, nunca escreve código.
2. Operador oficial = EA em MQL5 que lê o JSON e executa; roda mesmo com o painel fechado.
3. Backend Python (pacote MetaTrader5, só Windows) + painel HTML (pywebview), empacotado em um .exe (PyInstaller + instalador).
4. App valida a estratégia antes de criar o robô.

## IA (custo zero para o dono)
Cada cliente usa a própria chave. Padrão: Gemini gratuito (chave criada no Google AI Studio; o onboarding ensina). Opções: colar chave de Claude, OpenAI ou OpenRouter; ou IA local via Ollama (opção, não padrão; modelos pequenos erram mais). Para quem tem assinatura do ChatGPT/Claude: modo copiar e colar (o app gera o prompt pronto, o usuário cola no chat dele e devolve a estratégia ao app). Não fazer mini navegador logando na conta do ChatGPT/Claude (viola termos e quebra).

## Interface
Escritório estático em pixel art, visão isométrica estilo Habbo Hotel. Até 10 robôs visíveis no escritório (ponto em aberto: usuário quer rodar quantos quiser). Tela com saldo de cada robô e tela com saldo consolidado, mostrando quais lucram e quais não. Estado do robô por cor/animação (trabalhando/parado, verde lucro, vermelho prejuízo).

Criador de estratégias = chat de IA dentro do app. A IA conduz com perguntas simples e mostra resumo em português claro. Ao final, botão "Enviar estratégia": a conversa fica salva localmente e aparece um robô novo no escritório.

Botão "Ligar robô" sobre a cabeça do robô: abre tela para dar nome ao robô e definir o saldo alocado; bloqueia se for maior que o saldo disponível. Clicar no robô permite ligar/desligar.

Topo: abas Conta Demo / Conta Real, cada uma com seletor listando todas as contas das corretoras que o usuário tem no computador. Cada aba mostra só os seus robôs.

Na demo: botão "Enviar para conta real" a qualquer momento; o robô recomeça do zero na real e pede novo valor alocado.

Aviso de Algo Trading desligado (por conta). O app só detecta (`terminal_info`), o usuário liga manualmente.

Onboarding guiado na primeira abertura: conecta MT5, checa Algo Trading, cria robô de exemplo na demo.

Algumas estratégias de exemplo pré-carregadas para o usuário testar.

## Limites técnicos conhecidos
Integração Python do MT5 só no Windows. Cada terminal MT5 fica logado em uma conta por vez: várias contas = vários terminais instalados; o app detecta todos.

## Venda e distribuição
Plataforma: Kiwify (8,99% + R$ 2,49). Landing page própria na Hostinger. Licença: chave offline assinada (Ed25519) gerada a partir do e-mail do comprador, sem servidor.

Página de download com lista de corretoras MT5 que tenham programa de afiliado/IB, com os ativos de cada uma (Forex/ouro, cripto, B3 mini índice/mini dólar). Ainda a pesquisar. Orientação: testar sempre na demo antes da real. Sem promessa de lucro na copy.

## Ordem de trabalho
1. Estrutura do repo + CLAUDE.md. (feito)
2. Schema JSON da estratégia.
3. Operador MQL5.
4. Backend Python + painel/escritório + chat de IA.
5. Instalador .exe, licença, landing page.

## Pontos em aberto
- Limite de robôs (10 no escritório vs ilimitado).
