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
  const header = nav.closest('header');
  if (header && !header.querySelector('.am-fonti') && qui !== 'fonti') {
    const a = document.createElement('a');
    a.className = 'am-fonti'; a.href = radice + 'fonti.html'; a.textContent = 'Fonti e licenze';
    header.appendChild(a);
  }
})();
