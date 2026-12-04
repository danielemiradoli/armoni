// ArMoni · Cerca un tema. Si parte da un tema e si vede subito il quadro; le domande vengono dopo, come lenti.
// Nessuna AI: i numeri vengono da catalogo.json e dai sommari dei temi (temi/*.json, armoni/indice.py), già contati;
// i pezzi stanno una volta sola in pezzi/*.json e si scaricano solo per l'elenco. Le frasi sono modelli fissi qui sotto.
'use strict';
const $ = s => document.querySelector(s);
const el = (tag, attr = {}, ...figli) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attr)) {
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined && v !== false) e.setAttribute(k, v === true ? '' : v);
  }
  for (const f of figli.flat(Infinity)) if (f !== null && f !== undefined && f !== false) e.append(f.nodeType ? f : document.createTextNode(f));
  return e;
};
const NUM = n => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, '.');  // 8.001 come 36.348: il punto anche nelle migliaia a quattro cifre
const FONTI = {met: 'The Met, New York', cma: 'Cleveland Museum of Art', aic: 'Art Institute of Chicago',
  colbase: 'ColBase, musei nazionali del Giappone', emuseum: 'e뮤지엄, musei della Corea', wd: 'Wikidata'};
// colonne di un pezzo in pezzi/*.json
// in coda, sempre: lo stato di allora (anche vuoto), il codice del pezzo, i suoi fili
const TI = 0, URL = 1, F = 2, D0 = 3, D1 = 4, DS = 5, LU = 6, LS = 7, PE = 8, MA = 9, CU = 10, ME = 11, AL = 12, ID = 13, FILI = 14;
let CAT, C, STATO = {};
const CACHE = {};
const nome = i => C[i].e[0];
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const fonte = f => FONTI[CAT.fonti[f]] || CAT.fonti[f];
// la stessa regola di comune.py (data_precisa): l'incertezza ammessa cresce con l'età del pezzo
const ammessa = (a, b) => Math.max(CAT.parametri.precisa,
  Math.floor(CAT.parametri.precisa_quota * (CAT.parametri.precisa_riferimento - (a + b) / 2)));
const preciso = r => r[D0] !== null && r[D1] - r[D0] <= ammessa(r[D0], r[D1]);
const quota = (a, n) => Math.round(100 * a / Math.max(1, n)) + '%';
const elenco = xs => xs.length < 2 ? xs.join('') : xs.slice(0, -1).join(', ') + ' e ' + xs[xs.length - 1];
const GENERE = {materiale: 'materiale', tecnica: 'tecnica', tipo: "tipo d'opera", luogo: 'luogo', periodo: 'periodo'};

// ---------- la ricerca, in qualunque lingua ----------
const norma = t => (t || '').normalize('NFKC').toLowerCase().replace(/[\-‐–—_/.,;:'’"«»()]/g, ' ').replace(/\s+/g, ' ').trim();
// tutti i nomi in tutte le lingue stanno in etichette.json, scaricato al primo tasto; fino ad allora si cerca nei nomi
let ETICHETTE, ATTESA;
function etichette() {
  ATTESA ||= fetch('etichette.json').then(r => r.json()).then(e => { ETICHETTE = e.map(xs => xs.map(norma)); });
  return ATTESA;
}
function cerca(testo) {
  const ET = ETICHETTE || C.map(v => v.e.map(norma));
  const q = norma(testo);
  if (!q) return [];
  const out = [];
  C.forEach((v, i) => {
    let p = 0;
    for (const e of ET[i]) p = Math.max(p, e === q ? 3 : e.startsWith(q) ? 2 : q.length >= 3 && e.includes(q) ? 1 : 0);
    if (p) out.push([p, v.n, i]);
  });
  return out.sort((a, b) => b[0] - a[0] || b[1] - a[1]).slice(0, 8).map(x => x[2]);
}
function preparaRicerca() {
  const inp = $('#q'), menu = $('#menu');
  let scelte = [], attivo = -1;
  const chiudi = () => { menu.hidden = true; inp.setAttribute('aria-expanded', 'false'); };
  const prendi = i => { chiudi(); inp.value = ''; vai({t: i}); };
  inp.addEventListener('focus', etichette, {once: true});
  inp.addEventListener('input', async () => {
    await etichette().catch(() => null);
    scelte = cerca(inp.value); attivo = -1;
    menu.replaceChildren(...(scelte.length ? scelte.map(i => el('li', {role: 'option', 'aria-selected': 'false', onmousedown: e => { e.preventDefault(); prendi(i); }},
      el('span', {}, nome(i)), el('span', {class: 'k'}, GENERE[C[i].k]), el('span', {class: 'n'}, NUM(C[i].n) + ' pezzi')))
      : [el('li', {}, 'Nessun tema con questo nome nelle collezioni consultate')]));
    menu.hidden = !inp.value.trim();
    inp.setAttribute('aria-expanded', String(!menu.hidden));
  });
  inp.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault(); if (!scelte.length) return;
      attivo = (attivo + (e.key === 'ArrowDown' ? 1 : -1) + scelte.length) % scelte.length;
      [...menu.children].forEach((li, k) => li.setAttribute('aria-selected', String(k === attivo)));
    } else if (e.key === 'Enter' && scelte.length) { e.preventDefault(); prendi(scelte[Math.max(attivo, 0)]); }
    else if (e.key === 'Escape') chiudi();
  });
  inp.addEventListener('blur', () => setTimeout(chiudi, 150));
}

// ---------- la pagina iniziale: da dove partire ----------
function fraseProposta(x) {
  const v = x.valori;
  if (x.tipo === 'confronta_nel_tempo') return `${cap(nome(v.che_cosa))}: ${nome(v.dove_a)} e ${nome(v.dove_b)} a confronto, ${v.da}–${v.a}`;
  if (x.tipo === 'chi_lo_dichiara') return `Fonti diverse a confronto sulle date: «${nome(v.quando)}»`;
  if (x.tipo === 'dove_tacciono') return `Che cosa le fonti non dicono su: ${nome(v.che_cosa)}`;
  return `Dove sono oggi i pezzi fatti in ${nome(v.dove)}`;
}
function vistaIniziale() {
  const prop = CAT.partenze.map(x => {
    const v = x.valori;
    const dest = x.tipo === 'confronta_nel_tempo' ? {t: v.che_cosa, l: 'confronta', a: v.dove_a, b: v.dove_b}
      : x.tipo === 'chi_lo_dichiara' ? {t: v.quando, l: 'fonti'} : x.tipo === 'dove_tacciono' ? {t: v.che_cosa, l: 'silenzi'} : {t: v.dove, l: 'custodi'};
    return el('button', {class: 'proposta', title: 'Scelta dai dati: ' + x.regola, onclick: () => vai(dest)}, fraseProposta(x));
  });
  const gruppo = (k, titolo) => el('div', {}, el('h3', {}, titolo), el('div', {class: 'chips'},
    C.map((v, i) => [v, i]).filter(([v]) => v.k === k).sort(([a], [b]) => b.n - a.n).slice(0, 12).map(([v, i]) => el('button', {onclick: () => vai({t: i})}, v.e[0], el('small', {}, NUM(v.n))))));
  $('#vista').replaceChildren(
    el('p', {class: 'aiuto'}, 'Scrivi un materiale, un tipo d\'opera, un luogo, un periodo o una tecnica. Per ogni tema si vedono subito quanti pezzi ci sono, da dove vengono, di quando sono e dove le fonti tacciono.'),
    el('section', {class: 'blocco'}, el('h3', {}, 'Da dove partire'),
      el('p', {class: 'sub', style: 'margin:0 0 10px'}, 'Domande a cui i dati rispondono bene, scelte con regole fisse. Passa sopra una proposta per leggere la regola.'),
      el('div', {class: 'proposte'}, prop)),
    el('section', {class: 'blocco gruppi'}, gruppo('materiale', 'Materiali'), gruppo('luogo', 'Luoghi'), gruppo('periodo', 'Periodi')));
}

// ---------- la pagina del tema ----------
// i temi sono raccolti in pacchetti: si scarica solo il pacchetto del tema scelto
async function pacchetto(cartella, f) {
  const k = cartella + f;
  if (!CACHE[k]) CACHE[k] = await fetch(`${cartella}/${f}.json`).then(r => r.json());
  return CACHE[k];
}
const tema = async i => (await pacchetto('temi', C[i].f))[i];
function soggetto(i, n) {
  const N = NUM(n);
  switch (C[i].k) {
    case 'materiale': return `${N} pezzi di ${nome(i)}`;
    case 'luogo': return `${N} pezzi fatti in ${nome(i)}`;
    case 'tipo': return `${N} pezzi che le fonti chiamano «${nome(i)}»`;
    case 'periodo': return `${N} pezzi che le fonti attribuiscono a «${nome(i)}»`;
    default: return `${N} pezzi in cui le fonti indicano «${nome(i)}»`;
  }
}
// le frasi: modelli fissi riempiti con i numeri del tema
function frasi(i, S) {
  const out = [];
  out.push(`Nelle collezioni consultate ci sono ${soggetto(i, S.n)}, da ${S.nf} ${S.nf === 1 ? 'fonte' : 'fonti'} e ${S.ni} ${S.ni === 1 ? 'istituzione' : 'istituzioni'}.`);
  if (C[i].k !== 'luogo') {
    const primi = new Set(S.lu.slice(0, 4).map(([x]) => x));
    // un luogo dentro un altro già in elenco (Jingdezhen dentro la Cina) non si ripete; sotto il 5% del tema è rumore
    const top = S.lu.filter(([x, n]) => !C[x].su.some(s => primi.has(s)) && n >= .05 * S.n).slice(0, 3);
    if (top.length) out.push(`Vengono soprattutto da ${elenco(top.map(([x, n]) => `${nome(x)} con ${NUM(n)}`))}.`);
    // un luogo ricavato (dalla nazionalità dell'artista, da una regola) non è un luogo scritto: se pesa, si dice
    const ricavati = top.filter(([, n, s]) => n - s >= .5 * n);
    if (ricavati.length) out.push(`Per ${elenco(ricavati.map(([x, n, s]) => `${NUM(n - s)} pezzi su ${NUM(n)} di ${nome(x)}`))} il luogo non è scritto dalla fonte: è ricavato da ArMoni, quasi sempre dalla nazionalità dell'artista.`);
  } else {
    const top = S.ma.filter(([x, n]) => C[x].k === 'materiale' && n >= .05 * S.n).slice(0, 3);
    if (top.length) out.push(`I materiali più presenti sono ${elenco(top.map(([x, n]) => `${nome(x)} con ${NUM(n)}`))}.`);
  }
  if (S.nd >= 10) {
    // se molti pezzi hanno la stessa datazione (l'intera durata di un periodo), si dice quella, non un punto di mezzo
    const [d0, d1, n] = S.moda;
    if (n >= .5 * S.nd) out.push(`${Math.round(10 * n / S.n)} pezzi su 10 hanno la stessa datazione: ${d0}–${d1}.`);
    else out.push(`Otto su dieci sono datati fra il ${S.p10} e il ${S.p90}.`);
  }
  const vaghi = S.vaghi / S.n;
  out.push(vaghi >= .95 ? 'Per quasi tutti i pezzi le fonti danno solo un\'epoca larga, o nessuna data.'
    : vaghi >= .3 ? `Per ${Math.round(vaghi * 10)} pezzi su 10 le fonti danno solo un'epoca larga, o nessuna data.`
    : `Quasi tutti hanno una data precisa per la loro epoca.`);
  return out;
}
function scala(i) {
  const catena = [];
  let x = i;
  const visti = new Set([i]);
  while (C[x].su.length) {
    const p = C[x].su.find(s => !visti.has(s));
    if (p === undefined) break;
    visti.add(p);
    if (nome(p) !== nome(x)) catena.unshift(p);  // due concetti con lo stesso nome (lacca, lacca) confondono
    x = p;
  }
  return el('div', {class: 'scala'}, catena.map(p => [el('button', {onclick: () => vai({t: p})}, nome(p)), ' › ']), nome(i));
}
let TERRE;
function mappa(luoghi) {
  const W = 520, H = 270;
  const svg = d3.create('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('width', '100%').attr('role', 'img')
    .attr('aria-label', 'Mappa dei luoghi di produzione indicati dalle fonti: più grande il cerchio, più pezzi');
  const pr = d3.geoNaturalEarth1().fitSize([W, H], {type: 'Sphere'});
  svg.append('path').attr('d', d3.geoPath(pr)(TERRE)).attr('fill', 'var(--terra)').attr('stroke', 'var(--line)').attr('stroke-width', .5);
  const punti = luoghi.filter(([x]) => C[x].lat !== undefined);
  const max = punti.length ? punti[0][1] : 1;
  // il cerchio pieno conta i luoghi scritti dalle fonti; l'anello tratteggiato tutti, anche quelli ricavati da ArMoni
  const r = k => k ? 2.5 + 16 * Math.sqrt(k / max) : 0;
  for (const [x, n, s] of punti.slice().reverse()) {
    const [px, py] = pr([C[x].lon, C[x].lat]);
    const titolo = `${nome(x)}: ${NUM(n)} pezzi` + (s < n ? `, ${NUM(s)} con il luogo scritto dalla fonte` : '');
    if (s < n) svg.append('circle').attr('cx', px).attr('cy', py).attr('r', r(n)).attr('fill', 'none')
      .attr('stroke', 'var(--co)').attr('stroke-width', .8).attr('stroke-dasharray', '2 2').append('title').text(titolo);
    if (s) svg.append('circle').attr('cx', px).attr('cy', py).attr('r', r(s))
      .attr('fill', 'var(--co)').attr('fill-opacity', .35).attr('stroke', 'var(--co)').attr('stroke-width', .8)
      .append('title').text(titolo);
  }
  return svg.node();
}
function tempo(serie, colori, alto = 150, largo = 420) {
  // serie: [[etichetta, {quarto di secolo: pezzi con una data precisa}]], già contate
  const Q = CAT.parametri.quarto;
  const conti = serie.map(([, q]) => q);
  const tutti = conti.flatMap(c => Object.keys(c).map(Number));
  if (!tutti.length) return el('p', {class: 'sub'}, 'Nessun pezzo ha una data abbastanza precisa per questo grafico.');
  // l'asse va dove stanno i pezzi: lo 0,5% più lontano ai due capi resta fuori e si dice quanti sono.
  // Prima pochi pezzi datati intorno all'anno 0 allungavano l'asse fino a schiacciare tutto il resto in un angolo.
  const somma = new Map(); for (const c of conti) for (const [q, n] of Object.entries(c)) somma.set(+q, (somma.get(+q) || 0) + n);
  const ord = [...somma].sort((a, b) => a[0] - b[0]), tot = ord.reduce((t, [, n]) => t + n, 0), soglia = tot * .005;
  let lo = ord[0][0], hi = ord.at(-1)[0];
  for (let k = 0, c = 0; k < ord.length; k++) { c += ord[k][1]; if (c > soglia) { lo = ord[k][0]; break; } }
  for (let k = ord.length - 1, c = 0; k >= 0; k--) { c += ord[k][1]; if (c > soglia) { hi = ord[k][0]; break; } }
  const fuori = ord.filter(([q]) => q < lo || q > hi).reduce((t, [, n]) => t + n, 0);
  const quarti = d3.range(lo, hi + 1, Q);
  const W = largo, H = alto, x = d3.scaleBand(quarti, [0, W - 24]).paddingInner(.15);
  const y = d3.scaleLinear([0, d3.max(conti.flatMap(c => Object.values(c)))], [H, 0]);
  const svg = d3.create('svg').attr('viewBox', `0 0 ${W} ${H + 22}`).attr('width', '100%').attr('role', 'img')
    .style('max-width', W + 'px').attr('aria-label', 'Pezzi con una data precisa, per quarto di secolo');
  const bw = x.bandwidth() / serie.length;
  conti.forEach((c, j) => quarti.forEach(q => {
    const n = c[q] || 0;
    svg.append('rect').attr('x', x(q) + j * bw).attr('y', y(n)).attr('width', Math.max(1, bw - .5)).attr('height', H - y(n)).attr('fill', colori[j])
      .append('title').text(`${serie[j][0]}, ${q}–${q + Q - 1}: ${NUM(n)} pezzi`);
  }));
  const passo = Math.ceil(quarti.length / 6);
  quarti.forEach((q, k) => { if (k % passo === 0) svg.append('text').attr('x', x(q)).attr('y', H + 16).text(q); });
  if (!fuori) return svg.node();
  return el('div', {}, svg.node(), el('p', {class: 'sub', style: 'margin:4px 0 0'}, `${NUM(fuori)} ${fuori === 1 ? 'pezzo datato' : 'pezzi datati'} prima del ${lo} o dopo il ${hi + Q - 1}, fuori dal grafico.`));
}

function rigaPezzo(r) {
  // l'indirizzo è scritto senza la parte comune a tutta la fonte, che sta nel catalogo
  const url = r[URL] && (/^https?:/.test(r[URL]) ? r[URL] : (CAT.indirizzi[r[F]] || '') + r[URL]);
  // il codice del pezzo è lo stesso dell'Atlante (met:124): un pezzo che sta in un filo, messo sul tavolo da qui,
  // nell'Atlante si apre con tutti i suoi dati
  const fili = r[FILI] || [], id = r[ID] || 'tema:' + (url || `${CAT.fonti[r[F]]}:${r[TI]}`), data = r[D0] !== null ? `${r[D0]}–${r[D1]}` : '';
  const gia = !!window.ArMoniTavolo?.ha(id);
  const sulTavolo = el('button', {class: 'tav', title: 'Il Tavolo è uno per tutto ArMoni: si apre dalla barra in alto'}, gia ? 'Già sul tavolo' : 'Metti sul tavolo');
  sulTavolo.disabled = gia;
  sulTavolo.onclick = () => {
    try { ArMoniTavolo.metti({id, strumento: 'temi', ...(fili.length ? {filo: fili[0]} : {}), titolo: r[TI], data, ...(r[D0] !== null ? {inizio: r[D0], fine: r[D1]} : {}),
      luogo: r[LU].map(nome).join(', ') || undefined, istituzione: r[CU] !== null ? CAT.custodi[r[CU]] : fonte(r[F]), url, vista: location.href}); }
    catch (e) { sulTavolo.textContent = 'Memoria del browser non disponibile'; return; }
    sulTavolo.textContent = 'Già sul tavolo'; sulTavolo.disabled = true; };
  // nell'Atlante: solo i pezzi che stanno in un filo; si apre la loro scheda, nel loro tempo
  const anno = r[D0] !== null ? Math.round((r[D0] + r[D1]) / 2) : 1640;
  const atl = fili.length ? el('a', {class: 'atl', href: `../index.html${fili.length > 1 ? '?filo=confronto' : fili[0] === 'blu' ? '' : '?filo=' + fili[0]}#ricerca&y=${anno}&w=50&s=${encodeURIComponent(r[ID])}`,
    title: 'Questo pezzo sta in un filo dell\'Atlante: si apre la sua scheda'}, 'Nell\'Atlante') : null;
  return el('li', {}, el('div', {class: 'tt'}, url ? el('a', {href: url, target: '_blank', rel: 'noopener'}, r[TI]) : r[TI], el('span', {class: 'azioni-pezzo'}, atl, sulTavolo)),
    el('div', {class: 'meta'}, [r[D0] !== null ? `${r[D0]}–${r[D1]} (${r[DS] ? 'data scritta dalla fonte' : 'data ricavata da ArMoni'})` : 'senza data',
      ' · ', (r[LU].map(nome).join(', ') || 'luogo non indicato') + (r[AL] ? ` (allora: ${r[AL]})` : ''), ' · ', r[MA].map(nome).join(', ') || 'materiale e tipo non indicati', ' · ',
      // l'istituzione e la fonte: è l'attribuzione che le licenze chiedono (KOGL, CC BY)
      r[CU] !== null && CAT.custodi[r[CU]] !== fonte(r[F]) ? `${CAT.custodi[r[CU]]}, ${fonte(r[F])}` : fonte(r[F])]));
}
const LENTI = [['confronta', 'Confronta nel tempo'], ['fonti', 'Chi lo dichiara'], ['custodi', 'Dove si trova oggi'], ['silenzi', 'Dove tacciono le fonti'], ['pezzi', 'Vedi i pezzi']];
/* Un tema nell'Atlante: l'Atlante mostra i pezzi dei suoi fili, non tutti quelli del tema, quindi qui si sceglie solo
   la vista: il confronto fra i due fili (quale filo corrisponda a un tema lo direbbero i dati, non il suo nome),
   l'epoca in cui il tema ha più pezzi datati, e il globo girato sul suo luogo principale. Se il tema è un luogo che l'Atlante conosce, si apre la sua scheda. */
function nellAtlante(i, S) {
  const q = Object.entries(S.q).map(([a, n]) => [+a, n]).sort((a, b) => a[0] - b[0]), tot = q.reduce((t, [, n]) => t + n, 0);
  let anno = 1640, w = 50;
  if (tot) { let c = 0; const quantile = f => { c = 0; for (const [a, n] of q) { c += n; if (c >= f * tot) return a; } return q.at(-1)[0]; };
    const a25 = quantile(.25), a50 = quantile(.5), a75 = quantile(.75), Q = CAT.parametri.quarto;
    anno = a50 + Q / 2; const mezza = (a75 - a25 + Q) / 2; w = [10, 25, 50, 100].find(x => x >= mezza) || 100; }
  const dove = C[i].k === 'luogo' ? i : (S.lu.find(([x]) => C[x].lat != null) || [])[0];
  const r = dove != null && C[dove].lat != null ? `&r=${Math.round(-C[dove].lon)},${Math.round(-C[dove].lat)}` : '';
  const p = C[i].k === 'luogo' && C[i].q ? `&p=${C[i].q}` : '';
  return `../index.html?filo=confronto#ricerca&y=${Math.round(anno)}&w=${w}${r}${p}`;
}
async function vistaTema(s) {
  const i = +s.t, S = await tema(i), v = C[i];
  const rif = v.aat ? `Getty AAT ${v.aat}` : v.q ? `Wikidata ${v.q}` : '';
  const dentro = v.giu.slice(0, 12);
  const vicini = (CAT.vicini[i] || []).filter(([b]) => !v.giu.includes(b) && !v.su.includes(b)).slice(0, 8);
  $('#vista').replaceChildren(
    el('p', {style: 'margin:22px 0 0', class: 'testa-tema'}, el('button', {class: 'indietro', onclick: () => vai({})}, '← Tutti i temi'),
      el('a', {class: 'pulsante', href: nellAtlante(i, S), title: "L'Atlante mostra solo i pezzi dei suoi fili: si apre sul confronto fra i due, nell'epoca e nel luogo in cui questo tema ha più pezzi"}, "Apri nell'Atlante")),
    el('section', {class: 'blocco', style: 'margin-top:14px'},
      scala(i), el('h2', {}, cap(nome(i))), el('p', {class: 'sub', style: 'margin:4px 0 0'}, `${GENERE[v.k]}${rif ? ' · ' + rif : ''}`),
      el('div', {class: 'frasi'}, frasi(i, S).map(f => el('p', {}, f))),
      el('div', {class: 'quadro'},
        el('div', {class: 'riquadro'}, el('p', {class: 't'}, 'Dove sono stati fatti, secondo le fonti'), mappa(S.lu),
          S.lu.some(([, n, s]) => s < n) ? el('p', {class: 'sub', style: 'margin:6px 0 0'}, 'Cerchio pieno: luogo scritto dalla fonte. Anello tratteggiato: tutti i pezzi, compresi quelli con il luogo ricavato da ArMoni.') : null),
        el('div', {class: 'riquadro'}, el('p', {class: 't'}, `Quando: pezzi con una data precisa per la loro epoca, per quarto di secolo`),
          tempo([[nome(i), S.q]], ['var(--co)']))),
      dentro.length ? el('div', {class: 'blocco', style: 'margin-top:22px'}, el('h3', {}, 'Dentro questo tema'),
        el('div', {class: 'chips'}, dentro.map(b => el('button', {onclick: () => vai({t: b})}, nome(b), el('small', {}, NUM(C[b].n)))))) : null,
      vicini.length ? el('div', {class: 'blocco', style: 'margin-top:18px'}, el('h3', {}, 'Spesso negli stessi pezzi'),
        // il numero di un vicino conta solo i pezzi che nominano proprio questo termine, il tema conta anche le sue varietà:
        // senza dirlo, la stessa Cina avrebbe due numeri diversi nella stessa pagina
        el('p', {class: 'sub', style: 'margin:0 0 8px'}, `Il numero conta i pezzi in cui la fonte nomina insieme «${nome(i)}» e l'altro termine${v.giu.length ? `. Nelle frasi in alto «${nome(i)}» comprende anche le sue varietà (${nome(v.giu[0])}${v.giu.length > 1 ? ' e altre' : ''}), per questo i numeri lì possono essere più alti` : ''}.`),
        el('div', {class: 'chips'}, vicini.map(([b, n]) => el('button', {onclick: () => vai({t: b}), title: `Apri il tema «${nome(b)}»`}, nome(b), el('small', {}, NUM(n)))))) : null),
    el('section', {class: 'blocco'}, el('h3', {}, 'Che cosa vuoi sapere?'),
      el('div', {class: 'lenti', role: 'group', 'aria-label': 'Domande sul tema'},
        LENTI.map(([id, t]) => el('button', {'aria-pressed': String(s.l === id), onclick: () => vai(s.l === id ? {t: i} : {t: i, l: id})}, t))),
      el('div', {id: 'lente'})),
    metodo());
  if (s.l && LENTE[s.l]) await LENTE[s.l](i, S, s);
}

// ---------- le lenti ----------
const ORIENTA = {
  confronta: 'Due serie a confronto, quarto di secolo per quarto di secolo. Si contano solo i pezzi con una data precisa; quanti restano fuori è scritto accanto ai nomi.',
  fonti: 'Le fonti una accanto all\'altra: quanti pezzi ha ciascuna, come li data, quanto di ciò che dice è scritto da lei e quanto è ricavato da ArMoni.',
  custodi: 'Le istituzioni che conservano questi pezzi oggi, fra quelle consultate. Dice che cosa hanno le collezioni, non quanto si produceva.',
  silenzi: 'Che cosa manca, fonte per fonte. Un dato che manca non dice che il fatto non è avvenuto: dice che la fonte non lo registra.',
  pezzi: 'I pezzi del tema. Il titolo porta alla scheda della fonte.'};
const tabella = (teste, righe) => el('table', {}, el('thead', {}, el('tr', {}, teste.map(t => el('th', {}, t)))),
  el('tbody', {}, righe.map(r => el('tr', {}, r.map(c => el('td', {class: typeof c === 'number' ? 'n' : null}, typeof c === 'number' ? NUM(c) : c))))));
function lente(id, ...contenuto) {
  $('#lente').replaceChildren(el('div', {class: 'lente'}, el('p', {class: 'orienta'}, ORIENTA[id]), contenuto));
}
const LENTE = {
  async confronta(i, S, s) {
    // si confrontano luoghi; dentro un tema che è un luogo, si confrontano materiali (le voci le ha scelte indice.py)
    const opz = S.cf;
    if (opz.length < 2) return lente('confronta', el('p', {}, `In questo tema non ci sono abbastanza ${C[i].k === 'luogo' ? 'materiali' : 'luoghi'} diversi da confrontare.`));
    const a = s.a !== undefined && opz.some(o => o[0] === +s.a) ? +s.a : opz[0][0];
    const b = s.b !== undefined && opz.some(o => o[0] === +s.b) ? +s.b : opz[1][0];
    const scelta = (val, chiave) => el('select', {'aria-label': chiave === 'a' ? 'Primo termine del confronto' : 'Secondo termine del confronto',
      onchange: e => vai({...s, a, b, [chiave]: e.target.value})},
      opz.map(([x, n]) => el('option', {value: x, selected: x === val}, `${nome(x)} (${NUM(n)})`)));
    const oa = opz.find(o => o[0] === a), ob = opz.find(o => o[0] === b);
    const colori = ['var(--co)', 'var(--fe)'];
    lente('confronta', el('p', {}, 'Confronta ', scelta(a, 'a'), ' con ', scelta(b, 'b')),
      el('div', {class: 'legenda'}, [oa, ob].map(([x, n, np], j) => el('span', {}, el('i', {style: `background:${colori[j]}`}),
        `${nome(x)}: ${NUM(np)} pezzi con data precisa su ${NUM(n)}`))),
      tempo([[nome(a), oa[3]], [nome(b), ob[3]]], colori, 200, 760),
      el('p', {class: 'sub'}, `Ogni pezzo conta nel quarto di secolo in cui cade il centro della sua datazione. ${destinazioni(oa[4] + ob[4])}`));
  },
  async fonti(i, S) {
    lente('fonti', tabella(['fonte', 'pezzi', 'date scritte dalla fonte', 'datazione tipica', 'luogo scritto dalla fonte', 'licenza dei dati'],
      S.fonti.map(([f, n, nd, nds, m0, m1, nls]) => [fonte(f), n, nd ? quota(nds, nd) : '–', nd ? `${m0}–${m1}` : 'nessuna data', quota(nls, n), (CAT.licenze[f] || []).join('; ')])),
      el('p', {class: 'sub'}, 'La datazione tipica è l\'anno di inizio e di fine più comune che quella fonte dà ai suoi pezzi (la mediana). Se una fonte data quasi tutto con l\'intera durata di un periodo, qui si vede.'));
  },
  async custodi(i, S) {
    const max = S.cu.length ? S.cu[0][1] : 1;
    lente('custodi', tabella(['istituzione', 'pezzi', ''], S.cu.map(([x, n]) => [CAT.custodi[x], n, el('span', {class: 'barra', style: `width:${Math.max(2, 100 * n / max)}%`})])),
      el('p', {class: 'sub'}, `${NUM(S.cu0)} pezzi senza un'istituzione indicata.`));
  },
  async silenzi(i, S) {
    lente('silenzi', tabella(['fonte', 'pezzi', 'senza data', 'data troppo larga', 'senza luogo', 'senza materiale', 'mercato indicato'],
      S.fonti.map(([f, n, nd, , , , , larga, senzaLuogo, senzaMat, mercato]) =>
        [fonte(f), n, quota(n - nd, n), quota(larga, n), quota(senzaLuogo, n), quota(senzaMat, n), quota(mercato, n)])),
      el('p', {class: 'sub'}, `«Data troppo larga» vuol dire un'incertezza grande per l'epoca: oltre ${CAT.parametri.precisa} anni per i pezzi degli ultimi secoli, oltre un decimo dell'età per quelli più antichi (un pezzo del 3000 a.C. può avere 500 anni di incertezza). Il mercato è quello per cui il pezzo è stato fatto, quando la fonte lo scrive.`));
  },
  async pezzi(i, S) {
    // l'elenco del tema è fatto di intervalli di posizioni; i pezzi stanno in file da PPF, ordinati per fonte e luogo
    const intervalli = (await pacchetto('elenchi', C[i].f))[i], PPF = CAT.parametri.pezzi_per_file, PAGINA = 100;
    const pos = []; for (const [a, n] of intervalli) for (let k = 0; k < n; k++) pos.push(a + k);
    const file = [...new Set(pos.map(p => Math.floor(p / PPF)))];
    const note = [el('p', {class: 'sub'}, `Titoli e dati delle schede sono delle fonti, con le loro licenze: ${CAT.fonti.map((f, k) => `${fonte(k)} ${(CAT.licenze[k] || []).join(' / ')}`).join('; ')}.`),
      el('p', {class: 'sub'}, '«Allora» è lo stato a cui il luogo apparteneva negli anni del pezzo. Non lo scrive la fonte: viene da Wikidata o, dove Wikidata tace, da confini storici approssimati (historical-basemaps).')];
    // un tema che sta in pochi file si scarica tutto: allora si può ordinare e filtrare sull'intero elenco, non su una pagina
    const LIMITE = 12;
    if (file.length > LIMITE) {
      const lista = el('ul', {class: 'prove'}); let k = 0;
      const bottone = el('button', {onclick: async () => {
        const qui = pos.slice(k, k + PAGINA); k += qui.length;
        const per = Object.fromEntries(await Promise.all([...new Set(qui.map(p => Math.floor(p / PPF)))].map(f => pacchetto('pezzi', f).then(d => [f, d]))));
        lista.append(...qui.map(p => rigaPezzo(per[Math.floor(p / PPF)][p % PPF])));
        bottone.hidden = k >= pos.length; bottone.textContent = `Mostra altri ${NUM(Math.min(PAGINA, pos.length - k))} (${NUM(k)} su ${NUM(pos.length)})`; }});
      lente('pezzi', el('p', {class: 'sub'}, `Questo tema ha ${NUM(pos.length)} pezzi, troppi per ordinarli e filtrarli qui: compaiono nell'ordine delle fonti. Per lavorare sull'elenco intero scegli un tema più ristretto in «Dentro questo tema».`), lista, bottone, ...note);
      await bottone.onclick(); return;
    }
    const per = Object.fromEntries(await Promise.all(file.map(f => pacchetto('pezzi', f).then(d => [f, d]))));
    const R = pos.map(p => per[Math.floor(p / PPF)][p % PPF]);
    const sede = r => r[CU] !== null ? CAT.custodi[r[CU]] : fonte(r[F]);
    const ORD = {fonte: ['fonte e luogo', null], data: ['data', (a, b) => (a[D0] ?? 1e9) - (b[D0] ?? 1e9) || (a[D1] ?? 1e9) - (b[D1] ?? 1e9)],
      titolo: ['titolo', (a, b) => a[TI].localeCompare(b[TI], 'it')], sede: ['istituzione', (a, b) => sede(a).localeCompare(sede(b), 'it')]};
    const st = {ord: 'fonte', q: '', luogo: null, n: PAGINA};
    const luoghi = new Map(); for (const r of R) for (const x of r[LU]) luoghi.set(x, (luoghi.get(x) || 0) + 1);
    const conta = el('p', {class: 'sub', style: 'margin:8px 0 4px'}), lista = el('ul', {class: 'prove'}), altri = el('button', {onclick: () => { st.n += PAGINA; disegna(); }});
    const disegna = () => {
      const q = st.q.toLowerCase();
      let xs = R.filter(r => (st.luogo === null || r[LU].includes(st.luogo)) && (!q || [r[TI], sede(r), r[LU].map(nome).join(' '), r[MA].map(nome).join(' ')].some(v => v.toLowerCase().includes(q))));
      if (ORD[st.ord][1]) xs = [...xs].sort(ORD[st.ord][1]);
      conta.textContent = `${NUM(xs.length)} ${xs.length === 1 ? 'pezzo' : 'pezzi'}${xs.length < R.length ? ` su ${NUM(R.length)}` : ''}, per ${ORD[st.ord][0]}`;
      lista.replaceChildren(...xs.slice(0, st.n).map(rigaPezzo));
      altri.hidden = xs.length <= st.n; altri.textContent = `Mostra altri ${NUM(Math.min(PAGINA, xs.length - st.n))}`;
    };
    const sel = el('select', {'aria-label': 'Ordina i pezzi', onchange: e => { st.ord = e.target.value; disegna(); }},
      Object.entries(ORD).map(([k, [t]]) => el('option', {value: k}, t)));
    const cerca = el('input', {type: 'search', placeholder: 'Filtra in questo elenco', 'aria-label': 'Filtra i pezzi del tema per parola', oninput: e => { st.q = e.target.value; st.n = PAGINA; disegna(); }});
    const chips = [...luoghi].sort((a, b) => b[1] - a[1]).slice(0, 12).map(([x, n]) => {
      const b = el('button', {'aria-pressed': 'false', onclick: () => { st.luogo = st.luogo === x ? null : x; st.n = PAGINA;
        chips.forEach(c => c.setAttribute('aria-pressed', String(c === b && st.luogo !== null))); disegna(); }}, nome(x), el('small', {}, NUM(n)));
      return b; });
    lente('pezzi', el('div', {class: 'lista-ctl'}, el('div', {class: 'lista-riga'}, el('label', {}, 'Ordina per ', sel), cerca),
        luoghi.size > 1 ? el('div', {class: 'chips', role: 'group', 'aria-label': 'Luogo'}, chips) : null),
      conta, lista, altri, ...note);
    disegna();
  }};
function destinazioni(n) {
  return n ? `${NUM(n)} di questi pezzi indicano il mercato per cui sono stati fatti.` : 'Nessuno di questi pezzi indica il mercato per cui è stato fatto: su questo le fonti tacciono.';
}
function metodo() {
  return el('details', {class: 'metodo'}, el('summary', {}, 'Come leggere questi numeri'),
    el('p', {}, 'Si contano i pezzi delle collezioni consultate oggi. I numeri dicono che cosa queste collezioni conservano e descrivono, non quanto si produceva in un luogo o in un\'epoca.'),
    el('p', {}, 'Un tema contiene anche i temi più specifici: la ceramica comprende la porcellana, la Cina comprende Jingdezhen. La scala in alto viene dai vocabolari internazionali (Getty, Wikidata), non da una scelta nostra.'),
    el('p', {}, 'I luoghi di produzione sono territori, non stati: un vaso del Seicento è fatto in Cina, non nella Repubblica Popolare. Quando non c\'è un nome di territorio adatto, ArMoni scrive «territorio attuale», cioè l\'area con i confini di oggi.'),
    el('p', {}, 'Le frasi in alto sono modelli fissi riempiti con i numeri. Non c\'è nessuna intelligenza artificiale, e il codice è pubblico. ',
      el('a', {href: 'https://github.com/danielemiradoli/armoni'}, 'Codice e dati'), ' · ', el('a', {href: '../fonti.html'}, 'Fonti e licenze')));
}

// ---------- l'indirizzo della pagina tiene la domanda: si salva e si condivide ----------
function vai(s) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(s)) if (v !== undefined && v !== '') q.set(k, v);
  location.hash = q.toString();
}
async function mostra() {
  const q = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
  const prima = STATO.t;
  STATO = q;
  if (q.t !== undefined && C[+q.t]) await vistaTema(q); else vistaIniziale();
  if (prima !== q.t) window.scrollTo({top: 0});
  else document.getElementById('lente')?.scrollIntoView({block: 'nearest'});
}
Promise.all([fetch('catalogo.json').then(r => r.json()), fetch('../terre.json').then(r => r.json())]).then(([cat, terre]) => {
  CAT = cat; C = cat.concetti;
  TERRE = topojson.feature(terre, terre.objects[Object.keys(terre.objects)[0]]);
  preparaRicerca();
  window.addEventListener('hashchange', mostra);
  mostra();
}).catch(() => { $('#vista').replaceChildren(el('p', {class: 'avviso'}, 'I dati non si sono caricati. Ricarica la pagina.')); });
