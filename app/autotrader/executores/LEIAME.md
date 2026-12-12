# Executores compilados

Esta pasta recebe os `.ex5` do operador oficial, um por versao:

    Executor_v1.ex5
    Executor_v2.ex5
    ...

Eles nao ficam no repositorio: sao gerados pelo GitHub Actions (`.github/workflows/mql5.yml`), que
compila com o MetaEditor de verdade numa maquina Windows, e entram aqui na hora de montar o
instalador (`.github/workflows/release.yml`).

Por que varias versoes convivem: cada robo fica preso a versao do executor com que nasceu. Uma
atualizacao do programa nunca muda o robo de ninguem; quem quiser a correcao clica no botao do
proprio robo. Por isso nenhum arquivo daqui pode ser apagado numa atualizacao.
