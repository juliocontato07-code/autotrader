// Conversa com o servidor local. Tudo passa por aqui, com o token que a pagina recebeu.
(function () {
  "use strict";

  function url(caminho) { return caminho; }

  async function pedir(caminho, opcoes) {
    opcoes = opcoes || {};
    const cfg = {
      method: opcoes.metodo || "GET",
      headers: { "x-token": window.AT_TOKEN },
    };
    if (opcoes.corpo !== undefined) {
      cfg.headers["Content-Type"] = "application/json";
      cfg.body = JSON.stringify(opcoes.corpo);
    }
    let r;
    try {
      r = await fetch(url(caminho), cfg);
    } catch (e) {
      throw new Error("o programa parou de responder. Feche e abra o AutoTrader.");
    }
    const bruto = await r.text();
    if (opcoes.texto) {
      if (!r.ok) throw new Error(bruto || ("erro " + r.status));
      return bruto;
    }
    let d;
    try { d = bruto ? JSON.parse(bruto) : {}; }
    catch (e) { throw new Error("resposta estranha do programa."); }
    if (!r.ok && d.erro) { const e = new Error(d.erro); e.dados = d; throw e; }
    if (!r.ok) { const e = new Error("erro " + r.status); e.dados = d; throw e; }
    return d;
  }

  window.API = {
    estado: () => pedir("/api/estado"),
    contas: () => pedir("/api/contas"),
    criarRobo: (c) => pedir("/api/robos", { metodo: "POST", corpo: c }),
    ligar: (id, ligado, fechar) => pedir(`/api/robos/${id}/ligar`,
      { metodo: "POST", corpo: { ligado: ligado, fechar_ao_desligar: fechar } }),
    valor: (id, v) => pedir(`/api/robos/${id}/valor`,
      { metodo: "POST", corpo: { valor_alocado: v } }),
    nome: (id, n) => pedir(`/api/robos/${id}/nome`, { metodo: "POST", corpo: { nome: n } }),
    paraReal: (id, c) => pedir(`/api/robos/${id}/para_real`, { metodo: "POST", corpo: c }),
    versaoExecutor: (id, v) => pedir(`/api/robos/${id}/versao_executor`,
      { metodo: "POST", corpo: { versao: v } }),
    apagar: (id) => pedir(`/api/robos/${id}`, { metodo: "DELETE" }),
    estrategia: (id) => pedir(`/api/robos/${id}/estrategia`),
    prompt: () => pedir("/api/prompt", { texto: true }),
    exemplos: () => pedir("/api/exemplos"),
    exemplo: (arq) => pedir(`/api/exemplos/${arq}`),
    importar: (texto) => pedir("/api/importar", { metodo: "POST", corpo: { texto: texto } }),
    conversas: () => pedir("/api/conversas"),
    novaConversa: (modo) => pedir("/api/conversas", { metodo: "POST", corpo: { modo: modo } }),
    conversa: (id) => pedir(`/api/conversas/${id}`),
    apagarConversa: (id) => pedir(`/api/conversas/${id}`, { metodo: "DELETE" }),
    mensagem: (id, texto) => pedir(`/api/conversas/${id}/mensagem`,
      { metodo: "POST", corpo: { texto: texto } }),
    config: () => pedir("/api/config"),
    gravarConfig: (mudancas) => pedir("/api/config", { metodo: "POST", corpo: { mudancas: mudancas } }),
    salvarChave: (chave) => pedir("/api/ia/chave", { metodo: "POST", corpo: { chave: chave } }),
    modelos: () => pedir("/api/ia/modelos"),
    passos: (id) => pedir(`/api/robos/${id}/passos`),
    instalacoes: () => pedir("/api/mt5/instalacoes"),
    instalarMT5: () => pedir("/api/mt5/instalar", { metodo: "POST" }),
    procurarAtualizacao: () => pedir("/api/atualizacao/procurar", { metodo: "POST" }),
    baixarAtualizacao: () => pedir("/api/atualizacao/baixar", { metodo: "POST" }),
    instalarAtualizacao: () => pedir("/api/atualizacao/instalar", { metodo: "POST" }),
  };
})();
