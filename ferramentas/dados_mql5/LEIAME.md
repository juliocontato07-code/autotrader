# Dados extraidos da documentacao oficial MQL5

Fonte de verdade das assinaturas dos indicadores. Extraido em 12/12/2026 de:

- https://www.mql5.com/en/docs/indicators e a pagina de cada funcao (`assinaturas.json`)
- a nota "buffer numbers" da pagina de cada funcao (`buffers_bruto.json`)
- https://www.mql5.com/en/docs/constants/indicatorconstants/lines (constantes de linha)

`assinaturas.json` tem a lista de parametros na ordem e com o nome exatos da documentacao. Nao editar a mao:
e o que garante que o executor chama cada funcao certo. Para atualizar, rodar a extracao de novo contra a
documentacao e conferir o diff.

Dois pontos onde o livro do MQL5 divergia da documentacao e a documentacao ganhou:

- `iStochastic`: o ultimo parametro e `ENUM_STO_PRICE price_field`, nao `ENUM_APPLIED_PRICE`.
- `iRVI`: tem 2 buffers (0 MAIN_LINE, 1 SIGNAL_LINE), nao 1.

`buffers_bruto.json` traz tambem o campo `property`, que vem do `#property indicator_buffers` do exemplo de
codigo da pagina. **Esse campo nao e o numero de buffers do indicador** (o exemplo tem buffer de cor), por
isso o catalogo usa a nota "buffer numbers" e a pagina de constantes, nao ele.
