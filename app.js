const feedbackEl = document.getElementById("feedback");
const kpiTotalEl = document.getElementById("kpi-total");
const kpiAlertaEl = document.getElementById("kpi-alerta");

const formLote = document.getElementById("form-lote");
const formConsumo = document.getElementById("form-consumo");
const selectLote = document.getElementById("select-lote");

const filtroBusca = document.getElementById("filtro-busca");
const filtroAlerta = document.getElementById("filtro-alerta");
const filtroHistoricoLote = document.getElementById("filtro-historico-lote");

const tbodyLotes = document.getElementById("tbody-lotes");
const tbodyConsumos = document.getElementById("tbody-consumos");

function mostrarFeedback(texto, tipo = "sucesso") {
  feedbackEl.textContent = texto;
  feedbackEl.className = `alerta ${tipo}`;
  feedbackEl.hidden = false;
}

function atualizarSelectsLotes(lotes) {
  const opcoesDisponiveis = lotes
    .filter((l) => l.saldo_atual > 0)
    .map(
      (l) =>
        `<option value="${l.id}">${l.codigo_lote} — ${l.insumo} (Saldo: ${l.saldo_atual} ${l.unidade})</option>`
    )
    .join("");

  selectLote.innerHTML =
    opcoesDisponiveis || `<option value="">Nenhum lote com saldo disponível</option>`;

  const valorAtualFiltro = filtroHistoricoLote.value;
  const opcoesFiltro = lotes
    .map((l) => `<option value="${l.id}">${l.codigo_lote} — ${l.insumo}</option>`)
    .join("");

  filtroHistoricoLote.innerHTML = `<option value="">Todos os lotes</option>${opcoesFiltro}`;
  filtroHistoricoLote.value = valorAtualFiltro;
}

function renderizarLotes(lotes) {
  if (!lotes.length) {
    tbodyLotes.innerHTML = `<tr><td colspan="7" class="vazio">Nenhum lote encontrado.</td></tr>`;
    return;
  }

  tbodyLotes.innerHTML = lotes
    .map(
      (l) => `
      <tr>
        <td><strong>${l.codigo_lote}</strong></td>
        <td>${l.insumo}</td>
        <td>${l.qtd_inicial} ${l.unidade}</td>
        <td>${l.consumido_total} ${l.unidade} (${l.pct_consumido}%)</td>
        <td><strong>${l.saldo_atual} ${l.unidade}</strong></td>
        <td>${l.pct_restante}% (mín: ${l.alerta_pct}%)</td>
        <td><span class="tag-status status-${l.status}">${l.status}</span></td>
      </tr>
    `
    )
    .join("");
}

function renderizarConsumos(consumos) {
  if (!consumos.length) {
    tbodyConsumos.innerHTML = `<tr><td colspan="7" class="vazio">Nenhum consumo registrado.</td></tr>`;
    return;
  }

  tbodyConsumos.innerHTML = consumos
    .map(
      (c) => `
      <tr>
        <td>${c.registrado_em}</td>
        <td><strong>${c.codigo_lote}</strong></td>
        <td>${c.insumo}</td>
        <td>${c.etapa}</td>
        <td>${c.quantidade} ${c.unidade}</td>
        <td>${c.operador}</td>
        <td>${c.observacao || "-"}</td>
      </tr>
    `
    )
    .join("");
}

async function carregarLotes() {
  const params = new URLSearchParams();
  if (filtroBusca.value.trim()) params.set("busca", filtroBusca.value.trim());
  if (filtroAlerta.checked) params.set("alerta", "1");

  const resp = await fetch(`/api/lotes?${params.toString()}`);
  const data = await resp.json();

  if (data.ok) {
    kpiTotalEl.textContent = data.resumo.total_lotes;
    kpiAlertaEl.textContent = data.resumo.em_alerta;
    renderizarLotes(data.lotes);
  }
}

async function carregarTodosLotesParaSelects() {
  const resp = await fetch("/api/lotes");
  const data = await resp.json();
  if (data.ok) {
    atualizarSelectsLotes(data.lotes);
  }
}

async function carregarConsumos() {
  const params = new URLSearchParams();
  if (filtroHistoricoLote.value) params.set("lote_id", filtroHistoricoLote.value);

  const resp = await fetch(`/api/consumos?${params.toString()}`);
  const data = await resp.json();
  if (data.ok) {
    renderizarConsumos(data.consumos);
  }
}

async function atualizarTudo() {
  await Promise.all([
    carregarLotes(),
    carregarTodosLotesParaSelects(),
    carregarConsumos(),
  ]);
}

formLote.addEventListener("submit", async (e) => {
  e.preventDefault();

  const payload = {
    codigo_lote: document.getElementById("codigo_lote").value.trim(),
    insumo: document.getElementById("insumo").value.trim(),
    unidade: document.getElementById("unidade").value,
    qtd_inicial: document.getElementById("qtd_inicial").value,
    alerta_pct: document.getElementById("alerta_pct").value,
  };

  try {
    const resp = await fetch("/api/lotes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await resp.json();

    if (!resp.ok || !data.ok) {
      mostrarFeedback(data.mensagem || "Erro ao cadastrar lote.", "erro");
      return;
    }

    formLote.reset();
    document.getElementById("alerta_pct").value = "20";
    mostrarFeedback(data.mensagem, "sucesso");
    await atualizarTudo();
  } catch {
    mostrarFeedback("Falha de conexão com o servidor Flask.", "erro");
  }
});

formConsumo.addEventListener("submit", async (e) => {
  e.preventDefault();

  const payload = {
    lote_id: selectLote.value,
    etapa: document.getElementById("etapa").value.trim(),
    quantidade: document.getElementById("quantidade").value,
    operador: document.getElementById("operador").value.trim(),
    observacao: document.getElementById("observacao").value.trim(),
  };

  try {
    const resp = await fetch("/api/consumos", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await resp.json();

    if (!resp.ok || !data.ok) {
      mostrarFeedback(data.mensagem || "Erro ao registrar consumo.", "erro");
      return;
    }

    formConsumo.reset();
    mostrarFeedback(data.mensagem, "sucesso");
    await atualizarTudo();
  } catch {
    mostrarFeedback("Falha de conexão com o servidor Flask.", "erro");
  }
});

filtroBusca.addEventListener("input", carregarLotes);
filtroAlerta.addEventListener("change", carregarLotes);
filtroHistoricoLote.addEventListener("change", carregarConsumos);

atualizarTudo();