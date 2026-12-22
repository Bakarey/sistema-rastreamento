const $ = (id) => document.getElementById(id);
let senha = "", selecionado = null, centralizar = false;
let mapa, marcador, trajeto, circulo;

async function api(caminho, opcoes = {}) {
  const r = await fetch("/api/" + caminho, {
    ...opcoes,
    headers: { "X-Senha": senha, "Content-Type": "application/json" },
  });
  const dados = await r.json();
  if (!r.ok) throw new Error(dados.erro);
  return dados;
}

const data = (iso) => new Date(iso).toLocaleString("pt-BR");

function criar(tag, texto, classe) {
  const el = document.createElement(tag);
  el.textContent = texto;
  if (classe) el.className = classe;
  return el;
}

function botao(texto, acao) {
  const b = criar("button", texto);
  b.type = "button";
  b.onclick = (e) => { e.stopPropagation(); acao(); };
  return b;
}

function iniciarMapa() {
  if (!window.L) { $("mapa").textContent = "Mapa indisponível (sem internet)."; return; }
  mapa = L.map("mapa").setView([-14.2, -51.9], 4);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: "&copy; OpenStreetMap",
  }).addTo(mapa);
}

function desenhar(historico) {
  if (!mapa) return;
  [marcador, trajeto, circulo].forEach((c) => c && c.remove());
  if (!historico.length) return;
  const pontos = historico.map((p) => [p.latitude, p.longitude]);
  trajeto = L.polyline(pontos).addTo(mapa);
  marcador = L.marker(pontos[0]).addTo(mapa);
  circulo = L.circle(pontos[0], { radius: historico[0].precisao || 0 }).addTo(mapa);
  if (centralizar) { mapa.setView(pontos[0], 16); centralizar = false; }
}

async function atualizar() {
  const dispositivos = await api("dispositivos");
  if (!dispositivos.some((d) => d.id === selecionado)) selecionado = null;

  $("lista").replaceChildren(...dispositivos.map((d) => {
    const li = criar("li", "", "cartao" + (d.id === selecionado ? " ativo" : ""));
    const recente = d.registrado_em && Date.now() - new Date(d.registrado_em) < 60000;
    li.append(
      criar("strong", d.nome),
      criar("small", !d.registrado_em ? "Sem posição ainda"
        : (recente ? "● Online · " : "Última posição: ") + data(d.registrado_em),
        recente ? "online" : ""),
      botao("Copiar link", () => {
        const link = `${location.origin}/rastrear.html#${d.token}`;
        navigator.clipboard?.writeText(link).then(
          () => ($("status").textContent = "Link copiado"),
          () => prompt("Copie o link:", link)) ?? prompt("Copie o link:", link);
      }),
      botao("Excluir", async () => {
        if (!confirm(`Excluir "${d.nome}" e o histórico?`)) return;
        await api("dispositivos/" + d.id, { method: "DELETE" });
        atualizar();
      }),
    );
    li.onclick = () => { selecionado = d.id; centralizar = true; atualizar(); };
    return li;
  }));

  const id = selecionado;
  const historico = id ? await api(`dispositivos/${id}/historico`) : [];
  if (id !== selecionado) return;
  $("historico").replaceChildren(...historico.map((p) => {
    const tr = document.createElement("tr");
    [data(p.registrado_em), p.latitude.toFixed(6), p.longitude.toFixed(6),
     p.precisao == null ? "-" : Math.round(p.precisao) + " m"]
      .forEach((t) => tr.append(criar("td", t)));
    return tr;
  }));
  desenhar(historico);
}

async function ciclo() {
  try { await atualizar(); }
  catch (e) { $("status").textContent = "Falha ao atualizar: " + e.message; }
  setTimeout(ciclo, 5000);
}

$("login").onsubmit = async (e) => {
  e.preventDefault();
  senha = $("senha").value;
  try {
    await api("dispositivos");
    $("login").hidden = true;
    $("painel").hidden = false;
    $("status").textContent = "";
    iniciarMapa();
    ciclo();
  } catch (erro) { $("status").textContent = erro.message; }
};

$("cadastro").onsubmit = async (e) => {
  e.preventDefault();
  try {
    await api("dispositivos", { method: "POST", body: JSON.stringify({ nome: $("nome").value }) });
    e.target.reset();
    atualizar();
  } catch (erro) { $("status").textContent = erro.message; }
};
