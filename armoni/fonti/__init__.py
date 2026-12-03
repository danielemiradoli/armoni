"""Un lettore per fonte, scritto una volta e usato da tutti i fili.

Ogni lettore espone `schede(ctx)` e restituisce, per ogni record, un dizionario con:

- `campi`: i campi originali della fonte, con i loro nomi, su cui i fili scrivono le regole di inclusione;
- i campi comuni: id, fonte, titolo, cultura, data_testo, inizio, fine, tecnica, classe, url, licenza, wikidata;
- `luogo_testo`: i campi in cui la fonte scrive il luogo di produzione (se manca vale `cultura`), letti con le regole
  della base (armoni/luoghi.py); oppure `origine` già risolta, come QID, quando la fonte la dichiara in forma
  strutturata (Wikidata); `centro` e `paese`: i testi per i vecchi gazzettieri dei fili, solo come ripiego;
- facoltativi: `materia` (materiale e tecnica come li scrive la fonte) e `materiali` (concetti, se il lettore ha
  una tabella di corrispondenza: armoni/fonti/corrispondenze/); `custode` (l'istituzione che conserva il pezzo, come la scrive la fonte) e `custode_qid`; `incerto`, `sede` (QID del museo), `mercato`/`export_senza_meta`, `nota_data`, `extra` (campi propri della fonte).

Il lettore interpreta la fonte (date, epoche, luoghi strutturati), non decide che cosa entra in un filo.
"""
from . import met, cma, aic, colbase, emuseum, wikidata  # noqa: F401

LETTORI = {'met': met, 'cma': cma, 'aic': aic, 'colbase': colbase, 'emuseum': emuseum, 'wd': wikidata}
# le sedi (i musei) che i lettori nominano, come QID di Wikidata: nome e coordinate in armoni/dati/sedi.json
SEDI_QID = [met.SEDE, cma.SEDE, aic.SEDE, *colbase.SEDI.values(), emuseum.NMK, 'Q884']
