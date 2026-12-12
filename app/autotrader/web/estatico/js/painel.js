// O painel: estado, atualizacao e os cliques.
(function () {
  "use strict";

  const E = {
    estado: null,
    tipo: "demo",           // aba atual
    conta: null,            // chave da conta escolhida
    destaque: null,
    estrategiaPronta: null, // estrategia validada esperando nome e valor
    conversaId: null,
    pensando: false,
    pararPolling: false,
  };

  const $ = (s) => document.querySelector(s);
  const el = (id) => document.getElementById(id);

  function toast(msg, ruim) {
    const t = el("toast");
    t.textContent = msg;
    t.className = "toast mostra" + (ruim ? " ruim" : "");
    clearTimeout(t._t);
    t._t = setTimeout(() => { t.className = "toast"; }, 4200);
  }

  function contasDoTipo(tipo) {
    return ((E.estado && E.estado.contas) || []).filter(c => (tipo === "demo") === !!c.demo);
  }
  function contaAtual() {
    return ((E.estado && E.estado.contas) || []).find(c => c.chave === E.conta) || null;
  }
  function robosVisiveis() {
    const todos = (E.estado && E.estado.robos) || [];
    if (E.conta) return todos.filter(r => r.conta_chave === E.conta);
    return todos.filter(r => (E.tipo === "demo") === !!r.demo);
  }

  // ------------------------------------------------------------- desenhar
  function pintar() {
    if (!E.estado) return;
    document.getElementById("app").classList.remove("carregando");

    // abas e seletores de conta
    ["demo", "real"].forEach(function (tipo) {
      const aba = document.querySelector(`.aba[data-tipo="${tipo}"]`);
      aba.classList.toggle("ativa", E.tipo === tipo);
      const sel = el("contas-" + tipo);
      const lista = contasDoTipo(tipo);
      const antes = sel.value;
      sel.innerHTML = lista.length
        ? lista.map(c => `<option value="${Telas.esc(c.chave)}">${Telas.esc(c.corretora || c.servidor)} &middot; ${c.login}</option>`).join("")
        : `<option value="">nenhuma conta ${tipo} vista ainda</option>`;
      if (lista.some(c => c.chave === antes)) sel.value = antes;
      if (E.tipo === tipo) {
        if (!lista.some(c => c.chave === E.conta)) E.conta = lista.length ? lista[0].chave : null;
        sel.value = E.conta || "";
      }
    });

    const c = contaAtual();
    el("conta-atual").textContent = c
      ? `${c.corretora || c.servidor} · conta ${c.login} · ${c.demo ? "demo" : "real"}`
      : "nenhuma conta deste tipo foi vista ainda";
    el("conta-saldo").textContent = c && c.saldo !== null && c.saldo !== undefined
      ? `saldo ${Telas.dinheiro(c.saldo, c.moeda)}` + (c.livre !== null && c.livre !== undefined ? ` · livre ${Telas.dinheiro(c.livre)}` : "")
      : "";

    const robos = robosVisiveis();
    let total = 0, lucro = 0;
    robos.forEach(r => { total += Number(r.patrimonio || 0); lucro += Number(r.lucro_vida || 0); });
    el("placar-total").textContent = Telas.dinheiro(total, c ? c.moeda : "");
    const pl = el("placar-lucro");
    pl.textContent = (lucro >= 0 ? "+" : "") + lucro.toFixed(2) + " desde o inicio";
    pl.className = "placar-lucro " + (lucro >= 0 ? "positivo" : "negativo");

    const baias = Escritorio.MAX_BAIAS;
    el("contador").textContent = robos.length > baias
      ? `${robos.length} (o escritorio mostra ${baias})`
      : `${robos.length}`;
    pintarLista(robos, c);
    pintarSemaforo();
    pintarAvisos();
    Escritorio.desenhar(robos, E.destaque, c ? c.moeda : "");
  }

  function pintarLista(robos, conta) {
    const alvo = el("lista-robos");
    if (!robos.length) {
      alvo.innerHTML = `<p class="vazio">nenhum robo nesta conta ainda.<br>Clique em "Criar estrategia".</p>`;
      return;
    }
    const moeda = conta ? conta.moeda : "";
    alvo.innerHTML = robos.map(function (r) {
      const classe = r.morto ? "morto" : (r.ligado ? "ligado" : "desligado");
      const pino = r.morto ? `<span class="pino parado">parou</span>`
        : r.ligado
          ? (r.executor_vivo ? `<span class="pino on">operando</span>` : `<span class="pino parado">sem executor</span>`)
          : `<span class="pino off">desligado</span>`;
      return `<div class="cartao ${classe}" data-acao="ficha" data-id="${r.id}">
        <div class="cartao-topo">
          <span class="cartao-nome">${Telas.esc(r.nome)}</span>${pino}
          <span class="cartao-ativo">${Telas.esc(r.ativo)} ${Telas.esc(r.timeframe)}</span>
        </div>
        <div class="cartao-saldo">${Telas.dinheiro(r.saldo, moeda)}</div>
        <div class="cartao-linha">
          <span>hoje ${Number(r.lucro_dia || 0) >= 0 ? "+" : ""}${Number(r.lucro_dia || 0).toFixed(2)}</span>
          <span>total ${Number(r.lucro_vida || 0) >= 0 ? "+" : ""}${Number(r.lucro_vida || 0).toFixed(2)}</span>
          <span>${r.posicoes || 0} posicao(oes)</span>
        </div>
      </div>`;
    }).join("");
  }

  // Semaforo permanente: sempre visivel, mesmo com zero robos. E o que responde
  // "esta funcionando?" sem o cliente ter que ir conferir no MetaTrader.
  function pintarSemaforo() {
    const d = E.estado.diagnostico;
    const alvo = document.getElementById("semaforo");
    if (!alvo) return;
    if (!d || !d.itens) { alvo.innerHTML = ""; return; }
    alvo.className = "semaforo" + (d.tudo_ok ? " tudo-ok" : "");
    alvo.innerHTML = d.itens.map(function (i) {
      return `<div class="luz-item luz-${i.luz}" title="${Telas.esc(i.texto)}">
          <span class="bolinha"></span>
          <span class="luz-rotulo">${Telas.esc(i.rotulo)}</span>
          <span class="luz-texto">${Telas.esc(i.texto)}</span>
        </div>`;
    }).join("");
  }

  function pintarAvisos() {
    const avisos = [];
    const s = E.estado;
    if (s.pausa && s.pausa.pausado) {
      avisos.push({ texto: `Atualizando o programa: nenhuma operacao nova sera aberta agora. As operacoes abertas continuam. ${s.pausa.motivo || ""}` });
    }
    if (s.algo_trading_desligado_em_algum) {
      avisos.push({
        grave: true,
        texto: "O Algo Trading esta desligado no MetaTrader 5. Enquanto estiver assim, nenhum robo opera. Ligue no botao Algo Trading da barra do MetaTrader, nas contas demo e real.",
      });
    }
    const att = s.atualizacao || {};
    if (att.nova) {
      avisos.push({
        texto: att.baixada
          ? `Versao ${att.nova.versao} baixada e pronta. Instale quando quiser: durante a instalacao nenhuma operacao nova e aberta.`
          : `Versao ${att.nova.versao} disponivel. Baixar nao para nada: seus robos seguem operando.`,
        botao: att.baixada ? "Instalar" : "Ver",
      });
    }
    if (s.erro_contas) {
      avisos.push({ texto: "Nao consegui ler a conta aberta no MetaTrader 5: " + s.erro_contas });
    }
    const semExecutor = (s.robos || []).filter(r => r.ligado && !r.executor_vivo);
    if (semExecutor.length) {
      avisos.push({
        grave: true,
        texto: `${semExecutor.length} robo(s) ligado(s) sem o executor rodando no MetaTrader 5. Abra o MetaTrader da conta e deixe o grafico do robo aberto.`,
      });
    }
    el("avisos").innerHTML = avisos.map(a =>
      `<div class="aviso ${a.grave ? "grave" : ""}">${Telas.esc(a.texto)}
        ${a.botao ? `<button class="bt bt-pequeno" data-acao="atualizacao">${Telas.esc(a.botao)}</button>` : ""}
      </div>`).join("");
  }

  // ------------------------------------------------------------- dados
  async function recarregar() {
    try {
      E.estado = await API.estado();
      pintar();
    } catch (e) {
      toast(e.message, true);
    }
  }

  function robo(id) { return ((E.estado && E.estado.robos) || []).find(r => r.id === id); }

  // ------------------------------------------------------------- acoes
  const ACOES = {
    aba: function (valor) {
      E.tipo = valor;
      const lista = contasDoTipo(valor);
      E.conta = lista.length ? lista[0].chave : null;
      pintar();
    },

    ficha: function (_v, id) {
      const r = robo(id);
      if (!r) return;
      E.destaque = id;
      Telas.ficha(r, E.estado);
      pintar();
    },

    ligar: function (_v, id) {
      const r = robo(id);
      if (!r) return;
      Telas.ligarRobo(r, contaAtual());
    },

    "confirmar-ligar": async function (_v, id) {
      const v = Number((el("valor-ligar") || {}).value);
      try {
        if (v > 0) await API.valor(id, v);
        await API.ligar(id, true);
        Telas.fechar();
        await recarregar();
        toast("robo ligado");
      } catch (e) {
        el("erro-ligar").innerHTML = Telas.erroCaixa(e.message);
      }
    },

    desligar: async function (_v, id) {
      const fechar = (el("fechar-ao-desligar") || {}).checked;
      try {
        await API.ligar(id, false, !!fechar);
        Telas.fechar();
        await recarregar();
        toast(fechar ? "robo desligado; fechando as posicoes" : "robo desligado");
      } catch (e) { toast(e.message, true); }
    },

    "mudar-valor": function (_v, id) {
      const r = robo(id);
      const atual = r ? r.valor_alocado : 0;
      const novo = prompt("Qual valor este robo pode usar?", atual);
      if (novo === null) return;
      API.valor(id, Number(novo))
        .then(() => { Telas.fechar(); return recarregar(); })
        .then(() => toast("valor mudado"))
        .catch(e => toast(e.message, true));
    },

    renomear: function (_v, id) {
      const r = robo(id);
      const novo = prompt("Novo nome do robo:", r ? r.nome : "");
      if (novo === null) return;
      API.nome(id, novo)
        .then(() => { Telas.fechar(); return recarregar(); })
        .then(() => toast("nome mudado"))
        .catch(e => toast(e.message, true));
    },

    apagar: function (_v, id) {
      const r = robo(id);
      if (!r) return;
      if (!confirm(`Apagar o robo "${r.nome}"? O historico dele sai do painel. As posicoes abertas na corretora nao se fecham por isso.`)) return;
      API.apagar(id)
        .then(() => { Telas.fechar(); return recarregar(); })
        .then(() => toast("robo apagado"))
        .catch(e => toast(e.message, true));
    },

    "ver-estrategia": async function (_v, id) {
      try {
        const d = await API.estrategia(id);
        Telas.verEstrategia(robo(id), d.estrategia);
      } catch (e) { toast(e.message, true); }
    },

    "para-real": function (_v, id) {
      const reais = contasDoTipo("real");
      if (!reais.length) { toast("nenhuma conta real foi vista ainda", true); return; }
      Telas.paraReal(robo(id), reais);
    },

    "confirmar-para-real": async function (_v, id) {
      const chave = (el("real-conta") || {}).value || "";
      const [login, servidor] = chave.split("@");
      try {
        await API.paraReal(id, {
          conta_login: Number(login), conta_servidor: servidor,
          valor_alocado: Number((el("real-valor") || {}).value),
          nome: (el("real-nome") || {}).value,
        });
        Telas.fechar();
        E.tipo = "real";
        E.conta = chave;
        await recarregar();
        toast("robo criado na conta real, desligado. Ligue quando quiser.");
      } catch (e) {
        el("erro-real").innerHTML = Telas.erroCaixa(e.message);
      }
    },

    // ---------- criador ----------
    "criar-estrategia": function () {
      Telas.portas(!!(E.estado && E.estado.config && E.estado.config.ia && E.estado.config.ia.tem_chave));
    },

    "outra-ia": function () { Telas.outraIA(); },

    "usar-exemplo": async function (_v, arquivo) {
      try {
        const d = await API.exemplo(arquivo);
        E.estrategiaPronta = d.estrategia;
        E.conversaId = null;
        Telas.pedirNome(d.estrategia.nome, (E.estado.contas || []), E.tipo);
      } catch (e) { toast(e.message, true); }
    },

    "copiar-prompt": async function () {
      try {
        const texto = await API.prompt();
        await copiar(texto);
        toast("prompt copiado: cole na IA que voce usa");
      } catch (e) { toast(e.message, true); }
    },

    importar: async function () {
      const texto = (el("json-importar") || {}).value || "";
      const alvo = el("resultado-importar");
      alvo.innerHTML = `<p class="pensando">conferindo...</p>`;
      try {
        const d = await API.importar(texto);
        if (!d.ok) {
          alvo.innerHTML = Telas.erroCaixa("Esta estrategia nao passou na conferencia:", d.erros);
          return;
        }
        E.estrategiaPronta = d.estrategia;
        let html = `<div class="ok-caixa">Estrategia conferida: "${Telas.esc(d.estrategia.nome)}" em ${Telas.esc(d.estrategia.ativo)} ${Telas.esc(d.estrategia.timeframe)}.</div>`;
        if (d.avisos && d.avisos.length) {
          html += `<div class="aviso-caixa">Avisos:<ul>${d.avisos.map(a => `<li>${Telas.esc(a.mensagem)}</li>`).join("")}</ul></div>`;
        }
        alvo.innerHTML = html;
        Telas.pedirNome(d.estrategia.nome, (E.estado.contas || []), E.tipo, d.avisos);
      } catch (e) {
        alvo.innerHTML = Telas.erroCaixa(e.message, (e.dados || {}).erros);
      }
    },

    "confirmar-novo-robo": async function () {
      if (!E.estrategiaPronta) { toast("nenhuma estrategia conferida", true); return; }
      const chave = (el("nova-conta") || {}).value || "";
      const [login, servidor] = chave.split("@");
      if (!login) { el("erro-novo").innerHTML = Telas.erroCaixa("Escolha a conta onde o robo vai morar."); return; }
      try {
        const d = await API.criarRobo({
          nome: (el("novo-nome") || {}).value,
          estrategia: E.estrategiaPronta,
          conta_login: Number(login),
          conta_servidor: servidor,
          demo: !!((E.estado.contas || []).find(c => c.chave === chave) || {}).demo,
          valor_alocado: Number((el("novo-valor") || {}).value),
          conversa_id: E.conversaId,
        });
        E.estrategiaPronta = null;
        Telas.fechar();
        E.conta = chave;
        E.tipo = d.robo.demo ? "demo" : "real";
        E.destaque = d.robo.id;
        await recarregar();
        toast(`robo "${d.robo.nome}" criado e desligado. Clique nele para ligar.`);
      } catch (e) {
        el("erro-novo").innerHTML = Telas.erroCaixa(e.message);
      }
    },

    // ---------- chat ----------
    "novo-chat": async function () {
      try {
        const d = await API.novaConversa("gemini");
        E.conversaId = d.conversa.id;
        Telas.chat(d.conversa, false, "");
      } catch (e) { toast(e.message, true); }
    },

    conversas: async function () {
      try { Telas.conversas((await API.conversas()).conversas); }
      catch (e) { toast(e.message, true); }
    },

    "abrir-conversa": async function (_v, id) {
      try {
        const d = await API.conversa(id);
        E.conversaId = id;
        Telas.chat(d.conversa, false, "");
      } catch (e) { toast(e.message, true); }
    },

    "apagar-conversa": async function (_v, id) {
      if (!confirm("Apagar esta conversa? Os robos que ja nasceram dela continuam.")) return;
      try {
        await API.apagarConversa(id);
        if (E.conversaId === id) E.conversaId = null;
        ACOES.conversas();
      } catch (e) { toast(e.message, true); }
    },

    "chat-enviar": async function (_v, id) {
      const t = el("chat-texto");
      const texto = (t || {}).value || "";
      if (!texto.trim()) return;
      let conversa;
      try { conversa = (await API.conversa(id)).conversa; } catch (e) { toast(e.message, true); return; }
      conversa.mensagens.push({ papel: "cliente", texto: texto, em: 0 });
      Telas.chat(conversa, true, "");
      try {
        const d = await API.mensagem(id, texto);
        Telas.chat(d.conversa, false, "");
      } catch (e) {
        const c = (e.dados && e.dados.conversa) || conversa;
        Telas.chat(c, false, e.message);
      }
    },

    "enviar-estrategia": async function (_v, id) {
      const alvo = el("resultado-enviar");
      alvo.innerHTML = `<p class="pensando">procurando a estrategia na conversa...</p>`;
      try {
        const conversa = (await API.conversa(id)).conversa;
        const falas = (conversa.mensagens || []).filter(m => m.papel === "ia");
        if (!falas.length) {
          alvo.innerHTML = Telas.erroCaixa("A conversa ainda nao tem resposta do assistente.");
          return;
        }
        // da ultima para a primeira: a estrategia boa e a mais recente
        for (let i = falas.length - 1; i >= 0; i--) {
          const d = await API.importar(falas[i].texto);
          if (d.ok) {
            E.estrategiaPronta = d.estrategia;
            alvo.innerHTML = `<div class="ok-caixa">Estrategia conferida: "${Telas.esc(d.estrategia.nome)}".</div>`;
            Telas.pedirNome(d.estrategia.nome, (E.estado.contas || []), E.tipo, d.avisos);
            return;
          }
          if (i === falas.length - 1) var primeiroErro = d;
        }
        alvo.innerHTML = Telas.erroCaixa(
          "A ultima estrategia da conversa nao passou na conferencia. Copie os erros abaixo e peca ao assistente para corrigir.",
          (primeiroErro || {}).erros);
      } catch (e) {
        alvo.innerHTML = Telas.erroCaixa(e.message);
      }
    },

    // ---------- config ----------
    config: async function () {
      try { Telas.config((await API.config()).config, null); }
      catch (e) { toast(e.message, true); }
    },

    "salvar-chave": async function () {
      const chave = (el("chave-ia") || {}).value || "";
      const modelo = (el("modelo-ia") || {}).value || "";
      const alvo = el("erro-config");
      alvo.innerHTML = `<p class="pensando">conferindo a chave com o Google...</p>`;
      try {
        if (modelo) await API.gravarConfig({ "ia.modelo": modelo });
        if (chave.trim()) await API.salvarChave(chave.trim());
        alvo.innerHTML = `<div class="ok-caixa">Pronto. Agora pode conversar com o criador de estrategias.</div>`;
        await recarregar();
      } catch (e) {
        alvo.innerHTML = Telas.erroCaixa(e.message);
      }
    },

    "apagar-chave": async function () {
      if (!confirm("Apagar a sua chave deste computador?")) return;
      try {
        await API.salvarChave("");
        toast("chave apagada");
        ACOES.config();
        await recarregar();
      } catch (e) { toast(e.message, true); }
    },

    "listar-modelos": async function () {
      const alvo = el("erro-config");
      alvo.innerHTML = `<p class="pensando">perguntando ao Google...</p>`;
      try {
        const d = await API.modelos();
        const cfg = (await API.config()).config;
        Telas.config(cfg, d.modelos);
      } catch (e) { alvo.innerHTML = Telas.erroCaixa(e.message); }
    },

    "salvar-avisos": async function () {
      try {
        await API.gravarConfig({ "atualizacao.checar": !!(el("checar-atualizacao") || {}).checked });
        toast("salvo");
        Telas.fechar();
      } catch (e) { toast(e.message, true); }
    },

    passos: async function (_v, id) {
      try {
        const d = await API.passos(id);
        Telas.passos(robo(id), d.passos);
      } catch (e) { toast(e.message, true); }
    },

    "copiar-id": async function (_v, id) {
      await copiar(id);
      toast("Id copiado: " + id);
    },

    "instalar-mt5": async function () {
      const alvo = el("resultado-passos");
      if (alvo) alvo.innerHTML = `<p class="pensando">copiando o executor...</p>`;
      try {
        const d = await API.instalarMT5();
        const linhas = (d.resultados || []).map(r => r.erro
          ? `<li>${Telas.esc(r.erro)}</li>`
          : `<li>${Telas.esc(r.pasta)}: ${r.copiados.length ? Telas.esc(r.copiados.join(", ")) : "ja estava instalado"}</li>`);
        if (alvo) {
          alvo.innerHTML = linhas.length
            ? `<div class="${d.ok ? "ok-caixa" : "erro-caixa"}"><ul>${linhas.join("")}</ul></div>`
            : Telas.erroCaixa("nenhuma instalacao do MetaTrader 5 foi encontrada nesta maquina.");
        }
      } catch (e) {
        if (alvo) alvo.innerHTML = Telas.erroCaixa(e.message);
      }
    },

    atualizacao: async function () {
      Telas.atualizacao({ versao_atual: (E.estado || {}).versao || "", nova: null, baixada: false,
                          erro: "" });
      try {
        const d = await API.procurarAtualizacao();
        Telas.atualizacao(d);
      } catch (e) {
        Telas.atualizacao({ versao_atual: (E.estado || {}).versao || "", nova: null,
                            baixada: false, erro: e.message });
      }
    },

    "baixar-atualizacao": async function () {
      const alvo = el("resultado-atualizacao");
      alvo.innerHTML = `<p class="pensando">baixando... pode deixar aberto, nada para por causa disso.</p>`;
      try {
        const d = await API.baixarAtualizacao();
        Telas.atualizacao(d);
        toast("baixado. Instale quando quiser.");
      } catch (e) { alvo.innerHTML = Telas.erroCaixa(e.message); }
    },

    "instalar-atualizacao": async function () {
      if (!confirm("Durante a instalacao nenhuma operacao nova sera aberta. As operacoes abertas continuam. Instalar agora?")) return;
      const alvo = el("resultado-atualizacao");
      alvo.innerHTML = `<p class="pensando">instalando...</p>`;
      try {
        await API.instalarAtualizacao();
        alvo.innerHTML = `<div class="ok-caixa">O instalador abriu. Quando terminar, abra o AutoTrader de novo.</div>`;
      } catch (e) { alvo.innerHTML = Telas.erroCaixa(e.message); }
    },

    "fechar-modal": function () { Telas.fechar(); E.destaque = null; pintar(); },
  };

  async function copiar(texto) {
    if (navigator.clipboard && window.isSecureContext) {
      try { await navigator.clipboard.writeText(texto); return; } catch (e) { /* cai no modo velho */ }
    }
    const a = document.createElement("textarea");
    a.value = texto;
    a.style.position = "fixed";
    a.style.opacity = "0";
    document.body.appendChild(a);
    a.select();
    try { document.execCommand("copy"); } finally { document.body.removeChild(a); }
  }

  // ------------------------------------------------------------- eventos
  document.addEventListener("click", function (ev) {
    const alvo = ev.target.closest("[data-acao]");
    if (!alvo) return;
    const acao = alvo.getAttribute("data-acao");
    const fn = ACOES[acao];
    if (!fn) return;
    ev.preventDefault();
    fn(alvo.getAttribute("data-valor"), alvo.getAttribute("data-id"));
  });

  document.addEventListener("change", function (ev) {
    if (ev.target.classList.contains("aba-contas")) {
      const tipo = ev.target.id === "contas-real" ? "real" : "demo";
      E.tipo = tipo;
      E.conta = ev.target.value || null;
      pintar();
    }
  });

  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") { Telas.fechar(); E.destaque = null; pintar(); }
    if (ev.key === "Enter" && (ev.ctrlKey || ev.metaKey)) {
      const b = document.querySelector('[data-acao="chat-enviar"]');
      if (b && !b.disabled) b.click();
    }
  });

  const canvas = document.getElementById("escritorio");
  canvas.addEventListener("click", function (ev) {
    const c = Escritorio.emQue(ev.clientX, ev.clientY);
    if (c) ACOES.ficha(null, c.id);
  });
  canvas.addEventListener("mousemove", function (ev) {
    const c = Escritorio.emQue(ev.clientX, ev.clientY);
    const dica = el("dica");
    if (!c) { dica.style.display = "none"; canvas.style.cursor = "default"; return; }
    const r = robo(c.id);
    if (!r) { dica.style.display = "none"; return; }
    dica.textContent = `${r.nome}\n${r.ativo} ${r.timeframe}\n${Telas.dinheiro(r.saldo)}`;
    dica.style.display = "block";
    const caixa = canvas.getBoundingClientRect();
    dica.style.left = Math.min(caixa.width - 130, ev.clientX - caixa.left + 12) + "px";
    dica.style.top = Math.max(0, ev.clientY - caixa.top - 40) + "px";
    canvas.style.cursor = "pointer";
  });
  canvas.addEventListener("mouseleave", function () { el("dica").style.display = "none"; });

  // ------------------------------------------------------------- comeco
  Escritorio.iniciar(canvas);
  recarregar();
  setInterval(function () {
    if (E.pararPolling) return;
    if (!modalAberto()) recarregar();
  }, 3000);

  // Animacao do escritorio. Fica parada enquanto um modal esta aberto ou a aba esta em
  // segundo plano: repintar o canvas atras de uma janela de decisao so gasta bateria.
  setInterval(function () {
    if (document.hidden || modalAberto()) return;
    Escritorio.animar();
  }, 320);

  function modalAberto() {
    return !document.getElementById("modal").classList.contains("escondido");
  }

  window.AT = E;   // para olhar o estado no console, se precisar
})();
