# AutoTrader

Plataforma para a pessoa **criar os proprios robos de trading** e rodar na conta dela, no
MetaTrader 5. Nao e um robo que opera pelos outros: quem decide a estrategia e o cliente, e a IA
so transforma a ideia dele num algoritmo que o executor entende.

Produto de compra unica, instalado no computador do cliente. Nao existe servidor nosso: nenhum
dado dele sai da maquina, a nao ser a conversa com a IA, que vai direto para o Google com a chave
dele.

## Como funciona, em quatro passos

1. **O cliente descreve a estrategia.** Conversando com a IA dentro do programa (chave gratuita
   dele, do Google AI Studio) ou copiando um prompt pronto para qualquer IA que ele ja use e
   colando a resposta de volta.
2. **A resposta e um JSON, e passa pelo validador.** A IA nunca escreve codigo. Se o JSON nao
   bater com o schema, nao vira robo. Essa e a unica porta.
3. **Nasce um robo no escritorio.** Tela em pixel art isometrico, ate 10 robos por escritorio,
   saldo de cada um e o total. O cliente da um nome, aloca um valor e liga.
4. **O executor opera dentro do MetaTrader 5.** Um unico `.ex5` ja compilado, que le o JSON e
   executa. Toda operacao sai com stop e alvo no servidor da corretora.

Conta demo e conta real ficam separadas, cada uma com as suas contas de corretora. Um robo testado
na demo pode ser mandado para a real, e la ele **recomeca do zero**, com um valor novo.

## Mapa do repositorio

| Pasta | O que e |
|---|---|
| `app/autotrader/` | o programa: schema, validador, IA, ponte com o MT5, registro de robos, painel |
| `app/autotrader/web/estatico/` | a tela (HTML, CSS, JS, pixel art em canvas) |
| `mql5/` | o executor em MQL5 e os includes dele |
| `instalador/` | PyInstaller e Inno Setup, que viram o instalador unico |
| `ferramentas/` | geradores: catalogo de indicadores e o `.mqh` a partir da documentacao oficial |
| `docs/` | as decisoes do produto, escritas |
| `tests/` | a bateria de testes |
| `app/motor_py/` | motor de backtest em Python, de um projeto anterior. **Fora do caminho de execucao do produto.** |

## Documentos

- [`docs/FILA.md`](docs/FILA.md) — **o que falta**, em ordem, e o que depende de decisao sua

- [`docs/PRODUTO.md`](docs/PRODUTO.md) — o que o produto e, e o que ele nao e
- [`docs/SCHEMA.md`](docs/SCHEMA.md) — o formato de estrategia que o executor le
- [`docs/INDICADORES.md`](docs/INDICADORES.md) — os 38 indicadores do MT5 e como cada um entra
- [`docs/CRIADOR.md`](docs/CRIADOR.md) — os dois modos de criar estrategia com IA
- [`docs/ATUALIZACOES.md`](docs/ATUALIZACOES.md) — por que uma versao nova nunca muda o robo de ninguem
- [`docs/INSTALADOR.md`](docs/INSTALADOR.md) — **onde pegar o `.exe`** e como ele e gerado
- [`docs/COMO_TESTAR.md`](docs/COMO_TESTAR.md) — **o roteiro de teste na sua maquina**, do instalador ate a conta real
- [`docs/CORRETORAS.md`](docs/CORRETORAS.md) — o que conferir antes de por uma corretora na lista
- [`docs/RECOMENDACOES.md`](docs/RECOMENDACOES.md) — as decisoes ja fechadas

## Rodar daqui, para desenvolver

```bash
pip install -r requirements.txt -r requirements-dev.txt
```

```bash
python -m pytest -q
```

```bash
PYTHONPATH=app python -m autotrader
```

O painel sobe em `127.0.0.1`, numa porta livre, com um token por sessao. Fora do Windows nao ha
MetaTrader 5, entao o painel abre sem contas: da para ver a tela e o fluxo, nao da para operar.

## Aviso

Operar no mercado financeiro envolve risco de perda. Este programa nao promete lucro, nao
recomenda estrategia e nao opera sozinho sem o cliente ligar. As estrategias de exemplo sao
modelos de estudo. Teste na conta demo antes de ligar na conta real.
