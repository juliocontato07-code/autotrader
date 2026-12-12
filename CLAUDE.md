# AutoTrader: regras do projeto

Especificação completa do produto: `docs/PRODUTO.md`. Leia antes de qualquer tarefa.

## O que é
Software desktop para Windows, venda única (R$ 99,97), sem assinatura. O usuário cria os próprios robôs de trading para MetaTrader 5 conversando com uma IA. Só MT5.

## Regras inegociáveis
1. Custo recorrente zero para o dono por cliente. Nada de servidor próprio, API paga pelo dono ou banco de dados na nuvem. Cada cliente usa a própria chave de IA.
2. A IA nunca escreve código. Ela só preenche o JSON de estratégia definido em `schema/`. O app valida o JSON antes de criar o robô.
3. Um único operador MQL5 (`operador/`) lê o JSON e executa. Ele roda mesmo com o painel fechado.
4. Sem promessa de lucro em nenhum texto do app, da landing ou da copy. Não vendemos estratégia pronta. Recomendar sempre testar na conta demo antes da real.
5. Usuário tem liberdade total: o app avisa, mas não trava escolhas de risco.
6. Simplicidade extrema. Régua: uma pessoa de 65 anos usa sem ajuda. Textos da interface em português claro, sem jargão sem explicação.
7. Nada de automatizar login no ChatGPT/Claude web. Para quem tem assinatura, usar o modo copiar e colar.

## Stack
- Operador: MQL5 (EA).
- Backend: Python com o pacote `MetaTrader5` (só Windows).
- Painel: HTML/CSS/JS dentro do pywebview. Escritório em pixel art isométrico.
- Empacotamento: PyInstaller + instalador .exe único.
- Licença: chave offline assinada com Ed25519, sem servidor.

## Estrutura
- `docs/` especificação e decisões
- `schema/` JSON Schema da estratégia
- `operador/` EA MQL5
- `app/backend/` Python (MT5, IA, licença, armazenamento local)
- `app/painel/` interface HTML
- `exemplos/` estratégias de exemplo pré-carregadas
- `instalador/` scripts de build do .exe
- `landing/` página de venda

## Git
Trabalhar em branch separada. A `main` é do dono.
