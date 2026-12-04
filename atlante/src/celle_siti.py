"""La posizione dei siti archeologici nei file pubblici: la cella, non il punto.

Decisione di Daniele, 4 dicembre 2026. Un sito archeologico si pubblica come la cella
di una griglia fissa che lo contiene — `comune.SITO_CELLA_GRADI`, circa 11 km di lato —
e non come le sue coordinate vere.

Perche' la griglia e non un cerchio attorno al punto: il cerchio ha il centro sullo
scavo, quindi lo rivela comunque. Dentro una cella il punto vero puo' stare ovunque.

La regola non fa eccezioni, nemmeno per Ostia o per Bagan, dove non servirebbe. Cosi'
ArMoni non deve giudicare quali siti sono abbastanza noti da poterli esporre, e i siti
minori che arriveranno con le fonti archeologiche sono protetti dal primo giorno.

La base tiene le coordinate della fonte: la riduzione la fa chi scrive i file pubblici,
cioe' l'Atlante. Questo modulo lo fa subito dopo che il filo e' stato scritto, dentro
`build.py` e `filo_lacca.py`, prima che qualunque altro passo legga quei file: le
misure, gli aloni e la mappa devono vedere tutti la stessa posizione.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent))
import comune  # noqa: E402


def siti() -> set:
    """Gli identificativi dei siti archeologici, dalla base. Si legge di la' e non si
    copia qui: la base li ricava da Wikidata (P31/P279* Q839954) e l'elenco cresce."""
    f = ROOT.parent / 'armoni/dati/luoghi_precisione.json'
    return set(json.load(open(f, encoding='utf-8'))['siti_archeologici'])


def riduci_voci(voci, elenco=None) -> int:
    """Porta alla cella ogni voce che sia un sito archeologico. Una voce e' un
    dizionario con `lat`, `lon` e un identificativo (`qid` o `id`).

    Si guarda l'elenco della base e non solo il campo `sito_archeologico`, perche' i
    luoghi arrivano nei file pubblici da piu' strade — i fili, i contesti, i conteggi
    del V&A — e solo la prima porta quel campo. Un sito pubblicato per un'altra strada
    sarebbe un punto esatto pubblicato lo stesso.
    """
    elenco = siti() if elenco is None else elenco
    n = 0
    for v in voci:
        q = str(v.get('qid') or v.get('id') or '').split(':')[-1]
        if q not in elenco or v.get('lat') is None:
            continue
        (lat, lon), bordi = comune.cella_sito(float(v['lat']), float(v['lon']))
        v['lat'], v['lon'] = lat, lon
        v['cella'] = list(bordi)       # sud, ovest, nord, est: la mappa disegna questa
        v['sito_archeologico'] = True
        n += 1
    return n


def riduci(percorso) -> int:
    """Porta i siti archeologici del file al centro della loro cella. Torna quanti."""
    f = pathlib.Path(percorso)
    if not f.exists():
        return 0
    luoghi = json.load(open(f, encoding='utf-8'))
    n = riduci_voci(luoghi)
    if n:
        json.dump(luoghi, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    return n


def riduci_dentro(percorso, dove) -> int:
    """Come `riduci`, per un file che tiene i luoghi dentro una struttura: `dove` e'
    la funzione che, dato il contenuto, restituisce l'elenco delle voci da ridurre."""
    f = pathlib.Path(percorso)
    if not f.exists():
        return 0
    dati = json.load(open(f, encoding='utf-8'))
    n = riduci_voci(dove(dati))
    if n:
        json.dump(dati, open(f, 'w', encoding='utf-8'), ensure_ascii=False)
    return n


def tutti() -> int:
    """Tutti i file pubblici che portano coordinate di luoghi.

    I fili passano di qua perche' li scrive la base; contesti e V&A riducono gia' al
    momento di scriversi, e ripassarci non cambia niente — ma un file vecchio, scritto
    prima della regola, qui si corregge. L'elenco sta in un posto solo: se nasce un
    altro file con dentro dei luoghi, si aggiunge qui e il test lo controlla.
    """
    n = 0
    coppie = [(f, None) for f in [ROOT / 'web/luoghi.json', *sorted((ROOT / 'web/fili').glob('*/luoghi.json'))]]
    coppie += [(ROOT / 'web/densita_vam.json', lambda d: d['luoghi']),
               (ROOT / 'web/contesti.json', lambda d: [l for e in d['elementi'] for l in e['luoghi']])]
    for f, dove in coppie:
        k = riduci(f) if dove is None else riduci_dentro(f, dove)
        if k:
            print(f'{f.relative_to(ROOT)}: {k} siti archeologici portati al centro della cella')
        n += k
    return n


if __name__ == '__main__':
    print(tutti(), 'siti ridotti alla cella')
