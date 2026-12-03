"""Scarica da Wikidata (CC0) i vocabolari multilingue di luoghi e di concetti Getty AAT.

Stesso metodo dei periodi (scarica_periodi.py): concetti, non parole. Ogni concetto porta le etichette e gli alias
in molte lingue, così la base riconosce ciò che le fonti scrivono ognuna nella sua lingua, e un utente può comporre
una domanda in qualunque lingua. Nessuna lista è scritta per una fonte.

- concetti: le voci Wikidata che portano un identificativo Getty AAT (P1014), con il loro ambito (materiale,
  tecnica, tipo di oggetto) ricavato dalla gerarchia di Wikidata. Il server Getty non è raggiungibile da qui:
  Wikidata fa da ponte, e l'identificativo AAT resta il riferimento.
- luoghi: le voci con un identificativo Getty TGN (P1667) e almeno SOGLIA_LUOGHI voci Wikipedia, più tutti gli
  stati, gli stati storici e i continenti senza soglia. La soglia è una scelta dichiarata: un luogo che le fonti
  nominano e che resta fuori risulta «non riconosciuto», non viene inventato.

Uscita: armoni/dati/concetti_aat.json.gz, armoni/dati/luoghi_wikidata.json.gz. Uso: python3 -m armoni.scarica_vocabolari [concetti|luoghi]
"""
import csv, gzip, io, json, subprocess, sys, time, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .scarica_periodi import LINGUE, UA

DATI = Path(__file__).resolve().parent / 'dati'
CACHE = Path('/tmp/armoni_vocabolari')
SOGLIA_LUOGHI = 10
PARALLELE = 4  # richieste contemporanee a Wikidata (il servizio ne accetta poche per indirizzo)
# radici degli ambiti. Per i materiali anche le sostanze e gli elementi chimici: su Wikidata il ferro è un «elemento
# chimico», non un sottotipo di «materiale», e senza questa radice ferro, rame o marmo non risultavano materiali
AMBITI = {'materiale': ['Q214609', 'Q79529', 'Q11344'], 'tecnica': ['Q2695280'], 'oggetto': ['Q16686448', 'Q4502142']}
SENZA_SOGLIA = {'Q6256': 'stato', 'Q3624078': 'stato', 'Q3024240': 'stato storico', 'Q5107': 'continente'}


def sparql(q, chiave=None):
    """Una query a Wikidata. Le risposte arrivano in JSON: una risposta troncata (succede, anche alla fine esatta di una
    riga) non è un JSON valido, quindi si riconosce sempre e si riprova. In CSV non si poteva distinguere."""
    if chiave:
        f = CACHE / f'{chiave}.json'
        if f.exists():
            return json.load(open(f))
    for t in range(5):
        r = subprocess.run(['curl', '-sS', '-m', '200', '-G', 'https://query.wikidata.org/sparql', '--data-urlencode', f'query={q}',
                            '-H', 'Accept: application/sparql-results+json', '-H', f'User-Agent: {UA}'], capture_output=True, text=True)
        try:
            dati = json.loads(r.stdout)
            righe = [{k: v['value'] for k, v in b.items()} for b in dati['results']['bindings']]
        except (ValueError, KeyError):
            time.sleep(10 * (t + 1))
            continue
        if chiave:
            CACHE.mkdir(exist_ok=True)
            json.dump(righe, open(CACHE / f'{chiave}.json', 'w'))
        return righe
    raise RuntimeError((r.stdout or '')[:300] + r.stderr[:300])


def qid(u):
    return u.rsplit('/', 1)[-1]


def etichette(ids, prefisso, gentilizi=False):
    """Etichette e alias, nelle lingue di LINGUE, per blocchi di voci. Per i luoghi anche i gentilizi (P1549:
    «Japanese», «giapponese», «日本の»…), perché le fonti scrivono spesso la cultura e non il paese."""
    out = {q: {} for q in ids}
    nomi = {q: {} for q in ids}
    filtro = ','.join(f'"{l}"' for l in LINGUE)
    gent = ' UNION { ?p wdt:P1549 ?t BIND("g" AS ?k) }' if gentilizi else ''
    lavori = [(f'''SELECT ?p ?t ?l ?k WHERE {{ VALUES ?p {{ {' '.join('wd:' + q for q in ids[i:i + 250])} }}
              {{ ?p rdfs:label ?t BIND("n" AS ?k) }} UNION {{ ?p skos:altLabel ?t BIND("a" AS ?k) }}{gent}
              BIND(LANG(?t) AS ?l) FILTER(?l IN ({filtro})) }}''',
               f'{prefisso}2_etichette{"_g" if gentilizi else ""}_{i}_{zlib.crc32(" ".join(ids[i:i + 250]).encode())}') for i in range(0, len(ids), 250)]
    for righe in in_parallelo(lavori):
        for r in righe:
            q = qid(r['p'])
            if r['k'] == 'n':
                nomi[q][r['l']] = r['t']
            e = out[q].setdefault(r['l'], [])
            if r['t'] not in e:
                e.append(r['t'])
    for q in ids:  # l'etichetta principale per prima, in ogni lingua
        for l, n in nomi[q].items():
            out[q][l].remove(n); out[q][l].insert(0, n)
    return out, nomi


def perdite(file, chiave, nuove):
    """Wikidata cambia: prima di sovrascrivere un vocabolario, dice quali voci ed etichette spariscono. Un'etichetta
    tolta può essere una correzione o una perdita (il gentilizio «Korean» della Corea, 2026); chi rigenera decide, e
    le perdite da recuperare vanno in dati/etichette_aggiunte.csv con il motivo."""
    if not file.exists():
        return
    vecchie = {v['qid']: v for v in json.load(gzip.open(file, 'rt', encoding='utf-8'))[chiave]}
    nuove = {v['qid']: v for v in nuove}
    voci = sorted(set(vecchie) - set(nuove))
    etich = [(q, l, e) for q, v in vecchie.items() if q in nuove for l, ts in v['etichette'].items()
             for e in ts if e not in nuove[q]['etichette'].get(l, [])]
    print(f'{file.name}: {len(voci)} voci e {len(etich)} etichette che la versione precedente aveva', voci[:10], etich[:20])


def in_parallelo(lavori):
    with ThreadPoolExecutor(PARALLELE) as ex:
        return list(ex.map(lambda qk: sparql(*qk), lavori))


def concetti():
    base = {}
    for r in sparql('SELECT ?i ?a ?s WHERE { ?i wdt:P1014 ?a ; wikibase:sitelinks ?s }', 'aat_base'):
        base.setdefault(qid(r['i']), {'qid': qid(r['i']), 'aat': r['a'], 'sitelinks': int(r['s']), 'ambiti': []})
    ids = sorted(base)
    radici = {q: a for a, qs in AMBITI.items() for q in qs}
    vr = ' '.join('wd:' + q for q in radici)
    lavori = [(f"SELECT DISTINCT ?i ?r WHERE {{ VALUES ?i {{ {' '.join('wd:' + q for q in ids[i:i + 300])} }} VALUES ?r {{ {vr} }} ?i wdt:P279* ?r }}",
               f'aat_ambiti_{i}_{zlib.crc32(vr.encode())}') for i in range(0, len(ids), 300)]
    for r in (r for righe in in_parallelo(lavori) for r in righe):
            a = radici[qid(r['r'])]
            c = base[qid(r['i'])]
            if a not in c['ambiti']:
                c['ambiti'].append(a)
    et, nomi = etichette(ids, 'aat')
    for q in ids:
        base[q]['etichette'], base[q]['nomi'] = et[q], nomi[q]
    tieni = [base[q] for q in ids if base[q]['ambiti'] and base[q]['etichette']]
    perdite(DATI / "concetti_aat.json.gz", "concetti", tieni)
    json.dump({'fonte': 'Wikidata (CC0), ponte verso Getty AAT (P1014)', 'ambiti': AMBITI, 'lingue': LINGUE, 'concetti': tieni},
              gzip.open(DATI / 'concetti_aat.json.gz', 'wt', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(len(ids), 'voci con AAT;', len(tieni), 'con un ambito (materiale, tecnica, oggetto)')


def luoghi():
    base = {}
    def aggiungi(r, classe=None):
        q = qid(r['i'])
        l = base.setdefault(q, {'qid': q, 'tgn': r.get('t') or None, 'sitelinks': int(r['s']), 'classi': []})
        if r.get('c'):
            try:
                lon, lat = r['c'].removeprefix('Point(').rstrip(')').split()
                l['lat'], l['lon'] = round(float(lat), 4), round(float(lon), 4)
            except ValueError:
                pass
        if r.get('p'):
            l['paese'] = qid(r['p'])
        if classe and classe not in l['classi']:
            l['classi'].append(classe)
    for r in sparql(f'''SELECT ?i ?t ?s (SAMPLE(?c0) AS ?c) (SAMPLE(?p0) AS ?p) WHERE {{ ?i wdt:P1667 ?t ; wikibase:sitelinks ?s .
            FILTER(?s >= {SOGLIA_LUOGHI}) OPTIONAL {{ ?i wdt:P625 ?c0 }} OPTIONAL {{ ?i wdt:P17 ?p0 }} }} GROUP BY ?i ?t ?s''', 'tgn_base'):
        aggiungi(r)
    for cl, nome in SENZA_SOGLIA.items():
        for r in sparql(f'''SELECT ?i ?s (SAMPLE(?c0) AS ?c) WHERE {{ ?i wdt:P31 wd:{cl} ; wikibase:sitelinks ?s .
                OPTIONAL {{ ?i wdt:P625 ?c0 }} }} GROUP BY ?i ?s''', f'luoghi_{cl}'):
            aggiungi(r, nome)
    ids = sorted(base)
    et, nomi = etichette(ids, 'luoghi', gentilizi=True)
    for q in ids:
        base[q]['etichette'], base[q]['nomi'] = et[q], nomi[q]
    tieni = [base[q] for q in ids if base[q]['etichette']]
    perdite(DATI / 'luoghi_wikidata.json.gz', 'luoghi', tieni)
    json.dump({'fonte': 'Wikidata (CC0), con identificativi Getty TGN (P1667)', 'soglia_sitelinks': SOGLIA_LUOGHI,
               'senza_soglia': SENZA_SOGLIA, 'lingue': LINGUE, 'luoghi': tieni},
              gzip.open(DATI / 'luoghi_wikidata.json.gz', 'wt', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(len(tieni), 'luoghi')


def date_stati():
    """Nascita (P571) e fine (P576) degli stati e degli stati storici: servono a non attribuire un oggetto a uno stato
    che al suo tempo non esisteva. Solo per gli stati: per i comuni Wikidata registra spesso la data dell'ultima fusione
    amministrativa, che non dice nulla sull'età del luogo."""
    from .vocabolari import vocabolario
    voci = vocabolario('luogo')[0]
    ids = sorted(q for q, v in voci.items() if set(v.get('classi', [])) & {'stato', 'stato storico'})
    lavori = [(f'''SELECT ?i (MIN(YEAR(?a0)) AS ?a) (MAX(YEAR(?b0)) AS ?b) WHERE {{
                  VALUES ?i {{ {' '.join('wd:' + q for q in ids[i:i + 250])} }}
                  OPTIONAL {{ ?i wdt:P571 ?a0 }} OPTIONAL {{ ?i wdt:P576 ?b0 }} }} GROUP BY ?i''',
               f'stati_date_{i}_{zlib.crc32(" ".join(ids[i:i + 250]).encode())}') for i in range(0, len(ids), 250)]
    date = {}
    for r in (r for righe in in_parallelo(lavori) for r in righe):
        if r.get('a') or r.get('b'):
            date[qid(r['i'])] = [int(r['a']) if r.get('a') else None, int(r['b']) if r.get('b') else None]
    json.dump({'fonte': 'Wikidata (CC0): P571 nascita, P576 fine', 'date': date},
              open(DATI / 'stati_date.json', 'w', encoding='utf-8'), separators=(',', ':'))
    print(len(ids), 'stati;', len(date), 'con almeno una data')


def gerarchia():
    """I genitori diretti (P279, sottoclasse di) di ogni concetto AAT, fra i concetti del vocabolario: la scala dal
    generale al particolare (ceramica → porcellana). La gerarchia è quella di Wikidata sui concetti Getty, non nostra."""
    from .vocabolari import vocabolario
    ids = sorted(vocabolario('concetto')[0])
    noti = set(ids)
    lavori = [(f"SELECT ?i ?p WHERE {{ VALUES ?i {{ {' '.join('wd:' + q for q in ids[i:i + 300])} }} ?i wdt:P279 ?p }}",
               f'genitori_{i}_{zlib.crc32(" ".join(ids[i:i + 300]).encode())}') for i in range(0, len(ids), 300)]
    gen = {}
    for r in (r for righe in in_parallelo(lavori) for r in righe):
        i, p = qid(r['i']), qid(r['p'])
        if p in noti and p != i:
            gen.setdefault(i, []).append(p)
    json.dump({'fonte': 'Wikidata (CC0): P279 fra i concetti con identificativo Getty AAT', 'genitori': gen},
              open(DATI / 'concetti_genitori.json', 'w', encoding='utf-8'), separators=(',', ':'))
    print(len(gen), 'concetti con almeno un genitore nel vocabolario')


# la natura di un luogo, per la sua precisione: P31 di Wikidata risalendo le sottoclassi (P279*). Una classe radice
# per livello; l'ordine conta: una città che è anche comune è una città (comune.PRECISIONE_LUOGO)
NATURA = [('istituzione', ['Q33506', 'Q31855']),  # museo, istituto di ricerca
          ('citta', ['Q486972']),                 # insediamento
          ('regione', ['Q5107']),                 # continente
          ('paese', ['Q6256', 'Q3624078']),       # stato, stato sovrano
          ('zona', ['Q56061', 'Q82794'])]         # ente amministrativo, area geografica


def precisione():
    """La precisione di ogni luogo del vocabolario (anche dei riconciliati e delle sedi). Uscita:
    armoni/dati/luoghi_precisione.json, {qid: livello}; i luoghi senza nessuna delle classi radice non ci sono, e la
    base lo dichiara invece di indovinare."""
    from .vocabolari import vocabolario
    ids = sorted(q for q in vocabolario('luogo')[0] if q.startswith('Q'))
    sedi = DATI / 'sedi.json'
    if sedi.exists():
        ids = sorted(set(ids) | set(json.load(open(sedi, encoding='utf-8'))['sedi']))
    radici = {r: liv for liv, rs in NATURA for r in rs}
    vr = ' '.join('wd:' + r for r in radici)
    def blocco(parte):  # un blocco che va oltre il tempo del servizio si divide in due, finché passa
        try:
            return sparql(f"SELECT DISTINCT ?i ?r WHERE {{ VALUES ?i {{ {' '.join('wd:' + q for q in parte)} }} "
                          f"VALUES ?r {{ {vr} }} ?i wdt:P31/wdt:P279* ?r }}",
                          f'natura_{len(parte)}_{zlib.crc32((" ".join(parte) + vr).encode())}')
        except RuntimeError:
            if len(parte) == 1:
                print('senza risposta:', parte[0])
                return []
            return blocco(parte[:len(parte) // 2]) + blocco(parte[len(parte) // 2:])
    with ThreadPoolExecutor(PARALLELE) as ex:
        risposte = list(ex.map(blocco, [ids[i:i + 200] for i in range(0, len(ids), 200)]))
    trovate = {}
    for r in (r for righe in risposte for r in righe):
        trovate.setdefault(qid(r['i']), set()).add(radici[qid(r['r'])])
    ordine = [liv for liv, _ in NATURA]
    out = {q: min(liv, key=ordine.index) for q, liv in sorted(trovate.items())}
    json.dump({'fonte': 'Wikidata (CC0): P31/P279* verso le classi radice', 'radici': dict(NATURA), 'precisione': out},
              open(DATI / 'luoghi_precisione.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(out)} luoghi su {len(ids)} con una precisione;', dict(__import__("collections").Counter(out.values())))


def sedi():
    """Le sedi dei musei che le fonti nominano (armoni/fonti/*: SEDE, SEDI), con nome e coordinate (P625): sono i punti
    dove i pezzi sono conservati. Uscita: armoni/dati/sedi.json."""
    from .fonti import SEDI_QID
    ids = sorted(set(SEDI_QID))
    righe = sparql(f"""SELECT ?i ?c (LANG(?n) AS ?l) ?n WHERE {{ VALUES ?i {{ {' '.join('wd:' + q for q in ids)} }}
                   ?i wdt:P625 ?c . ?i rdfs:label ?n FILTER(LANG(?n) IN ("it", "en")) }}""", f'sedi_{zlib.crc32(" ".join(ids).encode())}')
    out = {}
    for r in righe:
        q = qid(r['i'])
        lo, la = r['c'].removeprefix('Point(').rstrip(')').split()
        s = out.setdefault(q, {'lat': round(float(la), 4), 'lon': round(float(lo), 4), 'nomi': {}})
        s['nomi'][r['l']] = r['n']
    mancano = set(ids) - set(out)
    json.dump({'fonte': 'Wikidata (CC0): P625 e etichette', 'sedi': out}, open(DATI / 'sedi.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(len(out), 'sedi', ('; senza coordinate: ' + ', '.join(sorted(mancano))) if mancano else '')


if __name__ == '__main__':
    for cosa in sys.argv[1:] or ['concetti', 'luoghi', 'date_stati', 'gerarchia', 'sedi', 'precisione']:
        {'concetti': concetti, 'luoghi': luoghi, 'date_stati': date_stati, 'gerarchia': gerarchia, 'sedi': sedi,
         'precisione': precisione}[cosa]()
