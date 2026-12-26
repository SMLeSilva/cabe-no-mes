(() => {
  "use strict";

  const TEMPO_LIMITE_MS = 45000;
  const SVG = "http://www.w3.org/2000/svg";
  const ICONES = {
    fone: "M4 14v-2a8 8 0 0 1 16 0v2M4 14h3v6H5a1 1 0 0 1-1-1zM20 14h-3v6h2a1 1 0 0 0 1-1z",
    cafeteira: "M5 9h11v6a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5zM16 11h2a2 2 0 0 1 0 5h-2M8 3v3M12 3v3",
    fritadeira: "M5 8a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v10a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2zM5 12h14M10 15h4v2h-4z",
    cadeira: "M8 3h8v9H8zM6 12h12v3H6zM12 15v4M8 21l4-2 4 2",
    tv: "M3 5h18v12H3zM8 21h8M12 17v4",
    notebook: "M5 5h14v10H5zM2 19h20l-3-4H5z",
  };
  const VEREDITOS = { cabe: "Cabe no mês", aperta: "Aperta o mês", nao_cabe: "Não cabe à vista" };
  const ESCOLHAS = {
    atalho: "Pergunta pronta",
    ia: "Gemini",
    regras: "Palavras-chave, sem IA",
  };
  const MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
    "agosto", "setembro", "outubro", "novembro", "dezembro"];

  const mensagens = document.getElementById("mensagens");
  const formulario = document.getElementById("formulario");
  const campo = document.getElementById("pergunta");
  const enviar = document.getElementById("enviar");
  const produtos = document.getElementById("produtos");
  let sugestoes = [];
  let ocupado = false;
  let conversa = 0;

  const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  const reais = (valor) => (typeof valor === "number" ? moeda.format(valor) : "Não informado");
  const dia = (iso) => iso.split("-").reverse().join("/");
  const mes = (chave) => MESES[Number(chave.slice(5, 7)) - 1];

  function el(tag, classe, ...filhos) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    no.append(...filhos.filter((filho) => filho !== null));
    return no;
  }

  function botao(texto, classe, acao) {
    const no = el("button", classe, texto);
    no.type = "button";
    no.addEventListener("click", acao);
    return no;
  }

  function icone(id) {
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    const caminho = document.createElementNS(SVG, "path");
    caminho.setAttribute("d", ICONES[id] || "M4 7h16v13H4zM8 7a4 4 0 0 1 8 0");
    svg.append(caminho);
    return svg;
  }

  function tabela(titulo, linhas) {
    const corpo = el("tbody", null, ...linhas.map(({ nome, detalhe, medida, valor, total }) => {
      const cabecalho = el("th", null, nome, detalhe ? el("span", "menor", detalhe) : null);
      cabecalho.scope = "row";
      if (medida) {
        const barra = el("span", "medida");
        barra.style.width = `${medida}%`;
        cabecalho.append(barra);
      }
      return el("tr", total ? "total" : "", cabecalho, el("td", null, valor));
    }));
    return el("table", null, titulo ? el("caption", null, titulo) : null, corpo);
  }

  const QUADROS = {
    simular_compra: (d) => [
      el("p", `veredito ${d.resultado}`, VEREDITOS[d.resultado]),
      tabela(null, [
        { nome: "Renda média", valor: reais(d.renda_media) },
        { nome: "Gasto médio", valor: reais(-d.gasto_medio) },
        { nome: "Sobra do mês", valor: reais(d.sobra), total: true },
        { nome: "Livre na conta", valor: reais(d.livre_na_conta) },
        { nome: "Esta compra", valor: reais(d.valor), total: true },
      ]),
    ],
    listar_contas: (d) => [tabela("Contas", d.contas.map((c) => (c.tipo === "credito"
      ? { nome: c.nome, detalhe: `Fatura em aberto. Limite de ${reais(c.limite)}`, valor: reais(-c.fatura_aberta) }
      : { nome: c.nome, detalhe: `Saldo de ${reais(c.saldo)}`, valor: reais(c.disponivel) })))],
    listar_transacoes: (d) => (d.transacoes.length ? [tabela("Transações", d.transacoes.map((t) => ({
      nome: t.descricao,
      detalhe: `${dia(t.data)}, ${t.pendente ? "pendente" : t.categoria}`,
      valor: reais(t.valor),
    })))] : []),
    resumir_gastos: (d) => {
      const itens = d.categoria
        ? Object.entries(d.por_mes).map(([chave, valor]) => [mes(chave), valor])
        : Object.entries(d.por_categoria);
      const maior = Math.max(...itens.map(([, valor]) => valor), 1);
      const titulo = d.categoria ? `${d.categoria}, mês a mês` : "Gastos dos últimos 3 meses";
      return [tabela(titulo, itens.map(([nome, valor]) => ({
        nome, valor: reais(valor), medida: Math.round((valor / maior) * 100),
      })))];
    },
  };

  function procedencia(corpo) {
    const { origem } = corpo.dados;
    const lista = el("dl");
    [
      ["Ferramenta MCP", corpo.ferramenta],
      ["Quem escolheu", ESCOLHAS[corpo.escolha]],
      ["Arquivo", origem.arquivo],
      ["Período", `${dia(origem.de)} a ${dia(origem.ate)}`],
      ["Registros", String(origem.registros)],
    ].forEach(([nome, valor]) => lista.append(el("dt", null, nome), el("dd", null, valor)));
    return el("details", null, el("summary", null, "De onde veio este dado"), lista);
  }

  function mostrar(no) {
    mensagens.append(no);
    const alvo = no.classList.contains("resposta") ? no.previousElementSibling || no : no;
    mensagens.scrollTop = alvo.offsetTop - mensagens.offsetTop - 12;
  }

  function travar(valor) {
    ocupado = valor;
    document.querySelectorAll("#enviar, .produto button, .sugestao").forEach((b) => { b.disabled = valor; });
  }

  function mostrarErro(texto, pergunta) {
    const no = el("div", "resposta erro", el("p", null, texto));
    no.append(botao("Tentar de novo", "discreto", () => {
      if (ocupado) return;
      no.previousElementSibling?.remove();
      no.remove();
      perguntar(pergunta);
    }));
    mostrar(no);
  }

  async function perguntar(texto) {
    const pergunta = texto.trim();
    if (pergunta.length < 2 || ocupado) return;
    const atual = conversa;
    travar(true);
    mostrar(el("p", "pergunta", pergunta));
    const espera = el("p", "resposta", "Fazendo as contas…");
    mostrar(espera);
    const controle = new AbortController();
    const prazo = setTimeout(() => controle.abort(), TEMPO_LIMITE_MS);
    try {
      const retorno = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pergunta }),
        signal: controle.signal,
      });
      const corpo = await retorno.json().catch(() => ({}));
      if (atual !== conversa) return;
      espera.remove();
      if (!retorno.ok) {
        mostrarErro(typeof corpo.detail === "string" ? corpo.detail : "Não consegui responder agora.", pergunta);
        return;
      }
      const no = el("div", "resposta", el("p", null, corpo.texto));
      if (corpo.ferramenta) {
        const quadro = QUADROS[corpo.ferramenta](corpo.dados);
        if (quadro.length) no.append(el("div", "quadro", ...quadro));
        no.append(procedencia(corpo));
      }
      mostrar(no);
    } catch {
      if (atual !== conversa) return;
      espera.remove();
      mostrarErro("Não consegui falar com o servidor. Confira sua conexão.", pergunta);
    } finally {
      clearTimeout(prazo);
      if (atual === conversa) travar(false);
    }
  }

  function comecar() {
    conversa += 1;
    const inicio = el("div", "resposta",
      el("p", null, "Oi! Me diga o que você quer comprar e o preço. Também respondo sobre contas e gastos."),
      el("div", "sugestoes", ...sugestoes.map((s) => botao(s, "sugestao", () => perguntar(s)))));
    mensagens.replaceChildren(inicio);
    travar(false);
  }

  function ajustarCampo() {
    campo.style.height = "auto";
    campo.style.height = `${campo.scrollHeight + 2}px`;
  }

  formulario.addEventListener("submit", (evento) => {
    evento.preventDefault();
    if (ocupado || campo.value.trim().length < 2) return;
    const texto = campo.value;
    campo.value = "";
    ajustarCampo();
    perguntar(texto);
  });
  campo.addEventListener("input", ajustarCampo);
  campo.addEventListener("keydown", (evento) => {
    if (evento.key === "Enter" && !evento.shiftKey && !evento.isComposing) {
      evento.preventDefault();
      formulario.requestSubmit();
    }
  });
  document.getElementById("nova").addEventListener("click", () => { comecar(); campo.focus(); });

  async function carregar() {
    try {
      const retorno = await fetch("/api/inicio");
      if (!retorno.ok) throw new Error();
      const dados = await retorno.json();
      sugestoes = dados.sugestoes;
      produtos.replaceChildren(...dados.produtos.map((p) => {
        const acao = botao("Cabe no meu mês?", "", () => perguntar(`${p.nome} de ${reais(p.preco)} cabe no meu mês?`));
        acao.setAttribute("aria-label", `${p.nome}: cabe no meu mês?`);
        return el("li", "produto", icone(p.id), el("h3", null, p.nome), el("p", "preco", reais(p.preco)), acao);
      }));
    } catch {
      produtos.replaceChildren(el("li", null, "Não consegui carregar os produtos. Atualize a página."));
    }
    comecar();
  }

  carregar();
})();
