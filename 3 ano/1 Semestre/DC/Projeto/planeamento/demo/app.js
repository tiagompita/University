/*
  Slides sincronizados com a placa. Teclas:
    → / espaco   avanca (dispara as acoes do slide)      ←   recua (nao dispara nada)
    A            repete as acoes deste slide              F   passa a gravacao do ensaio
    ↓ / ↑        abre o requisito seguinte / anterior do slide (para o avanco automatico)
    P            pausa / retoma o avanco automatico
    R            repoe o relogio dos 10 min
*/
const $ = (s, e = document) => e.querySelector(s);
const el = (tag, cls, html) => { const x = document.createElement(tag); if (cls) x.className = cls; if (html != null) x.innerHTML = html; return x; };
const esc = s => s.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));

// ?espelho: copia passiva dos slides para a pre-visualizacao das notas (nao dispara acoes nem avanca sozinha)
const ESPELHO = new URLSearchParams(location.search).has("espelho");
let G = [], REQ = {}, PROMPT = "", cur = 0, info = {}, t0 = null, slideT0 = 0, vistos = new Set();
const TODOS = [], entrada = {};      // eventos recebidos e hora a que se entrou em cada slide

// realca chaves e valores de um JSON no meio do texto
function pretty(text) {
  let h = esc(text);
  h = h.replace(/"([a-z_]+)":/g, '<span class="k">$1:</span>');
  h = h.replace(/(seq:<\/span>)(\d+)/, '$1<b>$2</b>').replace(/(pending:<\/span>)(\d+)/, '$1<b>$2</b>');
  return h;
}

// um requisito do slide: fechado so mostra o codigo, aberto mostra tambem o nome e onde confirmar
function caixa(s, r) {
  const fontes = new Set(((s.prova || {})[r] || []).map(p => p.src === "serie" ? "na porta série" : "em enviado → resposta"));
  const ver = (s.ver || {})[r] || [...fontes].join(" e ") || (s.tabela ? "na tabela" : s.video ? "no vídeo" : s.img ? "na imagem" : "");
  const linha = (s.detalhe || {})[r] || (ver && "confirmar " + ver);      // os extras dizem o que foi feito
  return `<div class="req ${r[0] === "+" ? "ext" : r.startsWith("RNF") ? "rnf" : "rf"}" data-r="${r}"><span class="cod">${r}</span>
    <div class="abre"><div><span class="nome">${(REQ[r] || {}).nome || ""}</span>${linha ? `<span class="ver">${linha}</span>` : ""}</div></div><i class="ok">✓</i><b class="seg"></b></div>`;
}

// fecho: uma coluna por ambito (enunciado v2, seccao 7), com os RF separados dos RNF
function colunas() {
  const feitos = new Set(G.flatMap(x => x.reqs || []));
  const grupo = (amb, rnf) => {
    const l = Object.values(REQ).filter(r => r.ambito === amb && r.id.startsWith("RNF") === rnf);
    return l.length ? `<div class="grupo ${rnf ? "rnf" : "rf"}"><h3>${rnf ? "RNF · não funcionais" : "RF · funcionais"}</h3>${l.map(r =>
      `<div class="item ${feitos.has(r.id) ? "" : "falta"}"><b>${r.id}</b><span>${r.nome}</span></div>`).join("")}</div>` : "";
  };
  return [["base", "v1.0", "Especificação base"], ["minimo", "v2.0", "Âmbito mínimo"], ["completo", "v2.0", "Âmbito completo"]].map(([a, v, t]) =>
    `<div class="col ${a}"><h2>${t}<em>${v}</em></h2><div class="grupos">${grupo(a, false)}${grupo(a, true)}</div></div>`).join("");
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
      d.append(el("div", "esq fim", `<div class="topo"><h1>${s.titulo}</h1><div class="sub">${s.sub}</div></div><div class="colunas">${colunas()}</div>`));
    } else if (s.tipo === "prompt") {
      d.classList.add("largo");
      const partes = PROMPT.split(/^## /m).slice(1).map(p => p.trim().split("\n"));
      d.append(el("div", "esq fim", `<div class="topo"><h1>${s.titulo}</h1></div><div class="sub">${s.sub}</div>
        <div class="prompt">${partes.map(([t, ...l]) => `<div class="parte"><h3>${esc(t)}</h3>${l.map(x => `<p>${esc(x)}</p>`).join("")}</div>`).join("")}</div>`));
    } else {
      const esq = el("div", "esq", `<div class="ato">${s.ato}${s.quem ? `<em>${s.quem}</em>` : ""}</div><h1>${s.titulo}</h1>
        ${s.sub ? `<div class="sub">${s.sub}</div>` : ""}
        <div class="reqs">${(s.reqs || []).map(r => caixa(s, r)).join("")}</div>`);
      // slide so de evidencia (sem acoes na placa): a imagem ocupa o lado direito
      const soEvid = !s.acoes && !s.dash && !s.tabela && (s.img || s.video);
      const media = s.video ? `<video src="${s.video}" muted loop playsinline></video>` : s.img ? `<img src="${s.img}" alt="">` : "";
      if (media && !soEvid && !s.tabela) esq.append(el("div", "figura", media));
      d.append(esq);
      const dir = el("div", "dir");
      if (s.galeria) {
        // uma imagem ou video por caixa; aparece a da caixa aberta
        dir.classList.add("galeria");
        for (const [r, m] of Object.entries(s.galeria)) {
          const q = el("div", "quadro", m.passos ? `<div class="passos">${m.passos.map((p, n) => `<div class="passo">${p.log ?
            `<pre>${p.log.map(x => `<span class="${/ WARN /.test(x) ? "W" : "I"}">${esc(x)}</span>`).join("\n")}</pre>` : `<img src="${p.img}" alt="">`}<div><b>${n + 1}</b><h4>${p.t}</h4><p>${p.s}</p></div></div>`).join("")}</div>` : (m.video ? `<video src="${m.video}" muted loop playsinline preload="auto"></video>` : `<img src="${m.img}" alt="">`) + (m.nota ? `<em>${m.nota}</em>` : ""));
          q.dataset.r = r; dir.append(q);
        }
      } else if (soEvid) {
        dir.classList.add("grande");
        dir.append(el("div", "figura", media));
        if (s.video && s.img) dir.append(el("div", "figura", `<img src="${s.img}" alt="">`));
      } else if (s.tabela) {
        const t = s.tabela, num = v => parseFloat(v.replace(",", "."));
        dir.style.gridTemplateRows = "auto"; dir.style.alignContent = "center";
        dir.append(el("table", "", `<tr>${t.cols.map(c => `<th>${c}</th>`).join("")}</tr>` + t.linhas.map(l => {
          const m = Math.min(...l.slice(1).map(num));
          return `<tr>${l.map((c, j) => `<td class="${j && num(c) === m ? "min" : ""}">${c}</td>`).join("")}</tr>`;
        }).join("")));
      } else if (s.dash) {
        dir.classList.add("comdash");
        dir.append(el("div", "", ""), el("div", "serie"));
        dir.lastChild.dataset.t = "RECEBIDO NO BROKER · e a confirmação na placa";
      } else {
        const c = el("div", "consola"); c.dataset.t = "ENVIADO → RESPOSTA";
        // slides BLE: as respostas sao o que interessa, o painel de cima fica maior
        if ((s.acoes || []).some(a => a.tipo.startsWith("ble_"))) dir.classList.add("ble");
        const sr = el("div", "serie"); sr.dataset.t = "PLACA · porta série";
        dir.append(c, sr);
      }
      d.append(dir);
    }
    palco.append(d);
  });
  [...new Set(G.filter(s => s.ato).map(s => s.ato))].forEach(a => { const i = el("i"); i.dataset.a = a; i.title = a; atos.append(i); });
}

/*
  Destaques: cada slide tem no guiao.json "prova": { requisito: [{ src, re, n }] }. O bocado da linha
  que bate com a expressao fica marcado com o codigo do requisito; n = quantas linhas ficam marcadas.
*/
function marcas(s, ev) {
  const m = [];
  for (const [r, regras] of Object.entries(s.prova || {})) regras.forEach((p, i) => {
    if (p.src !== ev.src) return;
    const x = new RegExp(p.re).exec(ev.text);
    if (x && x[0]) m.push({ r, i, n: p.n || 1, a: x.index, b: x.index + x[0].length });
  });
  return m.sort((x, y) => x.a - y.a).filter((x, k, t) => !k || x.a >= t[k - 1].b);
}

function texto(t, ms, f) {
  let h = "", p = 0;
  for (const m of ms) {
    h += f(t.slice(p, m.a)) + `<mark data-r="${m.r}" data-k="${m.r}/${m.i}">${esc(t.slice(m.a, m.b).replace(/"/g, ""))}<sup>${m.r}</sup></mark>`;
    p = m.b;
  }
  return h + f(t.slice(p));
}

function line(ev, ms) {
  const l = el("div", "l " + ev.src + (ev.d === ">" ? " env" : ev.d === "<" ? " rec" : "") + (ev.erro ? " erro" : ""));
  if (ev.src === "nota") l.innerHTML = `<span class="x">${esc(ev.text)}</span>`;
  else l.innerHTML = `<span class="s">${ev.src}</span><span class="d">${ev.d === ">" ? "→" : ev.d === "<" ? "←" : "·"}</span><span class="x">${texto(ev.text, ms, pretty)}</span>`;
  return l;
}

// cores do monitor do ESP-IDF: I verde, W amarelo, E vermelho, o resto (ROM, bootloader) sem cor
function linhaSerie(ev, ms) {
  const n = /^([IWEDV]) \(/.exec(ev.text);
  return el("div", "l " + (n ? n[1] : ""), texto(ev.text, ms, esc));
}

// o JSON inteiro nao se le a distancia: fica uma linha curta com o que interessa
function resumo(ev, s) {
  if (ev.src === "coap") return { ...ev, text: ev.text.replace(/^([\d:.]+ )?[\d.]+:\d+ (?=CON|NON|ACK)/, "").replace(/path=\S+ /, "").replace(/ fv=\S* bat=\S*/, "") };
  if (ev.src !== "mqtt" || ev.d !== "<") return ev;
  try {
    const j = JSON.parse(ev.text.slice(ev.text.indexOf("{")));
    if (ev.text.startsWith("telemetry")) return { ...ev, text: `seq ${j.seq} · ${j.temperature_c.toFixed(2)} °C · ${j.humidity_pct.toFixed(2)} % · bateria ${j.battery_pct} % · pendentes ${j.pending}` + (s.dash ? ` · ${j.utc || "sem hora"} · boot ${j.boot_id}` : "") };
    if (ev.text.startsWith("config/status")) {
      const c = j.config || {};
      return { ...ev, text: `config/status  "result":"${j.result}"` + (c.sample_period_s ? `  ${c.sample_period_s} s` : "") + (c.telemetry_uri ? `  ${c.telemetry_uri}` : "") };
    }
  } catch (e) { /* fica como veio */ }
  return ev;
}

// junta a linha e tira as mais antigas quando ja nao cabe; as destacadas sao as ultimas a sair
function push(box, node, ms) {
  box.append(node);
  // uma linha da serie so ocupa duas se a prova ficasse cortada
  if ([...node.querySelectorAll("mark")].some(m => m.getBoundingClientRect().right > box.getBoundingClientRect().right - 16)) node.classList.add("quebra");
  for (const m of ms) {
    const iguais = [...box.querySelectorAll("mark")].filter(x => x.dataset.k === m.r + "/" + m.i);
    iguais.slice(0, Math.max(0, iguais.length - m.n)).forEach(x => { $("sup", x).remove(); x.replaceWith(...x.childNodes); });
  }
  while (box.scrollHeight > box.clientHeight + 1 && box.children.length > 1)
    ([...box.children].slice(0, -1).find(l => !$("mark", l)) || box.firstChild).remove();
}

function onEvent(ev) {
  if (ev.gravado) selo("GRAVADO NO ENSAIO");
  if (ev.contagem) return contagem(ev.contagem, ev.rotulo);
  // o mosquitto_sub tambem ouve o nosso proprio pedido: nao e uma resposta da placa
  if (ev.src === "mqtt" && ev.d === "<" && ev.text.startsWith("config/set")) return;
  TODOS.push(ev); if (TODOS.length > 3000) TODOS.shift();
  const sl = document.querySelector(".slide.on"); if (sl) mostra(ev, sl, G[cur], false);
}

function mostra(ev, sl, s, atrasado) {
  const consola = $(".consola", sl), serie = $(".serie", sl);
  ev = resumo(ev, s);
  const ms = marcas(s, ev);
  if (atrasado && !ms.length) return;
  if (ev.src === "serie") {
    if (!serie || (s.dash && !/confirmada/.test(ev.text))) return;
    push(serie, linhaSerie(ev, ms), ms);
  } else if (s.dash) {
    if (ev.src !== "mqtt" || !ev.text.startsWith("seq")) return;
    push(serie, el("div", "l mqtt", texto(ev.text, ms, pretty)), ms);
  } else {
    // acoes de um slide anterior que ainda estao a correr nao entram neste painel
    if (!consola || (!atrasado && ev.slide !== s.id && !(ev.src === "mqtt" && ev.d === "<"))) return;
    // a resposta BLE fica na linha do pedido
    const pedido = ev.src === "ble" && ev.d === "<" && [...consola.querySelectorAll(".l.ble.env:not(.resp)")].pop();
    if (pedido) {
      pedido.classList.add("resp"); $(".x", pedido).insertAdjacentHTML("beforeend", ` <i class="r ${ev.erro ? "mau" : ""}">← ${texto(ev.text, ms, pretty)}</i>`);
      push(consola, pedido, ms);
    } else {
      const l = line(ev, ms), tele = ev.src === "mqtt" && ev.text.startsWith("seq");
      // nos slides BLE a telemetria de fundo so empurrava as leituras para fora
      if (tele && consola.parentElement.classList.contains("ble") && !ms.length) return;
      // da telemetria de fundo so fica a ultima leitura, para nao empurrar os pedidos e as provas
      if (tele) { l.classList.add("tele"); consola.querySelectorAll(".tele").forEach(x => $("mark", x) || x.remove()); }
      push(consola, l, ms);
    }
  }
  ms.forEach(m => { const c = [...sl.querySelectorAll(".req")].find(x => x.dataset.r === m.r); if (c) c.classList.add("visto"); });
  foca(sl);
}

// ------------------------------------------------------------------ requisito aberto
let reqTimer = null;
function abre(sl, k) {
  const c = [...sl.querySelectorAll(".req")]; if (!c.length) return;
  k = Math.max(0, Math.min(c.length - 1, k));
  c.forEach((x, j) => { x.classList.toggle("aberto", j === k); if (j < k) x.classList.add("feito"); });
  sl.querySelectorAll(".quadro").forEach(q => {
    const on = q.dataset.r === c[k].dataset.r, v = $("video", q);
    if (v && on && !q.classList.contains("on")) { v.currentTime = 0; v.play(); } else if (v && !on) v.pause();
    q.classList.toggle("on", on);
  });
  foca(sl);
  avisa();
}
const aberto = sl => [...sl.querySelectorAll(".req")].findIndex(x => x.classList.contains("aberto"));

// as provas do requisito aberto ficam mais fortes do que as dos outros
function foca(sl) {
  const a = $(".req.aberto", sl);
  sl.querySelectorAll("mark").forEach(m => m.classList.toggle("foco", !!a && m.dataset.r === a.dataset.r));
}

let pausa = false, vaiAtual = null;
function ateOk(s) {
  const n = (entrada[s.id] || {}).n || 0;
  let i = 0;
  for (const e of TODOS) if (e.id >= n && e.src === "serie" && i < s.ate.length && e.text.includes(s.ate[i])) i++;
  return i >= s.ate.length;
}
/* Os requisitos passam a mao (→, PageDown ou clique). Enquanto a prova de um requisito nao chega
   da placa, a caixa mostra ⏳ e as notas dizem "à espera da placa". */
function percorre(sl, s, avanca, ultimo) {
  clearTimeout(reqTimer); vaiAtual = null;
  const cx = [...sl.querySelectorAll(".req")]; if (!cx.length) return;
  cx.forEach(x => x.classList.remove("aberto", "feito"));
  const vai = k => {
    clearTimeout(reqTimer);
    vaiAtual = vai;
    abre(sl, k);
    const t0 = Date.now();
    const olha = () => {
      const c = cx[k];
      const falta = !!(s.prova || {})[c.dataset.r] && !c.classList.contains("visto");
      conta(c, pausa ? "II" : falta ? "⏳" : "", null);
      $("#pista").textContent = pausa ? "PAUSA (P retoma)" : falta && Date.now() - t0 > 3000 ? "à espera da placa…" : s.pista || "";
      reqTimer = setTimeout(olha, 250);
    };
    olha();
  };
  vai(ultimo ? cx.length - 1 : 0);   // ao recuar para um slide, abre o ultimo requisito dele
}

// segundos que faltam na caixa aberta; as notas recebem o fim previsto (null = a espera)
let FIM = null, ESPERA = false;
function conta(c, txt, fim) {
  const b = $(".seg", c); if (b && b.textContent !== txt) b.textContent = txt;
  const espera = txt === "⏳";
  if (espera !== ESPERA || (fim && Math.abs(fim - (FIM || 0)) > 500)) { FIM = fim; ESPERA = espera; avisa(); }
}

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
  if (old) { old.classList.remove("on"); if (i > cur) old.classList.add("saiu"); old.querySelectorAll("video").forEach(v => v.pause()); }
  cur = i; const s = G[i], sl = document.querySelectorAll(".slide")[i];
  sl.classList.remove("saiu"); sl.classList.add("on");
  if (ESPELHO) clearTimeout(reqTimer); else percorre(sl, s, fire);
  avisa();
  const v = $(".figura video", sl); if (v) v.play();
  if (s.dash && !$("iframe", sl)) {
    const f = el("iframe", "dash"); f.src = info.sim ? "/dash/index.html?demo" : "/dash/index.html?broker=ws://localhost:9001&topic=econode/1019/";
    $(".dir > div", sl).replaceWith(f);
  }
  if (s.tipo === "fecho") sl.querySelectorAll(".item").forEach((r, k) => { r.classList.remove("aceso"); if (!r.classList.contains("falta")) setTimeout(() => r.classList.add("aceso"), 400 + k * 70); });
  // o que interessa pode ter chegado durante os slides anteriores (a reversao, por exemplo)
  if (s.desde && entrada[s.desde] && !entrada[s.id]) {
    const i0 = entrada[s.desde].n; TODOS.filter(e => e.id >= i0).forEach(e => mostra(e, sl, s, true));
  }
  if (!entrada[s.id]) entrada[s.id] = { n: TODOS.length ? TODOS[TODOS.length - 1].id + 1 : 0 };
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

// as teclas vem do teclado ou da janela das notas (notas.html)
function tecla(k, ctrl) {
  // → passa ao requisito seguinte do slide; no ultimo (ou sem requisitos), ao slide seguinte
  if (k === "ArrowRight" || k === " " || k === "PageDown") {
    const sl = document.querySelector(".slide.on"), n = sl ? sl.querySelectorAll(".req").length : 0, a = sl ? aberto(sl) : -1;
    if (vaiAtual && n && a < n - 1) vaiAtual(a + 1); else show(cur + 1, true);
  }
  // ← volta ao requisito anterior; no primeiro, ao slide anterior
  else if (k === "ArrowLeft" || k === "PageUp") {
    const sl = document.querySelector(".slide.on"), a = sl ? aberto(sl) : -1;
    if (vaiAtual && a > 0) vaiAtual(a - 1); else { show(cur - 1, false); const s2 = document.querySelector(".slide.on"); if (s2) percorre(s2, G[cur], false, true); }
  }
  else if (k === "ArrowDown" || k === "ArrowUp") {
    clearTimeout(reqTimer); FIM = null;
    const sl = document.querySelector(".slide.on"); sl.querySelectorAll(".seg").forEach(b => b.textContent = ""); abre(sl, aberto(sl) + (k === "ArrowDown" ? 1 : -1));
  }
  else if (k === "a" || k === "A") post("/api/act", { slide: G[cur].id, acoes: G[cur].acoes || [] });
  else if ((k === "c" || k === "C") && !ctrl && G[cur].tipo === "prompt") navigator.clipboard.writeText(PROMPT).then(() => $("#pista").textContent = "prompt copiado");
  else if (k === "f" || k === "F") post("/api/replay", { slide: G[cur].id });
  else if (k === "p" || k === "P") { pausa = !pausa; if (!pausa) $("#pista").textContent = G[cur].pista || ""; }
  else if (k === "r" || k === "R") { t0 = null; $("#relogio").textContent = "10:00"; $("#relogio").className = ""; vistos.clear(); Object.keys(entrada).forEach(k => delete entrada[k]); }
  else return false;
  avisa();
  return true;
}
document.addEventListener("keydown", e => { if (!ESPELHO && tecla(e.key, e.ctrlKey) && e.key !== "c") e.preventDefault(); });

// janela das notas (notas.html, no ecra do portatil): recebe o slide e o requisito abertos
// recados entre janelas pelo servidor (as janelas podem ser de perfis de browser diferentes)
const CANAL = { onmessage: null, postMessage: m => fetch("/api/canal", { method: "POST", body: JSON.stringify(m) }).catch(() => {}) };
function avisa() {
  if (ESPELHO) return;
  const sl = document.querySelector(".slide.on"), a = sl && $(".req.aberto", sl);
  CANAL.postMessage({ cur, req: a ? a.dataset.r : null, t0, pausa, fim: FIM, espera: ESPERA });
}
CANAL.onmessage = m => {
  if (ESPELHO) { if ("cur" in m.data) segue(m.data); return; }
  if (m.data.tecla) tecla(m.data.tecla, false); else if (m.data.ola) avisa();
};
function segue(d) {
  if (!G.length) return;
  if (d.cur !== cur) show(d.cur, false);
  t0 = d.t0;
  const sl = document.querySelector(".slide.on"); if (!sl) return;
  const k = [...sl.querySelectorAll(".req")].findIndex(x => x.dataset.r === d.req);
  if (k >= 0) abre(sl, k);
}

(async function () {
  let reqs;
  [G, reqs, info] = await Promise.all(["guiao.json", "requisitos.json", "/api/info"].map(u => fetch(u).then(r => r.json())));
  // o tempo de um slide com requisitos e a soma dos tempos dos seus requisitos
  G.forEach(s => { if (s.tempo == null) s.tempo = (s.fala || []).reduce((t, f) => t + (f.tempo || 0), 0); });
  reqs.forEach(r => REQ[r.id] = r);
  PROMPT = await fetch("prompt.md").then(r => r.ok ? r.text() : "");
  build();
  if (info.sim) selo("SIMULAÇÃO · SEM PLACA");
  const pre = i => $("#pre").innerHTML = i.preflight.map(p => `<span class="${p[1] ? "ok" : "ko"}">${p[1] ? "✓" : "✗"} ${p[0]}${p[2] ? " · " + p[2] : ""}</span>`).join("");
  pre(info);
  // na capa a verificacao repete-se: a fila da placa esvazia enquanto se espera
  setInterval(() => { if (cur === 0 && !ESPELHO) fetch("/api/info").then(r => r.json()).then(pre).catch(() => {}); }, 2000);
  show(0, false);
  // recarregada a meio (F5): volta ao slide e ao requisito onde estava, sem repetir as acoes
  const u = info.ultimo;
  if (!ESPELHO && u && u.cur > 0 && u.cur < G.length) {
    t0 = u.t0 || null;
    show(u.cur, false);
    const sl = document.querySelector(".slide.on"), k = [...sl.querySelectorAll(".req")].findIndex(x => x.dataset.r === u.req);
    if (vaiAtual && k > 0) vaiAtual(k);
  }
  new EventSource("/events").onmessage = m => {
    const d = JSON.parse(m.data);
    if (d.canal) CANAL.onmessage({ data: d.canal }); else onEvent(d);
  };
  // as notas podem abrir antes ou depois: o estado vai de 2 em 2 s, alem de a cada mudanca
  if (ESPELHO) setTimeout(() => CANAL.postMessage({ ola: 1 }), 500); else setInterval(avisa, 2000);
  setInterval(clock, 250);
})();
