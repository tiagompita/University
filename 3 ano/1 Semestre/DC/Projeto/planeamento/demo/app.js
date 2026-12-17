/*
  Slides sincronizados com a placa. Teclas:
    → / espaco   avanca (dispara as acoes do slide)      ←   recua (nao dispara nada)
    A            repete as acoes deste slide              F   passa a gravacao do ensaio
    R            repoe o relogio dos 10 min
*/
const $ = (s, e = document) => e.querySelector(s);
const el = (tag, cls, html) => { const x = document.createElement(tag); if (cls) x.className = cls; if (html != null) x.innerHTML = html; return x; };
const esc = s => s.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));

let G = [], cur = 0, info = {}, t0 = null, slideT0 = 0, vistos = new Set();
const MAXL = 9, MAXS = 7;

// realca chaves e valores de um JSON no meio do texto
function pretty(text) {
  let h = esc(text);
  h = h.replace(/"([a-z_]+)":/g, '<span class="k">$1:</span>');
  h = h.replace(/(result:<\/span>)"(\w+)"/, '$1<b>$2</b>');
  h = h.replace(/(seq:<\/span>)(\d+)/, '$1<b>$2</b>').replace(/(pending:<\/span>)(\d+)/, '$1<b>$2</b>');
  return h;
}

function build() {
  const palco = $("#palco"), atos = $("#atos");
  G.forEach((s, i) => {
    const d = el("section", "slide"); d.dataset.i = i;
    if (s.tipo === "capa") {
      d.classList.add("capa");
      d.append(el("div", "", `<h1>${s.titulo}</h1><div class="sub">${s.sub}</div>
        <div class="quem">Grupo 10 · Tiago 120152 · Dinis 126036</div><div class="pre" id="pre"></div>`));
    } else if (s.tipo === "fecho") {
      d.classList.add("largo");
      const todos = [...new Set(G.flatMap(x => x.reqs || []))].sort((a, b) =>
        a.replace(/\d+.*/, "").localeCompare(b.replace(/\d+.*/, "")) || parseInt(a.replace(/\D/g, "")) - parseInt(b.replace(/\D/g, "")) || a.length - b.length);
      d.append(el("div", "esq", `<div class="ato">${s.ato}</div><h1>${s.titulo}</h1><div class="sub">${s.sub}</div>
        <div class="grelha">${todos.map(r => `<span class="req">${r}</span>`).join("")}</div>`));
    } else {
      const esq = el("div", "esq", `<div class="ato">${s.ato}<em>${s.quem}</em></div><h1>${s.titulo}</h1>
        ${s.sub ? `<div class="sub">${s.sub}</div>` : ""}
        <div class="reqs">${(s.reqs || []).map(r => `<span class="req">${r}</span>`).join("")}</div>`);
      if (s.video) esq.append(el("div", "figura", `<video src="${s.video}" muted loop playsinline></video>`));
      else if (s.img && !s.tabela) esq.append(el("div", "figura", `<img src="${s.img}" alt="">`));
      d.append(esq);
      const dir = el("div", "dir");
      if (s.tabela) {
        const t = s.tabela, num = v => parseFloat(v.replace(",", "."));
        dir.style.alignContent = "center";
        dir.append(el("table", "", `<tr>${t.cols.map(c => `<th>${c}</th>`).join("")}</tr>` + t.linhas.map(l => {
          const m = Math.min(...l.slice(1).map(num));
          return `<tr>${l.map((c, j) => `<td class="${j && num(c) === m ? "min" : ""}">${c}</td>`).join("")}</tr>`;
        }).join("")));
      } else if (s.dash) {
        dir.style.gridTemplateRows = "1fr 150px";
        dir.append(el("div", "", ""), el("div", "serie"));
        dir.lastChild.dataset.t = "MQTT · recebido";
      } else {
        const c = el("div", "consola"); c.dataset.t = "ENVIADO → RESPOSTA";
        const sr = el("div", "serie"); sr.dataset.t = "PLACA · porta série";
        dir.append(c, sr);
      }
      d.append(dir);
    }
    palco.append(d);
  });
  [...new Set(G.filter(s => s.ato).map(s => s.ato))].forEach(a => { const i = el("i"); i.dataset.a = a; i.title = a; atos.append(i); });
}

function line(ev) {
  const l = el("div", "l " + ev.src + (ev.d === ">" ? " env" : ev.d === "<" ? " rec" : "") + (ev.erro ? " erro" : ""));
  if (ev.src === "nota") l.innerHTML = `<span class="x">${esc(ev.text)}</span>`;
  else l.innerHTML = `<span class="s">${ev.src}</span><span class="d">${ev.d === ">" ? "→" : ev.d === "<" ? "←" : "·"}</span><span class="x">${pretty(ev.text)}</span>`;
  return l;
}

function push(box, node, max) {
  box.append(node);
  while (box.children.length > max) box.firstChild.remove();
}

function onEvent(ev) {
  if (ev.gravado) selo("GRAVADO NO ENSAIO");
  if (ev.contagem) return contagem(ev.contagem, ev.rotulo);
  const sl = document.querySelector(".slide.on"); if (!sl) return;
  const consola = $(".consola", sl), serie = $(".serie", sl), s = G[cur];
  if (ev.src === "serie") {
    if (serie && !s.dash) { const l = el("div", "l " + (/^[WE]/.test(ev.text) ? ev.text[0] : ""), esc(ev.text)); push(serie, l, MAXS); }
    return;
  }
  if (s.dash) { if (serie && ev.src === "mqtt") push(serie, el("div", "l", pretty(ev.text)), MAXS); return; }
  if (!consola) return;
  // acoes de um slide anterior que ainda estao a correr nao entram neste painel
  if (ev.slide !== s.id && !(ev.src === "mqtt" && ev.d === "<")) return;
  // a telemetria normal so enche o painel: fica uma linha curta
  if (ev.src === "mqtt" && ev.text.startsWith("telemetry")) {
    try {
      const j = JSON.parse(ev.text.slice(ev.text.indexOf("{")));
      ev = { ...ev, text: `telemetry  seq ${j.seq}  ${j.temperature_c} °C  ${j.humidity_pct} %  pendentes ${j.pending}` };
    } catch (e) { /* fica como veio */ }
  }
  push(consola, line(ev), MAXL);
  if (ev.d === "<" && !ev.erro) lightNext(sl);
}

// cada resposta acende o requisito seguinte do slide; os restantes acendem ao sair
function lightNext(sl) { const r = $(".req:not(.aceso)", sl); if (r) r.classList.add("aceso"); }

function selo(t) { const s = $("#selo"); s.textContent = t; s.hidden = false; }

let cdTimer = null;
function contagem(seg, rotulo) {
  const box = $("#contagem"), arco = $("#arco"), fim = Date.now() + seg * 1000;
  box.hidden = false; $("#contagem-r").textContent = rotulo || "";
  clearInterval(cdTimer);
  const tick = () => {
    const r = Math.max(0, Math.ceil((fim - Date.now()) / 1000));
    $("#contagem-n").textContent = r; arco.style.strokeDashoffset = 100.5 * (1 - r / seg);
    if (r === 0) { clearInterval(cdTimer); setTimeout(() => box.hidden = true, 4000); }
  };
  tick(); cdTimer = setInterval(tick, 250);
}

function post(url, body) { return fetch(url, { method: "POST", body: JSON.stringify(body) }); }

function show(i, fire) {
  if (i < 0 || i >= G.length) return;
  const old = document.querySelector(".slide.on");
  if (old) { old.classList.remove("on"); if (i > cur) { old.classList.add("saiu"); old.querySelectorAll(".req").forEach(r => r.classList.add("aceso")); } const v = $("video", old); if (v) v.pause(); }
  cur = i; const s = G[i], sl = document.querySelectorAll(".slide")[i];
  sl.classList.remove("saiu"); sl.classList.add("on");
  sl.querySelectorAll(".req").forEach((r, k) => r.style.transitionDelay = (0.15 + k * 0.07) + "s");
  const v = $("video", sl); if (v) v.play();
  if (s.dash && !$("iframe", sl)) {
    const f = el("iframe", "dash"); f.src = info.sim ? "/dash/index.html?demo" : "/dash/index.html?broker=ws://localhost:9001&topic=econode/1019/";
    $(".dir > div", sl).replaceWith(f);
  }
  if (s.tipo === "fecho") sl.querySelectorAll(".req").forEach((r, k) => setTimeout(() => r.classList.add("aceso"), 300 + k * 90));
  if (!s.acoes && !s.dash && s.tipo !== "fecho" && s.tipo !== "capa") setTimeout(() => sl.querySelectorAll(".req").forEach(r => r.classList.add("aceso")), 900);
  $("#pista").textContent = s.pista || "";
  $("#pos").textContent = `${i} / ${G.length - 1}`;
  const atoIdx = [...document.querySelectorAll("#atos i")];
  const k = atoIdx.findIndex(a => a.dataset.a === s.ato);
  atoIdx.forEach((a, j) => { a.classList.toggle("atual", j === k); a.classList.toggle("feito", k >= 0 && j < k); });
  slideT0 = Date.now();
  if (fire) {
    if (t0 === null && i === 1) t0 = Date.now();
    if (!vistos.has(i)) { vistos.add(i); post("/api/act", { slide: s.id, acoes: s.acoes || [] }); }
  }
}

function clock() {
  const rel = $("#relogio"), s = G[cur];
  if (t0 !== null) {
    const left = 600 - (Date.now() - t0) / 1000, a = Math.abs(Math.floor(left));
    rel.textContent = (left < 0 ? "+" : "") + Math.floor(a / 60) + ":" + String(a % 60).padStart(2, "0");
    rel.className = left < 0 ? "fim" : "corre";
  }
  const o = $("#orcamento"), frac = s && s.tempo ? (Date.now() - slideT0) / 1000 / s.tempo : 0;
  o.firstElementChild.style.width = Math.min(100, frac * 100) + "%"; o.classList.toggle("passou", frac > 1);
}

document.addEventListener("keydown", e => {
  if (e.key === "ArrowRight" || e.key === " " || e.key === "PageDown") { e.preventDefault(); show(cur + 1, true); }
  else if (e.key === "ArrowLeft" || e.key === "PageUp") show(cur - 1, false);
  else if (e.key === "a" || e.key === "A") post("/api/act", { slide: G[cur].id, acoes: G[cur].acoes || [] });
  else if (e.key === "f" || e.key === "F") post("/api/replay", { slide: G[cur].id });
  else if (e.key === "r" || e.key === "R") { t0 = null; $("#relogio").textContent = "10:00"; $("#relogio").className = ""; vistos.clear(); }
});

(async function () {
  [G, info] = await Promise.all([fetch("guiao.json").then(r => r.json()), fetch("/api/info").then(r => r.json())]);
  build();
  if (info.sim) selo("SIMULAÇÃO · SEM PLACA");
  $("#pre").innerHTML = info.preflight.map(p => `<span class="${p[1] ? "ok" : "ko"}">${p[1] ? "✓" : "✗"} ${p[0]}${p[2] ? " · " + p[2] : ""}</span>`).join("");
  show(0, false);
  new EventSource("/events").onmessage = m => onEvent(JSON.parse(m.data));
  setInterval(clock, 250);
})();
