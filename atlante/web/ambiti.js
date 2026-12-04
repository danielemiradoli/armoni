{
// I livelli degli ambiti: la vista di web/ambiti.json (da src/ambiti.py) e dei file
// che la base pubblica per «Cerca un tema». Nessuna AI: i numeri vengono dai file,
// le frasi sono modelli fissi riempiti con i numeri.
//
// La pagina non nomina nessun ambito: l'elenco, le larghezze e i motivi dei livelli
// vuoti stanno nella configurazione (data/ambiti.json). Un test lo verifica.
const $ = s => document.querySelector(s);
const probe = document.createElement('i'); probe.style.display = 'none'; document.body.appendChild(probe);
const css = v => { probe.style.color = `var(${v})`; return getComputedStyle(probe).color; };
const el = (t, a = {}, ...f) => { const n = document.createElement(t);
  for (const [k, v] of Object.entries(a)) { if (k === 'class') n.className = v; else if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else if (v !== undefined && v !== null) n.setAttribute(k, v); }
  n.append(...f.flat().filter(x => x !== null && x !== undefined && x !== false)); return n; };
// I numeri si scrivono con il punto delle migliaia a mano: toLocaleString dipende
// dai dati di localizzazione del browser, e dove mancano stampa «7941» invece di «7.941».
const num = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
const anno = y => y < 0 ? `${-y} a.C.` : String(y);
const pct = (a, b) => b ? `${Math.round(100 * a / b)}%` : '—';
// Tre colori per i dati, non piú: con sei livelli accesi la mappa non si legge.
// Sono i colori che l'Atlante usa già per i contenuti; il rosso di ferro resta
// quello di ciò che è scelto e non diventa un livello.
const TINTE = ['--tinta1', '--tinta2', '--tinta3'];
const MAX_ACCESI = TINTE.length;

let AMB = null, CAT = [], TERRE = null;
const NODI = new Map(), PAC = new Map();
const S = {acc: [], letto: null, giu: [], rot: [-40, -22], k: 1, manuale: false};

// Il globo guarda dove stanno i pezzi del livello aperto, e si rigira quando si
// scende nell'albero: la porcellana tenera sta in Europa, e restando sull'Asia si
// vedeva un globo quasi vuoto. Appena qualcuno gira il globo da se', il globo resta
// dove l'ha messo: la sua scelta vale piu' della nostra.
/* Un livello nell'Atlante: si sceglie solo la vista (l'epoca con più pezzi datati, il luogo principale), perché
   l'Atlante mostra i pezzi dei suoi fili e non tutti quelli dell'ambito. Si apre sul confronto fra i due fili: quale
   filo corrisponda a un ambito lo direbbero i dati, non il suo nome, e la pagina non nomina gli ambiti. */
function nellAtlante(d) {
  const q = d.quarti || [], tot = q.reduce((t, [, n]) => t + n, 0);
  let anno = 1640, w = 50;
  if (tot) { const quantile = f => { let c = 0; for (const [a, n] of q) { c += n; if (c >= f * tot) return a; } return q.at(-1)[0]; };
    const passo = AMB.quarto || 25, a25 = quantile(.25), a50 = quantile(.5), a75 = quantile(.75);
    anno = a50 + passo / 2; w = [10, 25, 50, 100].find(x => x >= (a75 - a25 + passo) / 2) || 100; }
  const l = (d.luoghi || []).find(l => l.lat != null);
  return `index.html?filo=confronto#ricerca&y=${Math.round(anno)}&w=${w}${l ? `&r=${Math.round(-l.lon)},${Math.round(-l.lat)}` : ''}`;
}
function inquadra(d) {
  if (S.manuale || !d || !d.luoghi.length) return;
  let x = 0, y = 0, z = 0, n = 0;
  for (const p of d.luoghi) {
    const la = p.lat * Math.PI / 180, lo = p.lon * Math.PI / 180;
    x += Math.cos(la) * Math.cos(lo) * p.pezzi; y += Math.cos(la) * Math.sin(lo) * p.pezzi;
    z += Math.sin(la) * p.pezzi; n += p.pezzi;
  }
  if (!n) return;
  S.rot = [-Math.atan2(y, x) * 180 / Math.PI, -Math.atan2(z, Math.hypot(x, y)) * 180 / Math.PI];
}

const livello = id => AMB.livelli.find(l => l.id === id);
const tinta = id => TINTE[S.acc.indexOf(id)] || '--mute';
// Il nome di un livello sul globo: se si e' scesi nell'albero, il globo disegna il
// concetto in cui si e' scesi, e la legenda deve dire quello, non l'ambito intero.
const nomeCorrente = id => id === S.letto && S.giu.length
  ? `${livello(id).nome} › ${CAT[S.giu[S.giu.length - 1]].e[0]}` : livello(id).nome;

// ── i dati di un nodo: la radice di un livello, oppure un concetto dentro l'albero ──
async function pacchetto(f) {
  if (!PAC.has(f)) PAC.set(f, fetch(`domanda/temi/${f}.json`).then(r => r.json()));
  return PAC.get(f);
}
function luogoDi(j) {
  const c = CAT[j]; if (!c || c.lat === undefined || c.lat === null) return null;
  return {nome: c.e[0], q: c.q || null, lat: +c.lat, lon: +c.lon};
}
function figliDi(i) {
  const c = CAT[i]; if (!c) return [];
  return (c.giu || []).filter(j => CAT[j] && CAT[j].k === c.k).map(j => ({i: j, nome: CAT[j].e[0], n: CAT[j].n}));
}
async function nodo(id, giu) {
  const chiave = `${id}|${giu.join('.')}`;
  if (NODI.has(chiave)) return NODI.get(chiave);
  const l = livello(id);
  let d;
  if (!giu.length) {
    // la radice: i conteggi li ha già fatti src/ambiti.py, che toglie i doppioni
    // fra le radici di uno stesso ambito (un pezzo di lacca che dichiara anche la resina)
    d = {pezzi: l.pezzi, con_data: l.con_data, con_luogo: l.con_luogo, vaghi: l.vaghi, quarti: l.quarti,
         luoghi: l.luoghi.map(x => ({nome: x.nome, q: x.q, lat: +x.lat, lon: +x.lon,
                                     pezzi: x.pezzi, scritto: x.scritto})),
         i: l.radici.length === 1 ? l.radici[0].i : null,
         figli: l.radici.length > 1 ? l.radici.map(r => ({i: r.i, nome: r.nome, n: r.pezzi}))
                                    : (l.radici.length ? figliDi(l.radici[0].i) : [])};
  } else {
    // Scendendo nell'albero si legge il sommario che la base pubblica per ogni tema:
    // i conteggi sono già fatti là, e la pagina non scarica i pezzi per contarli.
    // Colonna 8 di «fonti»: i pezzi senza un luogo, fonte per fonte.
    const i = giu[giu.length - 1], s = (await pacchetto(CAT[i].f))[i] || {};
    const senza = (s.fonti || []).reduce((a, f) => a + f[8], 0);
    d = {pezzi: s.n || 0, con_data: s.nd || 0, con_luogo: (s.n || 0) - senza, vaghi: s.vaghi || 0, i,
         quarti: Object.entries(s.q || {}).map(([a, n]) => [+a, n]).sort((a, b) => a[0] - b[0]),
         luoghi: (s.lu || []).map(([j, n, scritto]) => { const p = luogoDi(j); return p && {...p, pezzi: n, scritto}; })
                   .filter(Boolean),
         figli: figliDi(i)};
  }
  NODI.set(chiave, d); return d;
}
const nodoLetto = () => NODI.get(`${S.letto}|${S.giu.join('.')}`);
const nodoDi = id => NODI.get(`${id}|${id === S.letto ? S.giu.join('.') : ''}`);

async function assicura() {
  const da = S.acc.map(id => nodo(id, id === S.letto ? S.giu : []));
  if (S.letto && !S.acc.includes(S.letto)) da.push(nodo(S.letto, S.giu));
  await Promise.all(da);
}

// ── l'indirizzo della pagina tiene la vista: si salva e si condivide ───────────
function scriviHash() {
  const q = new URLSearchParams();
  if (S.acc.length) q.set('a', S.acc.join('.'));
  if (S.letto) q.set('l', S.letto);
  if (S.giu.length) q.set('g', S.giu.join('.'));
  const s = q.toString();
  if (location.hash.slice(1) !== s) history.replaceState(null, '', `#${s}`);
}
function leggiHash() {
  const q = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
  const ids = new Set(AMB.livelli.map(l => l.id));
  S.acc = (q.a || '').split('.').filter(x => ids.has(x)).slice(0, MAX_ACCESI);
  S.letto = ids.has(q.l) ? q.l : null;
  S.giu = (q.g || '').split('.').filter(x => /^\d+$/.test(x)).map(Number).filter(i => CAT[i]);
  if (!S.letto) { S.letto = (AMB.livelli.find(l => l.pezzi) || AMB.livelli[0]).id; S.giu = []; }
  if (!S.acc.length && livello(S.letto).pezzi) S.acc = [S.letto];
}

// ── i livelli, a sinistra ──────────────────────────────────────────────────────
function renderLivelli() {
  const gruppi = [['materia', $('#liv-materia'), 'Per materia', 'I pezzi raccolti secondo il materiale o la tecnica che la fonte dichiara, con il vocabolario Getty AAT.'],
                  ['disciplina', $('#liv-disciplina'), 'Per disciplina', 'Per ordinare i pezzi per disciplina serve il tipo d\'oggetto, che la base non classifica ancora.']];
  for (const [larghezza, dove, titolo, spiega] of gruppi) {
    const liv = AMB.livelli.filter(l => l.larghezza === larghezza);
    if (!liv.length) { dove.replaceChildren(); continue; }
    const figli = [el('h4', {}, titolo), el('p', {class: 'sub', style: 'margin:0 0 6px'}, spiega)];
    // un gruppo tutto vuoto è lavoro in preparazione: una riga con i nomi, e il perché a richiesta
    if (liv.every(l => !l.pezzi)) {
      figli.push(el('details', {class: 'preparazione'}, el('summary', {}, 'In preparazione: ', liv.map(l => l.nome.toLowerCase()).join(', ')),
        ...liv.map(l => el('div', {class: 'vuoto', 'data-letto': S.letto === l.id ? 'si' : 'no'},
          el('button', {class: 'vnome', onclick: () => leggi(l.id)}, l.nome),
          el('span', {class: 'perche'}, l.attesa || 'Nessuna radice dichiarata.')))));
      dove.replaceChildren(...figli); continue;
    }
    for (const l of liv) {
      if (!l.pezzi) {
        figli.push(el('div', {class: 'vuoto', 'data-letto': S.letto === l.id ? 'si' : 'no'},
          el('button', {class: 'vnome', onclick: () => leggi(l.id)}, l.nome),
          el('span', {class: 'perche'}, l.attesa || 'Nessuna radice dichiarata.')));
        continue;
      }
      const acceso = S.acc.includes(l.id), pieno = S.acc.length >= MAX_ACCESI && !acceso;
      figli.push(el('div', {class: 'lv', 'data-letto': S.letto === l.id ? 'si' : 'no'},
        el('input', {type: 'checkbox', checked: acceso ? '' : null, disabled: pieno ? '' : null,
          'aria-label': `Mostra ${l.nome} sul globo`, title: pieno ? `Tre livelli alla volta: spegnine uno` : '',
          onchange: e => accendi(l.id, e.target.checked)}),
        el('span', {class: 'pal', style: acceso ? `background:var(${tinta(l.id)});border-color:var(${tinta(l.id)})` : 'border-color:var(--line)'}),
        el('button', {class: 'nome', onclick: () => leggi(l.id)}, l.nome),
        el('span', {class: 'n'}, num(l.pezzi))));
    }
    dove.replaceChildren(...figli);
  }
  $('#liv-nota').textContent = AMB.conteggio;
}
function accendi(id, si) {
  if (si) { if (S.acc.length >= MAX_ACCESI) return; S.acc = [...S.acc, id]; }
  else S.acc = S.acc.filter(x => x !== id);
  aggiorna();
}
// Aprire un livello lo accende anche sul globo, se c'e' posto: leggere i numeri di
// un livello mentre il globo ne disegna un altro era il modo piu' facile di
// prendere i cerchi di uno per i pezzi dell'altro.
function leggi(id) {
  if (S.letto !== id) { S.letto = id; S.giu = []; }
  if (livello(id).pezzi && !S.acc.includes(id) && S.acc.length < MAX_ACCESI) S.acc = [...S.acc, id];
  aggiorna();
}
function scendi(i) { S.giu = [...S.giu, i]; aggiorna(); }
function risali(n) { S.giu = S.giu.slice(0, n); aggiorna(); }

// ── la lettura, a destra ───────────────────────────────────────────────────────
function renderLettura() {
  const l = livello(S.letto), fuori = [];
  if (!l.pezzi) {
    $('#let').replaceChildren(
      el('h2', {}, l.nome),
      el('p', {class: 'att'}, l.attesa || 'Nessuna radice dichiarata.'),
      el('p', {class: 'sub'}, 'Un livello vuoto è un silenzio delle fonti, o un dato che manca al modello. Si mostra come tale: tenerlo fuori finché non ha pezzi nasconderebbe proprio ciò che questa pagina serve a far vedere.'));
    return;
  }
  const d = nodoLetto(); if (!d) return;
  const nome = S.giu.length ? CAT[S.giu[S.giu.length - 1]].e[0] : l.nome;

  const briciole = [el('button', {onclick: () => risali(0)}, l.nome)];
  S.giu.forEach((i, k) => { briciole.push(el('span', {}, ' › '));
    briciole.push(k === S.giu.length - 1 ? el('b', {}, CAT[i].e[0]) : el('button', {onclick: () => risali(k + 1)}, CAT[i].e[0])); });

  fuori.push(el('h2', {}, nome),
    S.acc.includes(S.letto) ? null : el('p', {class: 'att'},
      'Questo livello non è acceso sul globo: i cerchi che vedi sono di un altro livello. ',
      S.acc.length < MAX_ACCESI
        ? el('button', {style: 'min-height:30px;padding:3px 9px;font-size:14px;margin-top:6px',
            onclick: () => accendi(S.letto, true)}, 'Accendilo')
        : el('span', {class: 'sub', style: 'display:block;margin-top:4px'},
            `${MAX_ACCESI} livelli alla volta: spegnine uno a sinistra.`)),
    S.giu.length ? el('p', {class: 'briciole'}, briciole) : null,
    el('p', {class: 'big'}, num(d.pezzi)),
    el('p', {class: 'sub'}, `${l.conta} distinti, contando anche i temi più specifici`),
    el('dl', {class: 'kv'},
      el('dt', {}, 'con una data'), el('dd', {}, `${num(d.con_data)} (${pct(d.con_data, d.pezzi)})`),
      el('dt', {}, 'con un luogo'), el('dd', {}, `${num(d.con_luogo)} (${pct(d.con_luogo, d.pezzi)})`),
      el('dt', {}, 'luoghi distinti'), el('dd', {}, num(d.luoghi.length))));

  if (d.figli.length) {
    const mostra = d.figli.filter(f => f.n).slice(0, 10);
    fuori.push(el('h3', {class: 'sez'}, 'Scendi'),
      el('p', {class: 'sub', style: 'margin:0 0 6px'}, S.giu.length || livello(S.letto).radici.length === 1
        ? 'Le suddivisioni vengono dal vocabolario Getty AAT, attraverso Wikidata: nessun albero è inventato.'
        : 'Questo ambito ha più di una radice: il primo passo sono le sue radici.'),
      el('div', {class: 'giu'}, mostra.map(f => el('button', {onclick: () => scendi(f.i)},
        el('span', {}, f.nome), el('span', {class: 'n'}, num(f.n))))),
      d.figli.filter(f => f.n).length > mostra.length
        ? el('p', {class: 'sub', style: 'margin-top:6px'}, `Altre ${num(d.figli.filter(f => f.n).length - mostra.length)} suddivisioni con pezzi: si vedono nei Temi.`) : null);
  } else {
    fuori.push(el('h3', {class: 'sez'}, 'Scendi'),
      el('p', {class: 'sub'}, 'Non ci sono suddivisioni più specifiche con pezzi: qui l\'albero finisce.'));
  }

  if (d.luoghi.length) {
    const max = d.luoghi[0].pezzi;
    fuori.push(el('h3', {class: 'sez'}, 'Dove'),
      el('div', {}, d.luoghi.slice(0, 8).map(p => el('div', {class: 'riga'},
        el('span', {}, el('span', {class: 'b', style: `width:${Math.max(2, 100 * p.pezzi / max)}%`}), p.nome,
          p.scritto !== undefined && p.scritto < p.pezzi
            ? el('span', {class: 'sub'}, ` · ${num(p.scritto)} dal catalogo`) : null),
        el('span', {class: 'n'}, num(p.pezzi))))),
      el('p', {class: 'sub', style: 'margin-top:6px'}, `Il luogo è di produzione ed è un territorio, non uno Stato. Dove il numero in grigio è più basso, il catalogo il luogo non lo scrive per tutti i pezzi: per gli altri ArMoni lo ricava, quasi sempre dalla nazionalità di chi li ha fatti. ${num(d.pezzi - d.con_luogo)} ${d.pezzi - d.con_luogo === 1 ? 'pezzo non ha' : 'pezzi non hanno'} nessun luogo: sul globo non ${d.pezzi - d.con_luogo === 1 ? 'si vede' : 'si vedono'}.`));
  }

  if (d.quarti.length) { const g = tempo(d); fuori.push(el('h3', {class: 'sez'}, 'Quando'), g, el('p', {class: 'sub'},
    `Un ${g.dataset.passo} per barra. Nel grafico stanno solo i pezzi che una datazione colloca nel tempo: `
    + `${num(d.vaghi || 0)} restano fuori, ${num(d.pezzi - d.con_data)} senza data e `
    + `${num((d.vaghi || 0) - (d.pezzi - d.con_data))} con una datazione più larga.`)); }

  if (S.acc.length > 1) fuori.push(...confronto());

  fuori.push(el('h3', {class: 'sez'}, 'Da dove vengono questi numeri'),
    el('p', {class: 'sub'}, 'I pezzi sono quelli dei cataloghi letti dalla base: i numeri dicono che cosa queste collezioni conservano e descrivono, non quanto si produceva. L\'appartenenza a un ambito è dichiarata dalla fonte, che scrive il materiale o la tecnica; la discesa nell\'albero viene da ', AMB.fonte, '.'));

  const atl = el('a', {class: 'sec', href: nellAtlante(d), title: 'L\'Atlante mostra solo i pezzi dei suoi fili: si apre sul confronto fra i due, nell\'epoca e nel luogo in cui questo livello ha più pezzi'}, 'Apri nell\'Atlante');
  if (d.i !== null && d.i !== undefined) fuori.push(el('p', {class: 'azioni'},
    el('a', {href: `domanda/#t=${d.i}`}, 'Vedi i pezzi nei Temi'), atl));
  else fuori.push(el('p', {class: 'azioni'}, atl),
    el('p', {class: 'sub'}, 'Questo ambito mette insieme più radici: per vedere i pezzi, scendi su una di esse.'));

  $('#let').replaceChildren(...fuori.filter(Boolean));
}
function tempo(d) {
  const w = 300, h = 92, m = 16;
  // Con 2.300 anni sullo stesso asse, un quarto di secolo e' meno di un pixel e la
  // forma dei dati sparisce. Oltre gli 800 anni si raggruppa per secolo, e la frase
  // sotto il grafico dice quale passo si sta guardando.
  const largo = d.quarti[d.quarti.length - 1][0] - d.quarti[0][0] > 800;
  const passo = largo ? 100 : AMB.quarto, gruppi = new Map();
  for (const [q, n] of d.quarti) { const k = Math.floor(q / passo) * passo; gruppi.set(k, (gruppi.get(k) || 0) + n); }
  const barre = [...gruppi.entries()].sort((a, b) => a[0] - b[0]);
  const a0 = barre[0][0], a1 = barre[barre.length - 1][0] + passo;
  const max = Math.max(...barre.map(q => q[1]));
  const x = v => m + (w - 2 * m) * (v - a0) / Math.max(1, a1 - a0);
  const bw = Math.max(1.5, (w - 2 * m) / Math.max(1, (a1 - a0) / passo) - 1);
  const ns = 'http://www.w3.org/2000/svg';
  const sv = document.createElementNS(ns, 'svg');
  sv.setAttribute('viewBox', `0 0 ${w} ${h}`); sv.setAttribute('id', 'tempo');
  sv.setAttribute('role', 'img');
  sv.setAttribute('aria-label', `Pezzi per ${largo ? 'secolo' : 'quarto di secolo'}, da ${anno(a0)} a ${anno(a1)}; al massimo ${num(max)} in una barra.`);
  for (const [q, n] of barre) {
    const hh = Math.max(1, (h - 26) * n / max), r = document.createElementNS(ns, 'rect');
    r.setAttribute('x', x(q)); r.setAttribute('y', h - 20 - hh); r.setAttribute('width', bw);
    r.setAttribute('height', hh); r.setAttribute('fill', `var(${tinta(S.letto)})`); r.setAttribute('opacity', '.75');
    sv.append(r);
  }
  const base = document.createElementNS(ns, 'line');
  base.setAttribute('x1', m); base.setAttribute('x2', w - m); base.setAttribute('y1', h - 19.5); base.setAttribute('y2', h - 19.5);
  base.setAttribute('stroke', 'var(--line)'); sv.append(base);
  for (const [v, t, an] of [[a0, anno(a0), 'start'], [a1, anno(a1), 'end']]) {
    const tx = document.createElementNS(ns, 'text');
    tx.setAttribute('x', x(v)); tx.setAttribute('y', h - 6); tx.setAttribute('text-anchor', an);
    tx.setAttribute('fill', 'var(--mute)'); tx.setAttribute('font-size', '11'); tx.textContent = t; sv.append(tx);
  }
  const pk = document.createElementNS(ns, 'text');
  pk.setAttribute('x', w - m); pk.setAttribute('y', 11); pk.setAttribute('text-anchor', 'end');
  pk.setAttribute('fill', 'var(--mute)'); pk.setAttribute('font-size', '11');
  pk.textContent = `max ${num(max)} per ${largo ? 'secolo' : 'quarto di secolo'}`; sv.append(pk);
  sv.dataset.passo = largo ? 'secolo' : 'quarto di secolo';
  return sv;
}
function confronto() {
  const per = S.acc.map(id => ({id, nome: nomeCorrente(id), d: nodoDi(id)})).filter(x => x.d);
  const tot = new Map();
  for (const {nome, d} of per) for (const p of d.luoghi) tot.set(p.nome, (tot.get(p.nome) || 0) + p.pezzi);
  const luoghi = [...tot.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8).map(x => x[0]);
  if (!luoghi.length) return [];
  const righe = luoghi.map(n => el('tr', {}, el('td', {}, n),
    ...per.map(({d}) => el('td', {}, num(d.luoghi.find(p => p.nome === n)?.pezzi || 0)))));
  return [el('h3', {class: 'sez'}, 'Dove si incontrano i livelli accesi'),
    el('p', {class: 'sub', style: 'margin:0 0 4px'}, 'Gli stessi luoghi, livello per livello. Un pezzo può stare in più livelli: le colonne non si sommano.'),
    el('table', {class: 'conf'},
      el('thead', {}, el('tr', {}, el('th', {}, 'luogo'), ...per.map(p => el('th', {}, p.nome)))),
      el('tbody', {}, righe))];
}

// ── il globo ───────────────────────────────────────────────────────────────────
const cv = $('#cv'), ctx = cv.getContext('2d');
let W = 0, H = 0, proj = null, path = null, PT = [];
function misura() {
  const b = cv.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1);
  W = b.width; H = b.height; cv.width = W * dpr; cv.height = H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
function draw() {
  if (!W) misura();
  const R = Math.min(W, H) * 0.44 * S.k;
  proj = d3.geoOrthographic().rotate(S.rot).scale(R).translate([W / 2, H / 2]).clipAngle(90);
  path = d3.geoPath(proj, ctx);
  ctx.clearRect(0, 0, W, H);
  ctx.beginPath(); path({type: 'Sphere'});
  ctx.fillStyle = css('--vetro'); ctx.fill(); ctx.strokeStyle = css('--riga'); ctx.lineWidth = 1; ctx.stroke();
  if (TERRE) { ctx.beginPath(); path(TERRE); ctx.fillStyle = css('--biscotto'); ctx.fill();
    ctx.strokeStyle = css('--riga'); ctx.lineWidth = 0.6; ctx.stroke(); }

  const per = S.acc.map(id => ({id, nome: nomeCorrente(id), d: nodoDi(id)})).filter(x => x.d);
  const max = Math.max(1, ...per.flatMap(x => x.d.luoghi.map(p => p.pezzi)));
  const raggio = n => 3 + 13 * Math.sqrt(n / max);
  const insieme = new Map();
  PT = [];
  for (const {id, nome, d} of per) for (const p of d.luoghi) {
    const k = p.nome; if (!insieme.has(k)) insieme.set(k, {nome: k, lat: p.lat, lon: p.lon, per: []});
    insieme.get(k).per.push({id, nome, n: p.pezzi});
  }
  for (const p of [...insieme.values()].sort((a, b) => Math.max(...b.per.map(x => x.n)) - Math.max(...a.per.map(x => x.n)))) {
    const xy = proj([p.lon, p.lat]); if (!xy) continue;
    const d3g = d3.geoDistance([p.lon, p.lat], [-S.rot[0], -S.rot[1]]); if (d3g > Math.PI / 2) continue;
    let rmax = 0;
    for (const v of [...p.per].sort((a, b) => b.n - a.n)) {   // dal cerchio più grande al più piccolo
      const r = raggio(v.n), c = css(tinta(v.id));
      ctx.beginPath(); ctx.arc(xy[0], xy[1], r, 0, 2 * Math.PI);
      ctx.fillStyle = c; ctx.globalAlpha = 0.16; ctx.fill(); ctx.globalAlpha = 1;
      ctx.strokeStyle = c; ctx.lineWidth = 1.6; ctx.stroke();
      rmax = Math.max(rmax, r);
    }
    PT.push({x: xy[0], y: xy[1], r: rmax, p});
  }
}
function renderLegenda() {
  const per = S.acc.map(id => ({id, nome: nomeCorrente(id)}));
  $('#leg').replaceChildren(
    ...(per.length ? per.map(x => el('div', {class: 'r'},
          el('i', {style: `background:var(${tinta(x.id)});border-color:var(${tinta(x.id)})`}), el('span', {}, x.nome)))
      : [el('div', {class: 'r'}, el('span', {class: 'sub'}, 'Nessun livello acceso.'))]),
    el('p', {}, per.length > 1
      ? 'Il cerchio cresce con il numero dei pezzi. Un luogo acceso su due livelli porta due cerchi, uno dentro l\'altro: è lì che i livelli si sovrappongono.'
      : 'Il cerchio cresce con il numero dei pezzi.'));
  const per2 = S.acc.map(id => ({nome: nomeCorrente(id), d: nodoDi(id)})).filter(x => x.d);
  $('#chip').textContent = per2.length
    ? per2.map(x => `${x.nome}: ${num(x.d.pezzi)} pezzi in ${num(x.d.luoghi.length)} luoghi`).join(' · ')
      + '. I pezzi senza luogo non si vedono sul globo.'
    : 'Accendi un livello a sinistra per vederne i luoghi.';
}

// ── trascinare, avvicinare, passare sopra ──────────────────────────────────────
let drag = null;
cv.addEventListener('pointerdown', e => { S.manuale = true; drag = {x: e.clientX, y: e.clientY, r: [...S.rot]}; cv.setPointerCapture(e.pointerId); cv.style.cursor = 'grabbing'; });
cv.addEventListener('pointermove', e => {
  if (drag) { const f = 0.25 / S.k;
    S.rot = [drag.r[0] + (e.clientX - drag.x) * f, Math.max(-90, Math.min(90, drag.r[1] - (e.clientY - drag.y) * f))];
    draw(); return; }
  const b = cv.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top;
  let vicino = null, dmin = 16;
  for (const q of PT) { const d = Math.hypot(q.x - x, q.y - y); if (d < Math.max(q.r, 6) + 4 && d < dmin) { dmin = d; vicino = q; } }
  const tip = $('#tip');
  if (!vicino) { tip.style.display = 'none'; return; }
  tip.replaceChildren(el('b', {}, vicino.p.nome),
    ...vicino.p.per.map(v => el('div', {}, `${v.nome}: ${num(v.n)}`)));
  tip.style.display = 'block';
  tip.style.left = `${Math.min(W - tip.offsetWidth - 8, x + 12)}px`;
  tip.style.top = `${Math.max(8, y - tip.offsetHeight - 10)}px`;
});
cv.addEventListener('pointerup', () => { drag = null; cv.style.cursor = 'grab'; });
cv.addEventListener('pointerleave', () => { $('#tip').style.display = 'none'; });
cv.addEventListener('wheel', e => { e.preventDefault(); zoom(e.deltaY < 0 ? 1.12 : 1 / 1.12); }, {passive: false});
$('#zin').addEventListener('click', () => zoom(1.25));
$('#zout').addEventListener('click', () => zoom(1 / 1.25));
function zoom(f) { S.k = Math.max(0.8, Math.min(6, S.k * f)); draw(); }
cv.setAttribute('tabindex', '0');
cv.setAttribute('role', 'application');
cv.addEventListener('keydown', e => {
  const p = e.shiftKey ? 30 : 10, m = {ArrowLeft: [-p, 0], ArrowRight: [p, 0], ArrowUp: [0, p], ArrowDown: [0, -p]}[e.key];
  if (m) { e.preventDefault(); S.manuale = true;
    S.rot = [S.rot[0] + m[0], Math.max(-90, Math.min(90, S.rot[1] + m[1]))]; draw(); return; }
  if (e.key === '+' || e.key === '-') { e.preventDefault(); zoom(e.key === '+' ? 1.25 : 1 / 1.25); }
});
addEventListener('resize', () => { misura(); draw(); });
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => draw());

// ── il giro completo dopo ogni cambiamento ─────────────────────────────────────
async function aggiorna() {
  renderLivelli(); scriviHash();
  await assicura();
  inquadra(nodoLetto());
  renderLivelli(); renderLettura(); renderLegenda(); draw();
}
Promise.all([fetch('ambiti.json').then(r => r.json()),
             fetch('domanda/catalogo.json').then(r => r.json()),
             fetch('terre.json').then(r => r.json())]).then(([a, cat, terre]) => {
  AMB = a; CAT = cat.concetti;
  TERRE = topojson.feature(terre, terre.objects[Object.keys(terre.objects)[0]]);
  leggiHash();
  misura();
  return aggiorna();
}).catch(err => {
  console.error(err);
  $('#let').replaceChildren(el('p', {class: 'sub'}, 'I dati non si sono caricati. Ricarica la pagina.'));
});
}
