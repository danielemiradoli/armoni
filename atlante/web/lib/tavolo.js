/* Il Tavolo di ArMoni: uno solo per tutti gli strumenti, nella memoria di questo browser.
   Ogni scheda porta con sé quello che serve per mostrarla anche dove il pezzo non è nei dati della pagina
   (titolo, data, luogo, istituzione, indirizzo della fonte) e da dove viene (lo strumento e la vista).
   L'Atlante la arricchisce con i suoi dati quando il pezzo è nel filo che stai guardando.

   Prima del 4 dicembre 2026 ogni filo dell'Atlante aveva i suoi tavoli (armoni-tavoli-blu, -lacca, -confronto):
   alla prima lettura confluiscono qui, con il nome del filo accanto al nome del tavolo se due si chiamano uguali.
   Le chiavi vecchie restano dove sono, per non perdere nulla. */
(() => {
  const K = 'armoni-tavoli';
  const FILI = {blu: 'blu e bianco', lacca: 'lacca', confronto: 'confronto'};
  const vuoto = () => ({attivo: 'Tavolo 1', tavoli: {'Tavolo 1': []}});
  const json = k => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } };
  function migra() {
    const st = {attivo: null, tavoli: {}};
    for (const f of Object.keys(FILI)) {
      let v = json('armoni-tavoli-' + f);
      if (!v) { const vecchio = json(f === 'blu' ? 'armoni-tavolo' : 'armoni-tavolo-' + f); if (Array.isArray(vecchio) && vecchio.length) v = {attivo: 'Tavolo 1', tavoli: {'Tavolo 1': vecchio}}; }
      if (!v || !v.tavoli) continue;
      for (const [nome, schede] of Object.entries(v.tavoli)) {
        if (!schede.length && Object.keys(st.tavoli).length) continue;  // un tavolo vuoto di un altro filo non serve
        let k = st.tavoli[nome] ? `${nome} · ${FILI[f]}` : nome, i = 2; while (st.tavoli[k]) k = `${nome} · ${FILI[f]} (${i++})`;
        st.tavoli[k] = schede.map(c => ({filo: f, strumento: 'atlante', ...c}));
        if (!st.attivo || (f === 'blu' && nome === v.attivo)) st.attivo = k;
      }
    }
    return st.attivo ? st : vuoto();
  }
  function leggi() {
    let st = json(K);
    if (!st || !st.tavoli) { st = migra(); scrivi(st, true); }
    if (!Object.keys(st.tavoli).length) st.tavoli['Tavolo 1'] = [];
    if (!st.tavoli[st.attivo]) st.attivo = Object.keys(st.tavoli)[0];
    return st;
  }
  function scrivi(st, zitto) {
    localStorage.setItem(K, JSON.stringify(st));  // chi chiama gestisce l'errore (memoria piena, navigazione privata)
    if (!zitto) dispatchEvent(new CustomEvent('armoni-tavolo'));
  }
  // mette una scheda sul tavolo attivo; restituisce false se c'era già
  function metti(scheda) {
    const st = leggi(), t = st.tavoli[st.attivo];
    if (t.some(c => c.id === scheda.id)) return false;
    const i = t.length;
    t.push({x: 16 + (i % 5) * 276, y: 14 + Math.floor(i / 5) * 290, nota: '', quando: new Date().toISOString().slice(0, 10), ...scheda});
    scrivi(st); return true;
  }
  const ha = id => { const st = leggi(); return st.tavoli[st.attivo].some(c => c.id === id); };
  const conta = () => { const st = leggi(); return st.tavoli[st.attivo].length; };
  // un cambio fatto in un'altra scheda del browser arriva come evento «storage»: lo si inoltra con lo stesso nome
  addEventListener('storage', e => { if (e.key === K) dispatchEvent(new CustomEvent('armoni-tavolo')); });
  window.ArMoniTavolo = {leggi, scrivi, metti, ha, conta};
})();
