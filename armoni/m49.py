"""Le regioni del mondo secondo UN M49.

`CLAUDE.md` (regola 2) dice che per le regioni del mondo il riferimento e' UN M49.
Fino al 4 dicembre 2026 nessuna parte del progetto lo usava: l'Atlante aveva una
tabella scritta a mano, con i nomi dei paesi della carta del 2010 (`atlante/data/
macroregioni.csv`), e la base non aveva niente. Questo file porta lo standard nella
base.

    python3 -m armoni.m49        # scarica la tabella e la scrive in dati/m49.json

La tabella viene da chi la pubblica, la Divisione statistica delle Nazioni Unite
(unstats.un.org/unsd/methodology/m49/overview). Ogni paese ha un codice M49, una
regione (Africa, Americhe, Asia, Europa, Oceania) e una sottoregione (Asia orientale,
Europa meridionale...). Il codice ISO a tre lettere serve ad agganciare la tabella ai
luoghi di ArMoni, che sono identificativi Wikidata: il legame e' la proprieta' P298.

Qui non si traduce niente: i nomi restano quelli dello standard. Servono a decidere,
non si mostrano.
"""
import json
import pathlib
import re
import html as _html
import subprocess
import sys

DATI = pathlib.Path(__file__).resolve().parent / 'dati'
FILE = DATI / 'm49.json'
PAGINA = 'https://unstats.un.org/unsd/methodology/m49/overview/'
UA = "ArMoni/1.0 (base di conoscenza sulla storia dell'arte; https://github.com/danielemiradoli)"

# Che cosa conta come «Europa e Nord America», il blocco che le proposte non possono
# avere su tutti e due i lati: la regione Europa (150) e la sottoregione America
# settentrionale (021), che in M49 tiene Stati Uniti, Canada, Groenlandia, Bermuda e
# Saint-Pierre. L'America Latina e' un'altra sottoregione e non rientra.
EUROPA = '150'
AMERICA_SETTENTRIONALE = '021'


def _curl(url, *args):
    r = subprocess.run(['curl', '-sS', '-m', '120', '-A', UA, *args, url],
                       capture_output=True, text=True)
    if not r.stdout:
        raise RuntimeError(f'{url}: nessuna risposta ({r.stderr[:200]})')
    return r.stdout


def _tabella():
    """La tabella M49 come la pubblica unstats: una riga per paese."""
    pagina = _curl(PAGINA)
    corpo = pagina[pagina.index('<tbody'):pagina.index('</tbody>')]
    fuori = []
    for riga in re.findall(r'<tr[^>]*>(.*?)</tr>', corpo, re.S):
        c = [_html.unescape(re.sub(r'<[^>]+>', '', x)).strip()
             for x in re.findall(r'<td[^>]*>(.*?)</td>', riga, re.S)]
        if len(c) < 12 or not c[11]:
            continue
        fuori.append({'iso3': c[11], 'm49': c[9], 'nome': c[8],
                      'regione': c[2], 'regione_nome': c[3],
                      'sottoregione': c[4] or c[2], 'sottoregione_nome': c[5] or c[3]})
    if len(fuori) < 200:
        raise RuntimeError(f'letti solo {len(fuori)} paesi: la pagina e\' cambiata')
    return fuori


def _iso_dei_paesi():
    """Identificativo Wikidata -> codice ISO a tre lettere, per tutti gli stati."""
    q = ('SELECT ?x ?iso WHERE { ?x wdt:P298 ?iso . '
         'FILTER NOT EXISTS { ?x wdt:P576 ?fine } }')
    testo = _curl('https://query.wikidata.org/sparql', '-X', 'POST',
                  '--data-urlencode', f'query={q}',
                  '-H', 'Accept: application/sparql-results+json')
    d = json.loads(testo)
    return {b['x']['value'].rsplit('/', 1)[-1]: b['iso']['value']
            for b in d['results']['bindings']}


def scarica():
    paesi = _tabella()
    iso = _iso_dei_paesi()
    per_iso = {p['iso3']: p for p in paesi}
    legati = {q: per_iso[i] for q, i in iso.items() if i in per_iso}
    fuori = {
        'fonte': 'UN Statistics Division, Standard Country or Area Codes for Statistical Use (M49), '
                 + PAGINA + '; legame con Wikidata attraverso P298 (ISO 3166-1 alpha-3)',
        'paesi': paesi,
        'per_qid': {q: {'iso3': v['iso3'], 'regione': v['regione'], 'sottoregione': v['sottoregione'],
                        'nome': v['sottoregione_nome']} for q, v in legati.items()},
    }
    DATI.mkdir(exist_ok=True)
    json.dump(fuori, open(FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(paesi), 'paesi nella tabella M49;', len(legati), 'agganciati a Wikidata')
    return fuori


_cache = None
_madri = None


def tabella():
    global _cache
    if _cache is None:
        if not FILE.exists():
            raise SystemExit(f'manca {FILE}: esegui `python3 -m armoni.m49`')
        _cache = json.load(open(FILE, encoding='utf-8'))['per_qid']
    return _cache


def regione_madre(sottoregione):
    """La regione (Africa, Americhe, Asia, Europa, Oceania) di una sottoregione."""
    global _madri
    if _madri is None:
        d = json.load(open(FILE, encoding='utf-8'))
        _madri = {p['sottoregione']: p['regione'] for p in d['paesi']}
        _madri.update({p['regione']: p['regione'] for p in d['paesi']})
    return _madri.get(sottoregione)


def regione(qid_paese):
    """La sottoregione M49 di un paese (codice), oppure None se non e' in tabella."""
    v = tabella().get(str(qid_paese or '').split(':')[-1])
    return v['sottoregione'] if v else None


def europa_o_nordamerica(qid_paese):
    v = tabella().get(str(qid_paese or '').split(':')[-1])
    return bool(v) and blocco_ricco(v['sottoregione'])


def blocco_ricco(sottoregione):
    """Vero per Europa e America settentrionale, il blocco che non puo' stare su tutti
    e due i lati di un confronto."""
    return sottoregione == AMERICA_SETTENTRIONALE or regione_madre(sottoregione) == EUROPA


if __name__ == '__main__':
    scarica()
