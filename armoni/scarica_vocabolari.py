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
from . import RADICE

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


def ambigui():
    """I concetti che Wikidata mette sotto la radice dei materiali e sotto quella delle tecniche insieme (l'acquaforte
    vi risulta sottoclasse di «materiale»). Si decide con regole dichiarate, in quest'ordine:
    1. se il concetto è istanza (P31) di una tecnica (P279* tecnica), è una tecnica;
    2. altrimenti vale ciò che si è deciso per un suo genitore fra gli ambigui (l'acquatinta segue l'acquaforte);
    3. altrimenti, se uno dei suoi genitori diretti è una radice, vale quella (la tela: sottoclasse di «materiale»);
    4. altrimenti non si decide: la base non lo dichiara né materiale né tecnica.
    Uscita: armoni/dati/concetti_ambigui.json, {qid: {ambito, regola}}."""
    from .vocabolari import vocabolario
    voci = vocabolario('concetto')[0]
    gen = json.load(open(DATI / 'concetti_genitori.json', encoding='utf-8'))['genitori']
    amb = sorted(q for q, v in voci.items() if {'materiale', 'tecnica'} <= set(v['ambiti']))
    righe = sparql(f"""SELECT DISTINCT ?i WHERE {{ VALUES ?i {{ {' '.join('wd:' + q for q in amb)} }}
                   ?i wdt:P31 ?c . ?c wdt:P279* wd:{AMBITI['tecnica'][0]} }}""", f'ambigui_{zlib.crc32(" ".join(amb).encode())}')
    istanze = {qid(r['i']) for r in righe}
    radice = {r: a for a in ('materiale', 'tecnica') for r in AMBITI[a]}
    out = {q: {'ambito': 'tecnica', 'regola': 1} for q in amb if q in istanze}
    def passo(regola, decide):
        nuovi = {}
        for q in amb:
            if q not in out:
                d = decide(q)
                if len(d) == 1:
                    nuovi[q] = {'ambito': d.pop(), 'regola': regola}
        out.update(nuovi)
        return bool(nuovi)
    # la regola 2 finché decide qualcosa; poi la 3; e di nuovo la 2 sui figli di ciò che la 3 ha deciso
    while passo(2, lambda q: {out[p]['ambito'] for p in gen.get(q, []) if p in out}) or \
            passo(3, lambda q: {radice[p] for p in gen.get(q, []) if p in radice}):
        pass
    for q in amb:
        out.setdefault(q, {'ambito': None, 'regola': 4})
    json.dump({'fonte': 'Wikidata (CC0): P31 e P279', 'regole': ambigui.__doc__, 'concetti': out},
              open(DATI / 'concetti_ambigui.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(out), 'concetti ambigui:', dict(__import__('collections').Counter(str(v['ambito']) for v in out.values())))


CONFINI_GIT = 'https://github.com/aourednik/historical-basemaps'
STATI_POLITICI = ['Q3024240', 'Q7275', 'Q6256', 'Q1048835', 'Q28171280', 'Q417175']  # paese storico, stato, paese,
#   entità politico-territoriale, antico stato, regno… (radici per riconoscere i nomi dei confini come entità politiche)


def allora():
    """Lo stato a cui ogni luogo apparteneva, anno per anno, da due fonti tenute distinte:
    1. Wikidata: le dichiarazioni P17 (paese) con data d'inizio o di fine (P580, P582). Dove ci sono, valgono loro.
    2. I confini storici di historical-basemaps (GPL-3.0): istantanee del mondo in anni dati (1492, 1530, 1600…), con
       una precisione dichiarata per ogni confine. Per ogni luogo con coordinate e ogni istantanea, il nome del
       territorio che contiene il punto. I nomi si collegano a Wikidata quando un'entità politica porta quel nome
       inglese esatto (nome principale o alternativo); gli altri (culture, popoli, aree senza stato) non si usano.
    I confini sono approssimati: chi li usa lo dichiara. Uscita: armoni/dati/luoghi_allora.json.gz."""
    import shapely
    from shapely.geometry import shape, Point
    from .vocabolari import vocabolario
    voci = vocabolario('luogo')[0]
    ids = sorted(q for q in voci if q.startswith('Q'))
    # 1. Wikidata
    lavori = [(f"""SELECT ?i ?s ?a ?b WHERE {{ VALUES ?i {{ {' '.join('wd:' + q for q in ids[i:i + 300])} }}
               ?i p:P17 ?st . ?st ps:P17 ?s . OPTIONAL {{ ?st pq:P580 ?a }} OPTIONAL {{ ?st pq:P582 ?b }}
               FILTER(BOUND(?a) || BOUND(?b)) }}""", f'allora_p17_{zlib.crc32(" ".join(ids[i:i + 300]).encode())}')
              for i in range(0, len(ids), 300)]
    def anno(x):  # «1797-01-01T00:00:00Z» → 1797; «-0500-…» → -500; un valore ignoto (nodo vuoto) → None
        m = __import__('re').match(r'(-?\d+)-', x or '')
        return int(m.group(1)) if m else None
    p17 = {}
    for r in (r for righe in in_parallelo(lavori) for r in righe):
        p17.setdefault(qid(r['i']), []).append([qid(r['s']), anno(r.get('a')), anno(r.get('b'))])
    # 2. i confini storici: il repository si scarica una volta nella cache
    rep = CACHE / 'historical-basemaps'
    if not rep.exists():
        subprocess.run(['git', 'clone', '-q', '--depth', '1', CONFINI_GIT, str(rep)], check=True)
    commit = subprocess.run(['git', '-C', str(rep), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    punti = [(q, Point(voci[q]['lon'], voci[q]['lat'])) for q in ids if voci[q].get('lat') is not None]
    nomi, indice_nomi, istantanee, carte = [], {}, {}, {}
    for g in sorted((rep / 'geojson').glob('world_*.geojson'), key=lambda p: int(p.stem.split('_')[1].replace('bc', '-'))):
        a = int(g.stem.split('_')[1].replace('bc', '-'))
        geo = [(shape(f['geometry']), f['properties']) for f in json.load(open(g, encoding='utf-8'))['features']
               if f.get('geometry') and (f['properties'] or {}).get('NAME')]
        carte[a] = geo
        albero = shapely.STRtree([x for x, _ in geo])
        dentro = {}
        for q, p in punti:
            for k in albero.query(p, predicate='within'):
                n = geo[k][1]['NAME']
                if n not in indice_nomi:
                    indice_nomi[n] = len(nomi)
                    nomi.append({'nome': n})
                dentro[q] = [indice_nomi[n], geo[k][1].get('BORDERPRECISION')]
                break
        istantanee[a] = dentro
        print(g.name, len(dentro), 'luoghi dentro un confine', flush=True)
    # i nomi dei confini come entità politiche di Wikidata, se un'entità porta quel nome inglese esatto
    for i in range(0, len(nomi), 150):
        vv = ' '.join(json.dumps(x['nome']) + '@en' for x in nomi[i:i + 150])
        righe = sparql(f"""SELECT ?n ?i ?it ?s ?da ?a WHERE {{ VALUES ?n {{ {vv} }} {{ ?i rdfs:label ?n }} UNION {{ ?i skos:altLabel ?n }}
                       ?i wdt:P31/wdt:P279* ?c . VALUES ?c {{ {' '.join('wd:' + c for c in STATI_POLITICI)} }}
                       ?i wikibase:sitelinks ?s . OPTIONAL {{ ?i rdfs:label ?it FILTER(LANG(?it) = 'it') }}
                       OPTIONAL {{ ?i wdt:P571 ?da }} OPTIONAL {{ ?i wdt:P576 ?a }}
                       BIND(EXISTS {{ ?i wdt:P31/wdt:P279* ?st . VALUES ?st {{ {' '.join('wd:' + c for c in STATI_POLITICI[:3])} }} }} AS ?stato) }}""",
                       f'allora_nomi4_{zlib.crc32(vv.encode())}')
        cand = {}
        for r in righe:
            c = cand.setdefault((r['n'], qid(r['i'])), {'it': r.get('it'), 's': int(r['s']), 'da': None, 'a': None,
                                                         'stato': r.get('stato') == 'true'})
            da, fi = anno(r.get('da')), anno(r.get('a'))
            c['da'] = min(x for x in (c['da'], da) if x is not None) if da is not None or c['da'] is not None else None
            c['a'] = max(x for x in (c['a'], fi) if x is not None) if fi is not None or c['a'] is not None else None
        for x in nomi[i:i + 150]:
            # fra più entità con lo stesso nome si tengono tutte, con le loro date: si sceglie all'uso, per anno.
            # Prima gli stati (paese storico, stato, paese), poi le altre entità politiche (una città, una provincia):
            # «Venice» su una carta del 1715 è la Repubblica di Venezia, non il comune
            x['entita'] = [e[:5] for e in sorted(([q, c['it'], c['s'], c['da'], c['a'], c['stato']] for (n, q), c in cand.items()
                                                   if n == x['nome']), key=lambda e: (not e[5], -e[2]))]
    # i nomi della carta che Wikidata non conosce in quella forma, collegati a mano con il motivo
    # (dati/confini_nomi_aggiunti.csv; i QID controllati su Wikidata, con nome e date, il 3 dicembre 2026)
    # un nome può valere per più territori di oggi (qid separati da «|»): il primo è l'entità, gli altri ricevono anche
    # la sua forma (la Corea del Sud è anche parte della Corea intera)
    aggiunti = {r['nome']: r['qid'].split('|') for r in csv.DictReader(open(DATI / 'confini_nomi_aggiunti.csv', encoding='utf-8'))}
    vv = ' '.join('wd:' + q for q in sorted({q for qs in aggiunti.values() for q in qs}))
    info = {}
    for r in sparql(f"""SELECT ?i ?s ?it ?da ?a WHERE {{ VALUES ?i {{ {vv} }} ?i wikibase:sitelinks ?s .
                    OPTIONAL {{ ?i rdfs:label ?it FILTER(LANG(?it) = 'it') }} OPTIONAL {{ ?i wdt:P571 ?da }}
                    OPTIONAL {{ ?i wdt:P576 ?a }} }}""", f'allora_aggiunti_{zlib.crc32(vv.encode())}'):
        q = qid(r['i'])
        i0 = info.setdefault(q, [q, r.get('it'), int(r['s']), anno(r.get('da')), anno(r.get('a'))])
        if anno(r.get('da')) is not None:
            i0[3] = min(x for x in (i0[3], anno(r['da'])) if x is not None)
        if anno(r.get('a')) is not None:
            i0[4] = max(x for x in (i0[4], anno(r['a'])) if x is not None)
    for x in nomi:
        if x['nome'] in aggiunti and aggiunti[x['nome']][0] in info:
            x['entita'] = [info[aggiunti[x['nome']][0]]]
            x['aggiunto'] = True
            x['anche'] = aggiunti[x['nome']][1:]
    # i paesi di oggi (la carta del 2010, nomi collegati a Wikidata): per ogni istantanea, quali stati di allora ne
    # coprono il territorio e per quale parte. Serve per i pezzi di cui la fonte dice solo il paese.
    ultimo = max(carte)
    oggi = {}
    for forma, prop in carte[ultimo]:
        x = nomi[indice_nomi[prop['NAME']]] if prop['NAME'] in indice_nomi else None
        if x and x.get('entita'):
            for q in [x['entita'][0][0]] + x.get('anche', []):
                oggi[q] = forma if q not in oggi else oggi[q].union(forma)
    aree = {q: round(shapely.make_valid(forma).area, 3) for q, forma in oggi.items()}  # gradi quadrati: solo per confrontare
    territori = {}
    for q, forma in oggi.items():
        forma = shapely.make_valid(forma)
        for a, geo in carte.items():
            if a < -3000:
                continue
            albero = shapely.STRtree([x for x, _ in geo])
            quote = {}
            for k in albero.query(forma, predicate='intersects'):
                try:
                    s = shapely.make_valid(geo[k][0]).intersection(forma).area / forma.area
                except Exception:
                    continue
                n = geo[k][1]['NAME']
                if s >= .02 and n in indice_nomi:
                    quote[indice_nomi[n]] = quote.get(indice_nomi[n], 0) + s
            if quote:
                territori.setdefault(q, {})[str(a)] = sorted(([i, round(s, 3)] for i, s in quote.items()), key=lambda x: -x[1])
    print(len(territori), 'paesi di oggi con gli stati che li coprivano', flush=True)
    # i nomi degli stati (italiano, se no inglese): quelli di P17 e quelli dei confini collegati
    stati = sorted({s for v in p17.values() for s, _, _ in v} | {e[0] for x in nomi for e in x.get('entita', [])})
    etichette_stati = {}
    for i in range(0, len(stati), 300):
        vv = ' '.join('wd:' + q for q in stati[i:i + 300])
        for r in sparql(f"""SELECT ?i ?l (LANG(?l) AS ?g) WHERE {{ VALUES ?i {{ {vv} }} ?i rdfs:label ?l
                        FILTER(LANG(?l) IN ('it', 'en')) }}""", f'allora_stati_{zlib.crc32(vv.encode())}'):
            q = qid(r['i'])
            if r['g'] == 'it' or q not in etichette_stati:
                etichette_stati[q] = r['l']
    out = {'fonte': {'wikidata': 'Wikidata (CC0): P17 con P580/P582',
                     'confini': f'historical-basemaps (GPL-3.0), {CONFINI_GIT}, commit {commit}'},
           'regole': allora.__doc__, 'p17': p17, 'nomi': nomi, 'stati': etichette_stati, 'territori': territori, 'aree': aree,
           'confini': {str(a): d for a, d in istantanee.items()}}
    json.dump(out, gzip.open(DATI / 'luoghi_allora.json.gz', 'wt', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f"{len(p17)} luoghi con stati datati su Wikidata; {len(nomi)} nomi di confini, "
          f"{sum(1 for x in nomi if x.get('entita'))} collegati a Wikidata; {len(istantanee)} istantanee")


SITO_ARCHEOLOGICO = 'Q839954'  # Wikidata «sito archeologico»
ANNO_ABITATO = 1900


def luoghi_abitati(siti):
    """Un luogo che Wikidata chiama sito archeologico non è trattato come uno scavo se Wikidata gli dà una popolazione
    (P1082) contata dal 1900 in poi (qualificatore P585): è una città o un villaggio abitato, che contiene anche dei
    resti antichi (Atene, Il Cairo, Damasco, Colonia, Messina).

    Una popolazione senza data non basta: il luogo resta un sito, perché la base non sa se quel numero è di oggi o
    dell'antichità (Cahokia ha 20.000 abitanti, nel 1100). Restituisce (siti, {qid: anno del conteggio più recente})."""
    if not siti:
        return [], {}
    anni = {}
    for i in range(0, len(siti), 200):
        parte = siti[i:i + 200]
        for r in sparql(f"SELECT ?i (MAX(YEAR(?t)) AS ?anno) WHERE {{ VALUES ?i {{ {' '.join('wd:' + q for q in parte)} }} "
                        "?i p:P1082 ?st . ?st pq:P585 ?t } GROUP BY ?i",
                        f'abitati_{len(parte)}_{zlib.crc32(" ".join(parte).encode())}'):
            if r.get('anno') and int(r['anno']) >= ANNO_ABITATO:
                anni[qid(r['i'])] = int(r['anno'])
    return [q for q in siti if q not in anni], dict(sorted(anni.items()))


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
    radici[SITO_ARCHEOLOGICO] = 'sito'  # non è un livello di precisione: dice che il luogo è un sito archeologico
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
    siti = sorted(q for q, liv in trovate.items() if 'sito' in liv)
    siti, vivi = luoghi_abitati(siti)
    out = {q: min(liv - {'sito'}, key=ordine.index) for q, liv in sorted(trovate.items()) if liv - {'sito'}}
    print(len(siti), 'siti archeologici;', len(vivi), 'luoghi abitati oggi tolti dai siti')
    json.dump({'fonte': 'Wikidata (CC0): P31/P279* verso le classi radice', 'radici': dict(NATURA), 'precisione': out,
               'siti_archeologici': siti, 'regola_abitati': luoghi_abitati.__doc__.split('\n\n')[0], 'abitati': vivi},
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


AAT_ITALIANO = '300388474'  # la lingua italiana in Getty AAT: le schede la indicano con questo identificativo
# (fino al 7/12/2026 l'etichetta era «it», dall'8/12 è «Italian»: l'identificativo non cambia)


def aat_italiano():
    """Il nome italiano di Getty AAT per i concetti che su Wikidata non hanno l'etichetta italiana. Si leggono le
    schede Linked Art di data.getty.edu (licenza ODC-By, come il resto di AAT), una per concetto, per i soli concetti
    che la base usa (out/armoni.sqlite). Uscita: armoni/dati/concetti_aat_it.json, {qid: nome italiano}; i concetti
    senza un nome italiano in AAT sono elencati a parte: la pagina li scrive come termini stranieri."""
    import sqlite3
    import urllib.request
    from .vocabolari import vocabolario
    voci = vocabolario('concetto')[0]
    db = sqlite3.connect(RADICE / 'out/armoni.sqlite')
    usati = {i.split(':', 1)[1] for (i,) in db.execute("select id from entita where tipo in ('tipo', 'materiale')")}
    # vocabolario() aggiunge già i nomi presi da AAT al giro precedente: anche quelli si richiedono, altrimenti un
    # secondo giro li trova «con l'etichetta italiana» e li cancella dal file (successo il 7/12/2026)
    cerca = sorted(q for q in usati if q in voci and voci[q].get('aat')
                   and (not voci[q].get('nomi', {}).get('it') or voci[q].get('nome_it_da') == 'Getty AAT'))

    def uno(q):
        try:
            r = urllib.request.Request(f'https://data.getty.edu/vocab/aat/{voci[q]["aat"]}', headers={'Accept': 'application/ld+json'})
            d = json.load(urllib.request.urlopen(r, timeout=60))
        except Exception as e:  # noqa: BLE001
            return q, None, str(e)[:80]
        nomi = [n for n in d.get('identified_by', []) if n.get('type') == 'Name'
                and any(l.get('id', '').endswith('/aat/' + AAT_ITALIANO) for l in n.get('language', []))]
        pref = [n for n in nomi if any(c.get('_label') in ('preferred term', 'Descriptor') for c in n.get('classified_as', []))]
        return q, (pref or nomi or [{}])[0].get('content'), None
    with ThreadPoolExecutor(4) as ex:
        esiti = list(ex.map(uno, cerca))
    out = {q: n for q, n, _ in esiti if n}
    prima = json.load(open(DATI / 'concetti_aat_it.json', encoding='utf-8')).get('nomi', {}) \
        if (DATI / 'concetti_aat_it.json').exists() else {}
    persi = sorted(set(prima) - set(out))
    if persi:  # un nome di AAT non sparisce da un giorno all'altro: è cambiato il formato delle schede, o la lettura
        raise SystemExit(f'aat_italiano: {len(persi)} nomi italiani di prima non si trovano più ({persi[:3]}); '
                         'file non riscritto. Controllare una scheda di data.getty.edu')
    json.dump({'fonte': 'Getty AAT (ODC-By), schede Linked Art di data.getty.edu', 'nomi': out,
               'senza_nome_italiano': sorted(q for q, n, e in esiti if not n and not e),
               'senza_risposta': sorted(q for q, n, e in esiti if e)},
              open(DATI / 'concetti_aat_it.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'{len(cerca)} concetti senza etichetta italiana su Wikidata; nome italiano in AAT: {len(out)}; '
          f'senza risposta: {sum(1 for *_, e in esiti if e)}')


if __name__ == '__main__':
    for cosa in sys.argv[1:] or ['concetti', 'luoghi', 'date_stati', 'gerarchia', 'ambigui', 'sedi', 'precisione', 'allora']:
        {'concetti': concetti, 'luoghi': luoghi, 'date_stati': date_stati, 'gerarchia': gerarchia, 'sedi': sedi,
         'precisione': precisione, 'ambigui': ambigui, 'allora': allora, 'aat_italiano': aat_italiano}[cosa]()
