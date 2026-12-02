// ArMoni · Fai una domanda. Nessuna AI: tutto viene da indice.json (armoni/indice.py) e dalle regole scritte qui.
'use strict';
const $ = s => document.querySelector(s);
const el = (tag, attr = {}, ...figli) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attr)) {
    if (k === 'testo') e.textContent = v; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined && v !== false) e.setAttribute(k, v === true ? '' : v);
  }
  for (const f of figli.flat()) if (f !== null && f !== undefined) e.append(f.nodeType ? f : document.createTextNode(f));
  return e;
};
const NOMI_FONTI = {met: 'The Met, New York', cma: 'Cleveland Museum of Art', aic: 'Art Institute of Chicago',
  colbase: 'ColBase, musei nazionali del Giappone', emuseum: 'e뮤지엄, musei della Corea', wd: 'Wikidata'};
const NUM = n => n.toLocaleString('it-IT');
let IND, TIPO = null, VAL = {};
// colonne di un pezzo nell'indice
const P = {id: 0, titolo: 1, fonte: 2, data: 3, luoghi: 4, luogo_dich: 5, periodi: 6, materiali: 7, tecniche: 8, custode: 9, url: 10, mercati: 11};

const nome = c => (IND.concetti[c] || {e: [c]}).e[0];
const tipoConcetto = c => (IND.concetti[c] || {}).k;
const preciso = d => d && d[1] - d[0] <= IND.parametri.precisa;

// ---------- ricerca dei concetti, in qualunque lingua ----------
const norma = t => (t || '').normalize('NFKC').toLowerCase().replace(/[\-‐–—_/.,;:'’"«»()]/g, ' ').replace(/\s+/g, ' ').trim();
let INDICE_ETICHETTE = null;
function cerca(testo, ammessi) {
  if (!INDICE_ETICHETTE) INDICE_ETICHETTE = Object.entries(IND.concetti).map(([c, v]) => [c, v, v.e.map(norma)]);
  const q = norma(testo);
  if (q.length < 1) return [];
  const out = [];
  for (const [c, v, etichette] of INDICE_ETICHETTE) {
    if (!ammessi.includes(v.k)) continue;
    let punti = 0;
    for (const e of etichette) {
      if (e === q) punti = Math.max(punti, 3);
      else if (e.startsWith(q)) punti = Math.max(punti, 2);
      else if (q.length >= 3 && e.includes(q)) punti = Math.max(punti, 1);
    }
    if (punti) out.push([punti, v.n, c]);
  }
  return out.sort((a, b) => b[0] - a[0] || b[1] - a[1]).slice(0, 8).map(x => x[2]);
}

// ---------- quali pezzi rispondono a una scelta di caselle ----------
function corrisponde(p, caselle, valori) {
  for (const c of caselle) {
    const v = valori[c.id];
    if (v === undefined || v === null || v === '') continue;
    if (c.tipo === 'anno') continue;
    const k = tipoConcetto(v);
    const lista = k === 'luogo' ? p[P.luoghi] : k === 'periodo' ? p[P.periodi] : k === 'materiale' ? p[P.materiali] : p[P.tecniche];
    if (!lista.includes(v)) return false;
  }
  return true;
}
function nelTempo(p, da, a) {
  if (da === undefined && a === undefined) return true;
  const d = p[P.data];
  if (!d) return false;
  return (a === undefined || d[0] <= a) && (da === undefined || d[1] >= da);
}
const anno = v => (v === '' || v === undefined || v === null || isNaN(+v)) ? undefined : +v;

// ---------- 1. i tipi di domanda e la bussola ----------
function disegnaTipi() {
  const box = $('#tipi');
  box.replaceChildren(...IND.tipi.map(t => el('button', {'aria-pressed': TIPO === t ? 'true' : 'false', onclick: () => scegliTipo(t, {})}, t.nome)));
}
const vuota = v => v === undefined || v === null || v === '';
// la frase da leggere: le parti facoltative [ … ] spariscono se la loro casella è vuota
function testoFrase(tipo, valori, nomi) {
  return tipo.frase.replace(/\[([^\]]*)\]/g, (_, parte) => [...parte.matchAll(/\{(\w+)\}/g)].some(m => vuota(valori[m[1]])) ? '' : parte)
    .replace(/\{(\w+)\}/g, (_, id) => {
      const v = valori[id];
      if (vuota(v)) return '…';
      return typeof v === 'string' && v.includes(':') ? (nomi?.[id] || nome(v)) : v;
    });
}
function disegnaBussola() {
  $('#partenze').replaceChildren(...IND.bussola.partenze.map(x => {
    const t = IND.tipi.find(t => t.id === x.tipo);
    return el('button', {class: 'partenza', onclick: () => { scegliTipo(t, x.valori); window.scrollTo({top: 0}); }},
      el('span', {class: 't'}, testoFrase(t, x.valori, x.nomi)),
      el('span', {class: 'r'}, `${t.nome} · ${x.regola}`));
  }));
}

// ---------- 2. la frase a caselle ----------
function scegliTipo(t, valori) {
  TIPO = t; VAL = {...valori};
  disegnaTipi();
  $('#costruttore').hidden = false;
  $('#orienta').textContent = t.orienta;
  disegnaFrase();
  aggiorna();
}
function disegnaFrase() {
  const box = $('#frase');
  const pezzi = TIPO.frase.replace(/[\[\]]/g, '').split(/(\{\w+\})/);  // nel costruttore le parti facoltative restano, da riempire
  box.replaceChildren(...pezzi.map(s => {
    const m = s.match(/^\{(\w+)\}$/);
    if (!m) return document.createTextNode(s);
    return casella(TIPO.caselle.find(c => c.id === m[1]));
  }));
}
function casella(c) {
  const v = VAL[c.id];
  const wrap = el('span', {class: 'casella' + (c.tipo === 'anno' ? ' anno' : '') + (v !== undefined && v !== '' ? ' piena' : ' vuota')});
  if (c.tipo === 'anno') {
    const inp = el('input', {type: 'text', inputmode: 'numeric', 'aria-label': c.etichetta, placeholder: '…', value: v ?? ''});
    inp.addEventListener('change', () => { VAL[c.id] = anno(inp.value.trim()); aggiorna(); disegnaFrase(); });
    wrap.append(inp);
    return wrap;
  }
  const inp = el('input', {type: 'text', role: 'combobox', 'aria-expanded': 'false', 'aria-autocomplete': 'list',
    'aria-label': c.etichetta + (c.facoltativa ? ' (facoltativo)' : ''), placeholder: c.etichetta, value: v ? nome(v) : ''});
  inp.style.width = Math.max(9, (v ? nome(v) : c.etichetta).length + 1) + 'ch';
  const menu = el('ul', {class: 'menu', role: 'listbox', hidden: true});
  let scelte = [], attivo = -1;
  const chiudi = () => { menu.hidden = true; inp.setAttribute('aria-expanded', 'false'); };
  const prendi = cid => { VAL[c.id] = cid; chiudi(); disegnaFrase(); aggiorna(); };
  const mostra = () => {
    scelte = cerca(inp.value, c.concetti);
    attivo = -1;
    menu.replaceChildren(...scelte.map((cid, i) => el('li', {role: 'option', 'aria-selected': 'false', onmousedown: e => { e.preventDefault(); prendi(cid); }},
      el('span', {}, nome(cid)), el('span', {class: 'n'}, NUM(contaCon(c.id, cid)) + ' pezzi'))));
    if (!scelte.length && inp.value.trim()) menu.replaceChildren(el('li', {}, el('span', {}, 'Nessun concetto con questo nome nei dati')));
    menu.hidden = !inp.value.trim();
    inp.setAttribute('aria-expanded', String(!menu.hidden));
  };
  inp.addEventListener('input', mostra);
  inp.addEventListener('focus', () => { if (v) inp.select(); });
  inp.addEventListener('blur', () => setTimeout(() => { chiudi(); if (!inp.value.trim() && VAL[c.id]) { delete VAL[c.id]; disegnaFrase(); aggiorna(); } }, 120));
  inp.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault(); if (!scelte.length) return;
      attivo = (attivo + (e.key === 'ArrowDown' ? 1 : -1) + scelte.length) % scelte.length;
      [...menu.children].forEach((li, i) => li.setAttribute('aria-selected', String(i === attivo)));
    } else if (e.key === 'Enter' && scelte.length) { e.preventDefault(); prendi(scelte[Math.max(attivo, 0)]); }
    else if (e.key === 'Escape') chiudi();
  });
  wrap.append(inp, menu);
  return wrap;
}
// quanti pezzi avrebbe la domanda con questo concetto in questa casella (la bussola mentre si compone)
function contaCon(id, cid) {
  const valori = {...VAL, [id]: cid};
  const da = anno(valori.da), a = anno(valori.a);
  return filtra(valori, da, a).length;
}
function filtra(valori, da, a, escludi = []) {
  const caselle = TIPO.caselle.filter(c => !escludi.includes(c.id));
  // le due caselle «dove» di un confronto non si combinano: ogni serie ne usa una
  const due = caselle.filter(c => c.id.startsWith('dove_'));
  const altre = caselle.filter(c => !c.id.startsWith('dove_'));
  return IND.pezzi.filter(p => corrisponde(p, altre, valori) && nelTempo(p, da, a) &&
    (!due.length || due.some(c => !valori[c.id] || p[P.luoghi].includes(valori[c.id]))));
}

// ---------- 3. la lettura e la risposta ----------
function aggiorna() {
  scriviIndirizzo();
  const da = anno(VAL.da), a = anno(VAL.a);
  const lettura = $('#lettura');
  const scelti = TIPO.caselle.filter(c => c.tipo !== 'anno' && VAL[c.id]);
  lettura.replaceChildren(...scelti.map(c => {
    const v = VAL[c.id], k = IND.concetti[v] || {};
    const rif = k.aat ? `Getty AAT ${k.aat}` : k.q ? `Wikidata ${k.q}` : v.includes('territorio:') ? 'territorio con i confini di oggi' : '';
    return el('span', {class: 'chip'}, `${c.etichetta}: ${nome(v)}`, el('small', {}, rif),
      el('button', {'aria-label': `Togli ${nome(v)}`, onclick: () => { delete VAL[c.id]; disegnaFrase(); aggiorna(); }}, '×'));
  }));
  if (da !== undefined || a !== undefined) lettura.append(el('span', {class: 'chip'}, `anni: ${da ?? '…'}–${a ?? '…'}`));
  if (!scelti.length && da === undefined && a === undefined) lettura.replaceChildren(el('span', {class: 'sub'}, 'Ancora nessun concetto: completa le caselle della frase.'));
  const mancanti = TIPO.caselle.filter(c => !c.facoltativa && (VAL[c.id] === undefined || VAL[c.id] === ''));
  const pezzi = filtra(VAL, da, a);
  const fonti = new Set(pezzi.map(p => p[P.fonte]));
  $('#conta').replaceChildren('Corrispondono ', el('b', {}, NUM(pezzi.length)), ` pezzi, da ${fonti.size} ${fonti.size === 1 ? 'fonte' : 'fonti'}.`,
    mancanti.length ? ` Per rispondere mancano: ${mancanti.map(c => c.etichetta).join(', ')}.` : '');
  disegnaAvvisi(pezzi, da, a);
  disegnaVicini(scelti);
  const r = $('#risposta');
  if (mancanti.length) { r.hidden = true; return; }
  r.hidden = false;
  r.replaceChildren(...RISPOSTE[TIPO.risposta](pezzi, da, a), ...prove(pezzi), metodo());
}
function disegnaAvvisi(pezzi, da, a) {
  const box = $('#avvisi');
  const av = [];
  for (const c of TIPO.caselle) {
    const v = VAL[c.id];
    if (!v || c.tipo === 'anno') continue;
    const solo = IND.pezzi.filter(p => corrisponde(p, [c], {[c.id]: v}));
    if (!filtra(VAL, da, a, TIPO.caselle.filter(x => x.id !== c.id && x.id.startsWith('dove_')).map(x => x.id)).length && solo.length)
      av.push(`«${nome(v)}» ha ${NUM(solo.length)} pezzi, ma nessuno insieme alle altre scelte: prova a togliere una casella o ad allargare gli anni.`);
  }
  if ((da !== undefined || a !== undefined) && pezzi.length) {
    const vaghi = pezzi.filter(p => !preciso(p[P.data])).length;
    if (vaghi / pezzi.length > 0.5) av.push(`${Math.round(100 * vaghi / pezzi.length)}% di questi pezzi ha una datazione più larga di ${IND.parametri.precisa} anni: rientrano negli anni scelti, ma non si sa dove cadano dentro.`);
  }
  box.replaceChildren(...av.map(t => el('p', {class: 'avviso'}, t)));
}
function disegnaVicini(scelti) {
  const box = $('#vicini');
  const proposte = [];
  for (const c of scelti) {
    const vic = (IND.bussola.vicini[VAL[c.id]] || []).filter(([b]) => {
      const k = tipoConcetto(b);
      return TIPO.caselle.some(x => x.concetti?.includes(k) && !VAL[x.id]);
    }).slice(0, 5);
    if (vic.length) proposte.push(el('p', {class: 'sub', style: 'margin:10px 0 0'}, `Spesso insieme a ${nome(VAL[c.id])}, negli stessi pezzi:`),
      el('div', {class: 'vicini'}, vic.map(([b, n]) => el('button', {onclick: () => {
        const libera = TIPO.caselle.find(x => x.concetti?.includes(tipoConcetto(b)) && !VAL[x.id]);
        if (libera) { VAL[libera.id] = b; disegnaFrase(); aggiorna(); }
      }}, `${nome(b)} · ${NUM(n)}`))));
  }
  box.replaceChildren(...proposte);
}

// ---------- le forme della risposta ----------
const numeri = coppie => el('div', {class: 'numeri'}, coppie.map(([n, t]) => el('div', {}, el('b', {}, typeof n === 'number' ? NUM(n) : n), t)));
const titolo = (t, sotto) => [el('h2', {}, t), sotto ? el('p', {class: 'orienta'}, sotto) : null];
const tabella = (teste, righe) => el('table', {}, el('thead', {}, el('tr', {}, teste.map(t => el('th', {}, t)))),
  el('tbody', {}, righe.map(r => el('tr', {}, r.map((c, i) => el('td', {class: typeof c === 'number' ? 'n' : null}, typeof c === 'number' ? NUM(c) : c))))));

const RISPOSTE = {
  serie_temporale(pezzi, da, a) {
    const Q = IND.parametri.quarto;
    const serie = ['dove_a', 'dove_b'].filter(id => VAL[id]).map(id => {
      const ps = pezzi.filter(p => p[P.luoghi].includes(VAL[id]));
      const precisi = ps.filter(p => preciso(p[P.data]));
      const conta = {};
      for (const p of precisi) { const q = Math.floor((p[P.data][0] + p[P.data][1]) / 2 / Q) * Q; conta[q] = (conta[q] || 0) + 1; }
      return {id, v: VAL[id], ps, precisi, conta, fonti: new Set(ps.map(p => p[P.fonte])).size};
    });
    const lo = da ?? Math.min(...serie.flatMap(s => Object.keys(s.conta).map(Number)));
    const hi = a ?? Math.max(...serie.flatMap(s => Object.keys(s.conta).map(Number)));
    const quarti = [];
    if (isFinite(lo) && isFinite(hi)) for (let q = Math.floor(lo / Q) * Q; q <= hi; q += Q) quarti.push(q);
    const colori = ['var(--co)', 'var(--fe)'];
    const max = Math.max(1, ...serie.flatMap(s => quarti.map(q => s.conta[q] || 0)));
    const W = Math.max(320, quarti.length * 52), H = 210, bw = 40 / Math.max(1, serie.length);
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', `0 0 ${W} ${H + 34}`); svg.setAttribute('width', '100%'); svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Pezzi datati con precisione per quarto di secolo, per luogo');
    quarti.forEach((q, i) => {
      serie.forEach((s, j) => {
        const n = s.conta[q] || 0, h = n / max * H;
        const r = document.createElementNS(svg.namespaceURI, 'rect');
        Object.entries({x: i * 52 + 6 + j * bw, y: H - h, width: bw - 2, height: h, fill: colori[j], rx: 1}).forEach(([k, v]) => r.setAttribute(k, v));
        const tt = document.createElementNS(svg.namespaceURI, 'title'); tt.textContent = `${nome(s.v)}, ${q}–${q + Q - 1}: ${n}`; r.append(tt);
        svg.append(r);
      });
      if (i % Math.ceil(quarti.length / 12) === 0) {
        const t = document.createElementNS(svg.namespaceURI, 'text');
        t.setAttribute('x', i * 52 + 6); t.setAttribute('y', H + 18); t.textContent = q; svg.append(t);
      }
    });
    const legenda = el('div', {class: 'legenda'}, el('span', {}, 'Pezzi datati con precisione, per quarto di secolo:'), serie.map((s, j) => el('span', {}, el('i', {style: `background:${colori[j]}`}), nome(s.v))));
    return [
      ...titolo('Sintesi', 'Quanti pezzi, datati con precisione, le fonti attribuiscono a ciascun luogo in ogni quarto di secolo. Le quantità dicono che cosa conservano le collezioni consultate, non quanto si produceva.'),
      numeri(serie.flatMap(s => [[s.ps.length, `pezzi: ${nome(s.v)}`], [s.precisi.length, 'di cui datati con precisione'], [s.fonti, 'fonti']])),
      legenda, svg,
      tabella(['quarto di secolo', ...serie.map(s => nome(s.v))], quarti.map(q => [`${q}–${q + Q - 1}`, ...serie.map(s => s.conta[q] || 0)])),
      el('p', {class: 'metodo'}, `Restano fuori dal grafico i pezzi con datazioni più larghe di ${IND.parametri.precisa} anni: `,
        serie.map(s => `${NUM(s.ps.length - s.precisi.length)} per ${nome(s.v)}`).join(', '), '. Ogni pezzo conta nel quarto di secolo in cui cade il centro della sua datazione.'),
      destinazioni(pezzi)];
  },
  custodi(pezzi) {
    const conta = {};
    for (const p of pezzi) if (p[P.custode] !== null) conta[p[P.custode]] = (conta[p[P.custode]] || 0) + 1;
    const righe = Object.entries(conta).sort((a, b) => b[1] - a[1]);
    const max = righe.length ? righe[0][1] : 1;
    return [...titolo('Sintesi', 'Le istituzioni che conservano oggi questi pezzi, fra quelle consultate. Dice che cosa hanno le collezioni, non quanto si produceva né dove circolava.'),
      numeri([[pezzi.length, 'pezzi'], [righe.length, 'istituzioni'], [pezzi.length - righe.reduce((s, r) => s + r[1], 0), 'senza custode dichiarato']]),
      tabella(['istituzione', 'pezzi', ''], righe.slice(0, 25).map(([c, n]) => [IND.custodi[c], n, el('span', {class: 'barra', style: `width:${Math.max(2, 100 * n / max)}%`})]))];
  },
  per_fonte(pezzi) {
    const per = {};
    for (const p of pezzi) (per[p[P.fonte]] ||= []).push(p);
    const mediana = xs => { const s = xs.slice().sort((a, b) => a - b); return s.length ? s[Math.floor(s.length / 2)] : null; };
    const righe = Object.entries(per).sort((a, b) => b[1].length - a[1].length).map(([f, ps]) => {
      const date = ps.filter(p => p[P.data]);
      const dich = date.filter(p => p[P.data][2]).length;
      return [NOMI_FONTI[IND.fonti[f]] || IND.fonti[f], ps.length, date.length ? `${mediana(date.map(p => p[P.data][0]))}–${mediana(date.map(p => p[P.data][1]))}` : 'nessuna data',
        date.length ? `${Math.min(...date.map(p => p[P.data][0]))}–${Math.max(...date.map(p => p[P.data][1]))}` : '',
        `${Math.round(100 * dich / Math.max(1, date.length))}%`, `${Math.round(100 * ps.filter(p => p[P.luogo_dich]).length / ps.length)}%`];
    });
    const quando = VAL.quando ? IND.concetti[VAL.quando] : null;
    return [...titolo('Sintesi', 'Le fonti una accanto all\'altra. La datazione tipica è la mediana degli anni di inizio e di fine che ciascuna fonte dà ai suoi pezzi; l\'arco va dal più antico al più recente.'),
      quando && quando.inizio !== undefined ? el('p', {class: 'metodo'}, `Per Wikidata, ${nome(VAL.quando)} va dal ${quando.inizio} al ${quando.fine}.`) : null,
      numeri([[pezzi.length, 'pezzi'], [righe.length, 'fonti']]),
      tabella(['fonte', 'pezzi', 'datazione tipica', 'arco delle date', 'date dichiarate dalla fonte', 'luogo dichiarato dalla fonte'], righe),
      el('p', {class: 'metodo'}, 'Una data o un luogo «dichiarati» sono scritti dalla fonte; gli altri li ha ricavati ArMoni con una regola, che la scheda di ogni pezzo nell\'esportazione Linked Art riporta.')];
  },
  silenzi(pezzi) {
    const per = {};
    for (const p of pezzi) (per[p[P.fonte]] ||= []).push(p);
    const pc = (ps, f) => Math.round(100 * ps.filter(f).length / Math.max(1, ps.length)) + '%';
    const righe = Object.entries(per).sort((a, b) => b[1].length - a[1].length).map(([f, ps]) => [NOMI_FONTI[IND.fonti[f]] || IND.fonti[f], ps.length,
      pc(ps, p => !p[P.data]), pc(ps, p => p[P.data] && !preciso(p[P.data])), pc(ps, p => !p[P.luoghi].length),
      pc(ps, p => !p[P.materiali].length), pc(ps, p => p[P.mercati].length)]);
    const tutti = pezzi;
    return [...titolo('Sintesi', 'Che cosa manca, fonte per fonte. Un dato che manca non dice che il fatto non è avvenuto: dice che le fonti consultate non lo registrano.'),
      numeri([[pc(tutti, p => !preciso(p[P.data])), `senza data precisa (entro ${IND.parametri.precisa} anni)`], [pc(tutti, p => !p[P.luoghi].length), 'senza luogo di produzione'],
        [pc(tutti, p => !p[P.mercati].length), 'senza destinazione dichiarata']]),
      tabella(['fonte', 'pezzi', 'senza data', 'data troppo larga', 'senza luogo', 'senza materiale', 'con destinazione dichiarata'], righe)];
  },
};
function destinazioni(pezzi) {
  const con = pezzi.filter(p => p[P.mercati].length);
  return el('p', {class: 'metodo'}, con.length ? `${NUM(con.length)} di questi pezzi dichiarano un mercato di destinazione.`
    : 'Nessuno di questi pezzi dichiara un mercato di destinazione: sulla destinazione le fonti tacciono.');
}
function prove(pezzi) {
  const MOSTRA = 40;
  const lista = el('ul', {class: 'prove'});
  const riga = p => {
    const d = p[P.data];
    return el('li', {}, el('div', {class: 'tt'}, p[P.url] ? el('a', {href: p[P.url], target: '_blank', rel: 'noopener'}, p[P.titolo] || p[P.id]) : p[P.titolo] || p[P.id]),
      el('div', {class: 'meta'}, [d ? `${d[0]}–${d[1]}` : 'senza data', d ? el('span', {class: 'grado'}, d[2] ? 'data dichiarata' : 'data dedotta') : null, ' · ',
        p[P.luoghi].map(nome).join(', ') || 'luogo non dichiarato', p[P.luoghi].length ? el('span', {class: 'grado'}, p[P.luogo_dich] ? 'dichiarato' : 'dedotto') : null,
        ' · ', p[P.materiali].map(nome).join(', ') || 'materiale non dichiarato', ' · ', NOMI_FONTI[IND.fonti[p[P.fonte]]] || IND.fonti[p[P.fonte]],
        p[P.custode] !== null ? `, ${IND.custodi[p[P.custode]]}` : '']));
  };
  lista.append(...pezzi.slice(0, MOSTRA).map(riga));
  const altri = pezzi.length > MOSTRA ? el('button', {onclick: e => { lista.append(...pezzi.slice(MOSTRA).map(riga)); e.target.remove(); }}, `Mostra tutti i ${NUM(pezzi.length)} pezzi`) : null;
  return [el('div', {class: 'strato'}, el('h2', {}, 'Le prove'), el('p', {class: 'orienta'}, 'I pezzi su cui si basa la sintesi. Il titolo porta alla scheda della fonte; accanto a data e luogo è indicato se li dichiara la fonte o li ha dedotti ArMoni.'), lista, altri)];
}
function metodo() {
  return el('div', {class: 'strato'}, el('h3', {}, 'Come è fatta questa risposta'),
    el('p', {class: 'metodo'}, 'ArMoni conta i pezzi delle fonti consultate che corrispondono ai concetti scelti. Un luogo conta solo se la fonte lo attribuisce al pezzo: un pezzo di Jingdezhen conta per la Cina solo se la fonte nomina anche la Cina. I luoghi di produzione sono territori, non stati di oggi, quando l\'oggetto è più antico dello stato.'),
    el('p', {class: 'metodo'}, 'Non c\'è nessuna AI: i numeri vengono dai dati e dalle regole scritte nel codice (armoni/indice.py e questa pagina). ',
      el('a', {href: 'https://github.com/danielemiradoli/armoni'}, 'Codice e dati'), ' · ', el('a', {href: '../fonti.html'}, 'Fonti e licenze')));
}

// ---------- la domanda nell'indirizzo: si salva e si condivide ----------
function scriviIndirizzo() {
  const q = new URLSearchParams({t: TIPO.id});
  for (const [k, v] of Object.entries(VAL)) if (v !== undefined && v !== '') q.set(k, v);
  history.replaceState(null, '', '#' + q.toString());
}
function leggiIndirizzo() {
  const q = new URLSearchParams(location.hash.slice(1));
  const t = IND.tipi.find(t => t.id === q.get('t'));
  if (!t) return;
  const valori = {};
  for (const c of t.caselle) if (q.has(c.id)) valori[c.id] = c.tipo === 'anno' ? anno(q.get(c.id)) : q.get(c.id);
  scegliTipo(t, valori);
}

fetch('indice.json').then(r => r.json()).then(ind => {
  IND = ind;
  disegnaTipi(); disegnaBussola(); leggiIndirizzo();
}).catch(() => { $('#inizio').append(el('p', {class: 'avviso'}, 'Non è stato possibile caricare i dati. Ricarica la pagina.')); });
