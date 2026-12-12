// As telas que abrem em janela: ficha do robo, criador de estrategias, chat, importacao, config.
(function () {
  "use strict";

  const modal = () => document.getElementById("modal");
  const corpo = () => document.getElementById("modal-corpo");

  function abrir(html) {
    corpo().innerHTML = html;
    modal().classList.remove("escondido");
  }
  function fechar() {
    modal().classList.add("escondido");
    corpo().innerHTML = "";
  }
  function esc(s) {
    return String(s === null || s === undefined ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
  function dinheiro(v, moeda) {
    const n = Number(v);
    if (!isFinite(n)) return "--";
    return n.toFixed(2) + (moeda ? " " + moeda : "");
  }
  function sinal(v) {
    const n = Number(v) || 0;
    const cls = n >= 0 ? "positivo" : "negativo";
    return `<b class="${cls}">${n >= 0 ? "+" : ""}${n.toFixed(2)}</b>`;
  }
  function erroCaixa(texto, erros) {
    let html = `<div class="erro-caixa">${esc(texto)}`;
    if (erros && erros.length) {
      html += "<ul>" + erros.map(e => `<li>${esc(e.campo)}: ${esc(e.mensagem)}</li>`).join("") + "</ul>";
    }
    return html + "</div>";
  }

  // ---------------------------------------------------------------- ficha do robo
  function ficha(robo, estado) {
    const conta = (estado.contas || []).find(c => c.chave === robo.conta_chave) || {};
    const moeda = conta.moeda || "";
    const vivo = robo.executor_vivo;
    const reais = (estado.contas || []).filter(c => !c.demo);
    const html = `
      <h3>${esc(robo.nome)}</h3>
      <p class="sub">${esc(robo.ativo)} &middot; ${esc(robo.timeframe)} &middot;
        ${robo.demo ? "conta demo" : "conta real"} ${esc(robo.conta_chave)} &middot;
        estrategia "${esc(robo.estrategia_nome)}" &middot; executor v${esc(robo.versao_executor)}</p>

      ${robo.morto ? erroCaixa("Este robo se desligou sozinho: " + (robo.bloqueio || "limite atingido") + ". Para voltar a operar, ligue de novo.") : ""}
      ${!vivo ? `<div class="erro-caixa">O executor deste robo nao esta rodando no MetaTrader 5.
        ${esc(robo.bloqueio || "")}
        <div class="acoes"><button class="bt bt-pequeno" data-acao="passos" data-id="${robo.id}">
          Ver como por este robo para rodar</button></div></div>` : ""}

      <div class="grade2">
        <div>
          <div class="info"><span>Valor alocado</span><b>${dinheiro(robo.valor_alocado, moeda)}</b></div>
          <div class="info"><span>Saldo do robo</span><b>${dinheiro(robo.saldo, moeda)}</b></div>
          <div class="info"><span>Com posicao aberta</span><b>${dinheiro(robo.patrimonio, moeda)}</b></div>
          <div class="info"><span>Posicoes abertas</span><b>${robo.posicoes || 0}</b></div>
        </div>
        <div>
          <div class="info"><span>Resultado desde o inicio</span>${sinal(robo.lucro_vida)}</div>
          <div class="info"><span>Resultado de hoje</span>${sinal(robo.lucro_dia)}</div>
          <div class="info"><span>Em aberto agora</span>${sinal(robo.lucro_aberto)}</div>
          <div class="info"><span>Situacao</span><b>${robo.ligado ? (vivo ? "operando" : "ligado, esperando o executor") : "desligado"}</b></div>
        </div>
      </div>

      ${robo.bloqueio && !robo.morto && vivo ? `<div class="erro-caixa">Agora nao abre posicao: ${esc(robo.bloqueio)}</div>` : ""}

      <div class="acoes">
        <button class="bt ${robo.ligado ? "" : "bt-principal"}" data-acao="${robo.ligado ? "desligar" : "ligar"}" data-id="${robo.id}">
          ${robo.ligado ? "Desligar robo" : "Ligar robo"}</button>
        <button class="bt" data-acao="mudar-valor" data-id="${robo.id}">Mudar valor</button>
        <button class="bt" data-acao="renomear" data-id="${robo.id}">Renomear</button>
        <button class="bt" data-acao="ver-estrategia" data-id="${robo.id}">Ver estrategia</button>
        <button class="bt" data-acao="passos" data-id="${robo.id}">Como por para rodar</button>
        ${robo.demo && reais.length ? `<button class="bt" data-acao="para-real" data-id="${robo.id}">Enviar para conta real</button>` : ""}
        <button class="bt bt-perigo espaco" data-acao="apagar" data-id="${robo.id}">Apagar</button>
      </div>
      ${robo.ligado ? `<p class="passos">Ao desligar, as posicoes abertas continuam com stop e alvo na corretora.
        Marque abaixo se quiser que o robo feche tudo ao desligar.</p>
        <label class="campo"><span>&nbsp;</span>
        <label><input type="checkbox" id="fechar-ao-desligar" ${robo.fechar_ao_desligar ? "checked" : ""}>
        fechar as posicoes quando eu desligar</label></label>` : ""}
    `;
    abrir(html);
  }

  // ---------------------------------------------------------------- ligar robo
  function ligarRobo(robo, conta) {
    const livre = conta && (conta.livre !== null && conta.livre !== undefined ? conta.livre : conta.saldo);
    abrir(`
      <h3>Ligar ${esc(robo.nome)}</h3>
      <p class="sub">O robo so comeca a operar depois que voce confirmar aqui.</p>
      <label class="campo"><span>Valor que este robo pode usar${conta && conta.moeda ? " (" + esc(conta.moeda) + ")" : ""}</span>
        <input type="number" id="valor-ligar" step="0.01" min="0.01" value="${robo.valor_alocado}"></label>
      ${livre !== null && livre !== undefined ? `<p class="sub">Disponivel na conta: ${dinheiro(livre, conta.moeda)}</p>` : ""}
      <p class="passos">Esse valor e a base de tudo: o lote por risco, a perda maxima do dia e o
        drawdown que desliga o robo saem dele.</p>
      <div class="acoes">
        <button class="bt bt-principal" data-acao="confirmar-ligar" data-id="${robo.id}">Ligar agora</button>
        <button class="bt" data-acao="fechar-modal">Cancelar</button>
      </div>
      <div id="erro-ligar"></div>
    `);
    setTimeout(() => { const e = document.getElementById("valor-ligar"); if (e) { e.focus(); e.select(); } }, 30);
  }

  // ---------------------------------------------------------------- nome e valor
  function pedirNome(estrategiaNome, contas, tipo, avisos) {
    const lista = contas.filter(c => (tipo === "demo") === !!c.demo);
    // avisos da importacao: o cliente merece saber se o texto dele precisou de conserto
    const recado = (avisos && avisos.length)
      ? `<div class="aviso-caixa">A importacao ajustou o texto:<ul>${avisos.map(
          a => `<li>${esc(a.mensagem || a)}</li>`).join("")}</ul></div>`
      : "";
    abrir(`
      <h3>Novo robo</h3>
      <p class="sub">Estrategia "${esc(estrategiaNome)}". Da um nome ao robo e diz com quanto ele trabalha.</p>
      ${recado}
      <label class="campo"><span>Nome do robo</span>
        <input type="text" id="novo-nome" maxlength="40" placeholder="${esc(estrategiaNome)}" value="${esc(estrategiaNome)}"></label>
      <label class="campo"><span>Conta</span>
        <select id="nova-conta">
          ${lista.map(c => `<option value="${esc(c.chave)}">${esc(c.corretora || c.servidor)} &middot; ${c.login} ${c.demo ? "(demo)" : "(real)"} ${c.saldo !== null && c.saldo !== undefined ? "&middot; " + dinheiro(c.saldo, c.moeda) : ""}</option>`).join("")}
        </select></label>
      <label class="campo"><span>Valor que este robo pode usar</span>
        <input type="number" id="novo-valor" step="0.01" min="0.01" placeholder="100.00"></label>
      <p class="passos">Comece na conta demo. Quando a estrategia provar que faz o que voce espera,
        mande o robo para a conta real com um clique.</p>
      <div class="acoes">
        <button class="bt bt-principal" data-acao="confirmar-novo-robo">Criar robo</button>
        <button class="bt" data-acao="fechar-modal">Cancelar</button>
      </div>
      <div id="erro-novo"></div>
    `);
  }

  function paraReal(robo, contasReais) {
    abrir(`
      <h3>Enviar ${esc(robo.nome)} para a conta real</h3>
      <p class="sub">Isso cria um robo novo na conta real com a mesma estrategia. O da demo continua
        como esta, com o historico dele. O novo comeca do zero.</p>
      <label class="campo"><span>Conta real</span>
        <select id="real-conta">
          ${contasReais.map(c => `<option value="${esc(c.chave)}">${esc(c.corretora || c.servidor)} &middot; ${c.login} ${c.saldo !== null && c.saldo !== undefined ? "&middot; " + dinheiro(c.saldo, c.moeda) : ""}</option>`).join("")}
        </select></label>
      <label class="campo"><span>Nome do robo na conta real</span>
        <input type="text" id="real-nome" maxlength="40" value="${esc(robo.nome)}"></label>
      <label class="campo"><span>Valor que ele pode usar</span>
        <input type="number" id="real-valor" step="0.01" min="0.01" placeholder="100.00"></label>
      <div class="acoes">
        <button class="bt bt-principal" data-acao="confirmar-para-real" data-id="${robo.id}">Criar na conta real</button>
        <button class="bt" data-acao="fechar-modal">Cancelar</button>
      </div>
      <div id="erro-real"></div>
    `);
  }

  // ---------------------------------------------------------------- criador: as duas portas
  function portas(temChave) {
    abrir(`
      <h3>Criar estrategia</h3>
      <p class="sub">Duas formas. As duas terminam igual: a estrategia e conferida campo por campo
        antes de virar robo.</p>
      <div class="portas">
        <div class="porta">
          <h4>Conversar aqui</h4>
          <p>Voce explica a ideia e o assistente monta o algoritmo: entrada, saida, risco e
            drawdown. Usa a sua chave gratuita do Google.</p>
          ${temChave ? "" : `<div class="erro-caixa">Falta cadastrar a sua chave do Google. E gratuita e leva dois minutos.</div>`}
          ${temChave
            ? `<button class="bt bt-principal" data-acao="novo-chat">Comecar conversa</button>`
            : `<button class="bt bt-principal" data-acao="config">Cadastrar minha chave</button>`}
          <button class="bt bt-pequeno" data-acao="conversas">Conversas salvas</button>
        </div>
        <div class="porta">
          <h4>Criar com outra IA</h4>
          <p>Copia um prompt pronto, cola na IA que voce ja usa, traz a resposta de volta e o
            programa cria o robo.</p>
          <div class="marcas">
            <span class="marca-ia">ChatGPT</span><span class="marca-ia">Claude</span>
            <span class="marca-ia">Gemini</span><span class="marca-ia">Copilot</span>
            <span class="marca-ia">DeepSeek</span><span class="marca-ia">Grok</span>
          </div>
          <button class="bt bt-principal" data-acao="outra-ia">Abrir</button>
        </div>
      </div>
      <h4 style="margin-bottom:4px">Comecar de um exemplo</h4>
      <p class="sub">Modelos classicos de mercado, prontos para voce mexer. Nao sao promessa de
        lucro e ninguem testou eles na sua corretora: use como ponto de partida, rode no Testador
        de Estrategia do MetaTrader e depois na conta demo.</p>
      <div id="lista-exemplos" class="pensando">carregando...</div>
    `);
    carregarExemplos();
  }

  async function carregarExemplos() {
    const alvo = document.getElementById("lista-exemplos");
    if (!alvo) return;
    try {
      const d = await API.exemplos();
      if (!d.exemplos || !d.exemplos.length) { alvo.innerHTML = ""; return; }
      alvo.className = "";
      alvo.innerHTML = d.exemplos.map(e => `
        <div class="info">
          <span><b style="color:var(--texto)">${esc(e.titulo)}</b><br>${esc(e.resumo)}
            <br><small>${esc(e.ativo)} ${esc(e.timeframe)}</small></span>
          <span><button class="bt bt-pequeno" data-acao="usar-exemplo" data-id="${esc(e.arquivo)}">Usar</button></span>
        </div>`).join("");
    } catch (e) {
      alvo.className = "";
      alvo.innerHTML = erroCaixa(e.message);
    }
  }

  function outraIA() {
    abrir(`
      <h3>Criar estrategia com outra IA</h3>
      <p class="sub">Funciona com qualquer uma: ChatGPT, Claude, Gemini, Copilot, DeepSeek, Grok.</p>
      <ol class="passos">
        <li>Clique em <b>Copiar prompt</b>.</li>
        <li>Cole na IA que voce usa e converse ate a estrategia ficar do seu jeito.</li>
        <li>Copie a resposta final dela e cole aqui embaixo.</li>
        <li>Clique em <b>Importar estrategia</b>.</li>
      </ol>
      <div class="acoes">
        <button class="bt bt-principal" data-acao="copiar-prompt">Copiar prompt</button>
      </div>
      <label class="campo"><span>Resposta da IA (pode colar tudo, com texto e com o bloco de codigo)</span>
        <textarea id="json-importar" placeholder="Cole aqui a resposta da IA"></textarea></label>
      <div class="acoes">
        <button class="bt bt-principal" data-acao="importar">Importar estrategia</button>
        <button class="bt" data-acao="criar-estrategia">Voltar</button>
      </div>
      <div id="resultado-importar"></div>
    `);
  }

  // ---------------------------------------------------------------- chat
  function chat(conversa, pensando, erro) {
    const falas = (conversa.mensagens || []).map(function (m) {
      return `<div class="fala ${m.papel === "ia" ? "ia" : "cliente"}">${comBloco(m.texto)}</div>`;
    }).join("");
    abrir(`
      <h3>Criador de estrategias</h3>
      <p class="sub">${esc(conversa.titulo || "Nova estrategia")} &middot; a conversa fica salva no seu
        computador. Quando a estrategia estiver pronta, clique em Enviar estrategia.</p>
      <div class="chat">
        <div class="chat-fala" id="chat-fala">
          ${falas || `<div class="fala ia">Me conta em poucas palavras o que voce quer que o robo faca.
Por exemplo: "comprar ouro quando a media de 9 cruzar a de 21 para cima, no grafico de 15 minutos".</div>`}
          ${pensando ? `<div class="pensando">pensando...</div>` : ""}
        </div>
        ${erro ? erroCaixa(erro) : ""}
        <div class="chat-escrever">
          <textarea id="chat-texto" placeholder="Escreva aqui" ${pensando ? "disabled" : ""}></textarea>
          <button class="bt bt-principal" data-acao="chat-enviar" data-id="${conversa.id}" ${pensando ? "disabled" : ""}>Enviar</button>
        </div>
        <div class="acoes">
          <button class="bt bt-principal" data-acao="enviar-estrategia" data-id="${conversa.id}">Enviar estrategia</button>
          <button class="bt" data-acao="criar-estrategia">Voltar</button>
          <button class="bt bt-perigo espaco" data-acao="apagar-conversa" data-id="${conversa.id}">Apagar conversa</button>
        </div>
        <div id="resultado-enviar"></div>
      </div>
    `);
    const area = document.getElementById("chat-fala");
    if (area) area.scrollTop = area.scrollHeight;
    const t = document.getElementById("chat-texto");
    if (t && !pensando) t.focus();
  }

  function comBloco(texto) {
    const partes = String(texto).split(/```(?:json|JSON)?/);
    let html = "", dentro = false;
    partes.forEach(function (p) {
      if (dentro) html += `<pre>${esc(p.trim())}</pre>`;
      else html += esc(p);
      dentro = !dentro;
    });
    return html;
  }

  function conversas(lista) {
    abrir(`
      <h3>Conversas salvas</h3>
      <p class="sub">Ficam no seu computador, em %APPDATA%\\AutoTrader\\conversas.</p>
      ${lista.length ? lista.map(c => `
        <div class="info">
          <span>${esc(c.titulo)} &middot; ${c.mensagens} mensagens ${c.enviada ? "&middot; virou robo" : ""}</span>
          <span>
            <button class="bt bt-pequeno" data-acao="abrir-conversa" data-id="${c.id}">Abrir</button>
            <button class="bt bt-pequeno bt-perigo" data-acao="apagar-conversa" data-id="${c.id}">Apagar</button>
          </span>
        </div>`).join("")
        : `<p class="vazio">nenhuma conversa ainda</p>`}
      <div class="acoes"><button class="bt" data-acao="criar-estrategia">Voltar</button></div>
    `);
  }

  // ---------------------------------------------------------------- config
  function config(cfg, modelos) {
    const ia = cfg.ia || {};
    abrir(`
      <h3>Configuracoes</h3>
      <p class="sub">Tudo fica no seu computador. O programa nao manda nada para nenhum servidor nosso.</p>

      <h4>Chave do Google (gratuita)</h4>
      <ol class="passos">
        <li>Abra <a href="https://aistudio.google.com/" target="_blank" rel="noreferrer">aistudio.google.com</a>
            e entre com a sua conta Google. Se o endereco nao abrir no clique, copie e cole no navegador.</li>
        <li>Clique em "Get API key" e depois em "Create API key".</li>
        <li>Copie a chave, que comeca com AIza, e cole aqui embaixo. Nao precisa de cartao.</li>
      </ol>
      <p class="sub">A chave e sua e fica neste computador. No plano gratuito do Google, as conversas
        podem ser usadas por eles para melhorar os modelos deles, entao nao escreva nada pessoal no
        chat. Se preferir nao usar chave, use a opcao de copiar o prompt para outra IA.</p>
      <label class="campo"><span>Sua chave
        ${ia.tem_chave ? `(ja cadastrada, termina em ${esc(ia.chave_final)})` : "(nao cadastrada)"}</span>
        <input type="password" id="chave-ia" placeholder="${ia.tem_chave ? "deixe em branco para manter a atual" : "AIza..."}"></label>
      <label class="campo"><span>Modelo</span>
        <select id="modelo-ia">
          ${(modelos && modelos.length ? modelos : [ia.modelo]).map(m =>
            `<option value="${esc(m)}" ${m === ia.modelo ? "selected" : ""}>${esc(m)}</option>`).join("")}
        </select></label>
      <div class="acoes">
        <button class="bt bt-principal" data-acao="salvar-chave">Salvar chave</button>
        ${ia.tem_chave ? `<button class="bt" data-acao="listar-modelos">Ver modelos da minha conta</button>
        <button class="bt bt-perigo espaco" data-acao="apagar-chave">Apagar minha chave</button>` : ""}
      </div>
      <div id="erro-config"></div>

      <h4>Avisos</h4>
      <label><input type="checkbox" id="checar-atualizacao" ${(cfg.atualizacao || {}).checar ? "checked" : ""}>
        avisar quando sair uma versao nova</label>
      <div class="acoes">
        <button class="bt" data-acao="salvar-avisos">Salvar</button>
        <button class="bt" data-acao="fechar-modal">Fechar</button>
      </div>
    `);
  }

  function passos(robo, lista) {
    abrir(`
      <h3>Por ${esc(robo.nome)} para rodar</h3>
      <p class="sub">O executor roda dentro do MetaTrader 5. Faz uma vez por robo; depois ele volta
        sozinho toda vez que o MetaTrader abrir, desde que o grafico continue salvo no perfil.</p>
      <ol class="passos">${lista.map(s => `<li>${esc(s)}</li>`).join("")}</ol>
      <div class="acoes">
        <button class="bt bt-principal" data-acao="copiar-id" data-id="${robo.id}">Copiar o Id do robo</button>
        <button class="bt" data-acao="instalar-mt5">Instalar o executor nos meus MetaTrader</button>
        <button class="bt" data-acao="fechar-modal">Fechar</button>
      </div>
      <div id="resultado-passos"></div>
    `);
  }

  function atualizacao(estado) {
    const nova = estado.nova;
    abrir(`
      <h3>Atualizacao</h3>
      <p class="sub">Voce esta na versao ${esc(estado.versao_atual)}.</p>
      ${estado.erro ? erroCaixa(estado.erro) : ""}
      ${!nova ? `<div class="ok-caixa">Nenhuma versao nova por enquanto.</div>` : `
        <div class="ok-caixa">Versao ${esc(nova.versao)} disponivel.</div>
        ${nova.notas ? `<p class="sub">${esc(nova.notas)}</p>` : ""}
        <ol class="passos">
          <li><b>Baixar</b>: nada para. Seus robos seguem operando enquanto o arquivo desce.</li>
          <li><b>Instalar</b>: durante a instalacao nenhuma operacao NOVA e aberta. As que estao
              abertas continuam, com stop e alvo no servidor da corretora.</li>
        </ol>
        <p class="passos">Atualizacao nenhuma muda o robo de ninguem: cada robo continua na versao
          do executor com que nasceu, ate voce pedir a troca no proprio robo.</p>
        <div class="acoes">
          ${estado.baixada
            ? `<button class="bt bt-principal" data-acao="instalar-atualizacao">Instalar agora</button>
               <button class="bt" data-acao="fechar-modal">Instalar depois</button>`
            : `<button class="bt bt-principal" data-acao="baixar-atualizacao">Baixar agora</button>
               <button class="bt" data-acao="fechar-modal">Agora nao</button>`}
        </div>`}
      <div id="resultado-atualizacao"></div>
    `);
  }

  function verEstrategia(robo, estrategia) {
    abrir(`
      <h3>Estrategia de ${esc(robo.nome)}</h3>
      <p class="sub">Esta estrategia esta congelada: um robo nunca muda de regra depois de criado.
        Para mudar algo, crie outro robo.</p>
      <pre>${esc(JSON.stringify(estrategia, null, 1))}</pre>
      <div class="acoes"><button class="bt" data-acao="fechar-modal">Fechar</button></div>
    `);
  }

  window.Telas = {
    abrir: abrir, fechar: fechar, esc: esc, dinheiro: dinheiro, sinal: sinal,
    erroCaixa: erroCaixa, ficha: ficha, ligarRobo: ligarRobo, pedirNome: pedirNome,
    paraReal: paraReal, portas: portas, outraIA: outraIA, chat: chat,
    conversas: conversas, config: config, verEstrategia: verEstrategia,
    passos: passos, atualizacao: atualizacao,
  };
})();
