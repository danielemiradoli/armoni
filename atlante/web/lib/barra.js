/* La barra di ArMoni, uguale in tutte le pagine.
   La pagina scrive <nav id="am-barra" data-radice="…"></nav> dentro la sua intestazione e
   data-strumento="atlante|temi|ambiti|relazioni|fonti" sull'elemento <html>; questo file fa il resto.
   Gli strumenti sono voci di pari livello: aggiungerne uno vuol dire aggiungere una riga qui. */
(() => {
  const STRUMENTI = [
    {s: 'atlante', nome: 'Atlante', url: 'index.html', dice: 'Il globo e il tempo: i pezzi di un filo, i contesti, i periodi'},
    {s: 'temi', nome: 'Temi', url: 'domanda/', dice: 'Un materiale, un luogo, un periodo: il quadro di tutte le collezioni consultate'},
    {s: 'ambiti', nome: 'Ambiti', url: 'ambiti.html', dice: "Le grandi famiglie dell'arte, dal generale al particolare"},
    {s: 'relazioni', nome: 'Relazioni', url: 'relazioni.html', dice: 'I legami fra movimenti, scuole, stili e periodi dichiarati da Wikidata'},
  ];
  const nav = document.getElementById('am-barra');
  if (!nav) return;
  const radice = nav.dataset.radice || '';
  const qui = document.documentElement.dataset.strumento;
  nav.classList.add('am-barra');
  nav.setAttribute('aria-label', 'Strumenti di ArMoni');
  nav.innerHTML = `<a class="am-marchio" href="${radice}index.html">ArMoni<small>prototipo</small></a>
    <ul class="am-strumenti">${STRUMENTI.map(t => `<li><a href="${radice}${t.url}" data-s="${t.s}" title="${t.dice}"${t.s === qui ? ' aria-current="page"' : ''}>${t.nome}</a></li>`).join('')}</ul>`;
  // Su quali pezzi lavora ogni strumento: i numeri vengono da lib/universi.json (atlante/src/universi.py)
  const N = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.');  // 8.977, come nelle altre pagine
  const det = document.createElement('details');
  det.className = 'am-universo';
  nav.appendChild(det);
  fetch(radice + 'lib/universi.json').then(r => r.json()).then(U => {
    const quanto = {atlante: `su ${N(U.atlante.pezzi)} pezzi`, temi: `su ${N(U.temi.pezzi)} pezzi`, ambiti: `su ${N(U.ambiti.pezzi)} pezzi`,
      relazioni: `${N(U.relazioni.legami)} legami`}[qui] || 'che cosa conta';
    const righe = {
      atlante: `${N(U.atlante.pezzi)} pezzi in ${U.atlante.fili.length} fili: ${U.atlante.fili.map(f => `${f.nome.toLowerCase()} ${N(f.pezzi)}`).join(', ')}. Ogni pezzo entra in un filo con una regola dichiarata.`,
      temi: `${N(U.temi.pezzi)} pezzi da ${U.temi.fonti} fonti e ${U.temi.istituzioni} istituzioni: tutti quelli letti dalla base, con il materiale, il luogo, il periodo e il tipo che la fonte dichiara.`,
      ambiti: `Gli stessi ${N(U.ambiti.pezzi)} pezzi dei Temi, raccolti nelle grandi famiglie di materia che la fonte dichiara.`,
      relazioni: `${N(U.relazioni.legami)} legami fra ${N(U.relazioni.contesti)} contesti (movimenti, scuole, stili, periodi), dichiarati da Wikidata. Non contiene pezzi.`,
    };
    det.innerHTML = `<summary title="Su quali pezzi lavora questo strumento">${quanto}</summary>
      <div class="am-pop" role="group" aria-label="Su quali pezzi lavora ogni strumento">
        <p class="am-pop-t">Su quali pezzi lavora ogni strumento</p>
        <dl>${STRUMENTI.map(t => `<div${t.s === qui ? ' class="qui"' : ''}><dt data-s="${t.s}">${t.nome}</dt><dd>${righe[t.s]}</dd></div>`).join('')}</dl>
        <p class="am-pop-n">Per questo lo stesso materiale può dare numeri diversi: nell'Atlante si contano solo i pezzi di un filo, nei Temi e negli Ambiti tutti i pezzi che lo dichiarano, varietà comprese.</p>
      </div>`;
  }).catch(() => det.remove());
  document.addEventListener('click', e => { if (det.open && !det.contains(e.target)) det.open = false; });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && det.open) { det.open = false; det.querySelector('summary')?.focus(); } });
  const header = nav.closest('header');
  // il Tavolo è uno per tutto ArMoni: dalle altre pagine si vede quante schede ha e ci si arriva (si apre nell'Atlante)
  if (header && qui !== 'atlante' && window.ArMoniTavolo) {
    const t = document.createElement('a');
    t.className = 'am-tavolo'; t.href = radice + 'index.html#tavolo'; t.title = 'Il Tavolo si apre nell\'Atlante, con le schede messe da ogni strumento';
    const conta = () => { let n = 0; try { n = ArMoniTavolo.conta(); } catch (e) { } t.innerHTML = `Tavolo <span class="n">${n}</span>`; };
    conta(); addEventListener('armoni-tavolo', conta);
    header.appendChild(t);
  }
  if (header && !header.querySelector('.am-fonti') && qui !== 'fonti') {
    const a = document.createElement('a');
    a.className = 'am-fonti'; a.href = radice + 'fonti.html'; a.textContent = 'Fonti e licenze';
    header.appendChild(a);
  }
})();
