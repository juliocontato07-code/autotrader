# Como sai o instalador

O produto final e **um arquivo so**: `AutoTrader-<versao>-instalador.exe`. O cliente baixa, abre,
e o programa fica instalado. Nao precisa instalar Python, nem nada antes.

Este arquivo nao e gerado neste computador: ele precisa do Windows (o MetaEditor que compila o
`.ex5` e o PyInstaller que gera o `.exe` so existem la). Quem gera e o GitHub, numa maquina
Windows, pelo workflow `.github/workflows/release.yml`.

## Onde voce pega o arquivo

**Agora, para voce testar:** a cada envio de codigo para a branch do trabalho o workflow roda
sozinho. No GitHub, aba **Actions** > workflow **instalador** > o run de cima > secao
**Artifacts**, no fim da pagina > `instalador`. Baixa um `.zip` com o `.exe` dentro. Esse caminho
nao publica release nenhum.

**Para a versao de venda:** publique uma tag `v...`. Dai o workflow tambem cria um **rascunho** em
**Releases**, com o `.exe` pronto para baixar e subir na plataforma de venda. O rascunho so fica
visivel quando voce clicar em Publish.

```bash
git tag v1.0.0 && git push origin v1.0.0
```

A tag tem que sair da sua maquina ou do site do GitHub: a sessao que escreve este codigo so tem
permissao de enviar para a branch do trabalho, nao de criar tag.

**Pelo botao, depois que este codigo estiver na branch principal:** aba **Actions** > workflow
**instalador** > **Run workflow**. Tambem so guarda em Artifacts.

```bash
git tag v1.0.0 && git push origin v1.0.0
```

O release nasce como **rascunho**: ninguem ve ate voce clicar em Publish. Se nao quiser publicar,
baixe o `.exe` do rascunho mesmo e apague o rascunho depois.

## O que acontece dentro do workflow

1. **executor** (Windows): baixa e instala o MetaTrader 5, compila `mql5/Experts/AutoTrader/Executor.mq5`
   com o MetaEditor e guarda o resultado como `Executor_v1.ex5`. O `1` vem de `VERSAO_EXECUTOR_ATUAL`,
   em `app/autotrader/robos/registro.py`.
2. **instalador** (Windows): pega esse `.ex5`, carimba o numero da versao no codigo, roda a bateria
   de testes, gera o `AutoTrader.exe` com o PyInstaller, **abre o exe para conferir que ele
   responde**, monta o instalador com o Inno Setup, calcula o SHA256 e gera o `versao.json`.

Se qualquer passo falhar, nao sai instalador. Em especial: se um teste quebrar, o empacotamento
nem comeca.

## O aviso de atualizacao

O `versao.json` que sai junto e o arquivo que o programa instalado le para saber que existe versao
nova. Ele precisa ficar publicado num endereco fixo, que hoje e:

```
https://juliocontato07-code.github.io/autotrader-versoes/versao.json
```

Esse endereco esta em `URL_VERSOES`, em `app/autotrader/__init__.py`. Enquanto esse repositorio de
versoes nao existir, o programa simplesmente nao acha atualizacao e segue funcionando: nada quebra.

Quando quiser ligar o aviso, crie um repositorio publico chamado `autotrader-versoes`, ligue o
GitHub Pages nele e ponha la o `versao.json` de cada release. O `.exe` continua no release
privado, que o `versao.json` aponta pelo link direto.

## O aviso do Windows na primeira vez

O instalador nao tem assinatura digital. Na primeira execucao o Windows mostra a tela azul do
SmartScreen, com "Mais informacoes" > "Executar assim mesmo". Isso acontece com todo instalador
sem assinatura e nao e sinal de problema, mas assusta cliente.

Para tirar esse aviso so tem um caminho: certificado de assinatura de codigo, que e pago e anual
(e o unico custo recorrente que este produto teria). Enquanto nao tiver, o certo e explicar o
aviso no video da pagina de download e mostrar os dois cliques.

## O nome do produto

O codigo usa **AutoTrader**, que e um nome provisorio que eu escolhi para poder trabalhar. Trocar
e barato enquanto nao vendeu: o nome esta em `NOME_PRODUTO`, em `app/autotrader/__init__.py`, e no
`instalador/autotrader.iss`. Depois de vendido, trocar o nome muda a pasta `%APPDATA%\AutoTrader`
onde ficam os robos dos clientes, entao decida antes do primeiro cliente.
