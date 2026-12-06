"""Le immagini dei pezzi: dove stanno nella fonte, con quale licenza, e le miniature che ArMoni ospita.

Decisione di Daniele del 4 dicembre 2026, con una regola che vale per tutto il lavoro: niente squilibri. Le immagini si
mostrano solo se coprono le regioni del mondo in modo simile (la guardia sta nell'Atlante); se si concentrano nelle
solite aree, meglio non metterle.

Due passi:

1. `python3 -m armoni.immagini indirizzi` chiede alle API che non mettono l'indirizzo nei dati scaricati (Met, Art
   Institute) l'indirizzo dell'immagine di ogni pezzo dei fili, e lo tiene in `atlante/data/raw/immagini/` (dati grezzi:
   fuori dal repository, si rigenerano). Cleveland e ColBase l'indirizzo lo danno già nei dati; i lettori lo leggono lì.
2. `miniature(pezzi, cartella)` scarica le immagini e le riduce a 240 px sul lato lungo (WebP). Lo chiama
   `armoni/pubblica.py` nella cartella del sito: le miniature non entrano nel ramo main, e nessuna pagina chiede
   immagini ai server dei musei.

Le condizioni di ogni fonte, verificate sulla loro documentazione il 4 dicembre 2026:
- Met: `primaryImageSmall` e `isPublicDomain` dall'API degli oggetti (metmuseum.github.io); si chiede di non superare
  80 richieste al secondo. Immagine CC0 solo se `isPublicDomain`.
- Cleveland: `images.web.url` nell'API, `image_web` nel CSV; `share_license_status` vale «CC0», «Copyrighted» o
  «Other», e solo «CC0» dà immagini CC0 (openaccess-api.clevelandart.org).
- Art Institute: `image_id` e la base `config.iiif_url`; misure consigliate 200, 400, 600, 843 px di larghezza; una
  richiesta al secondo, un'immagine per volta; usare solo immagini di opere `is_public_domain` (api.artic.edu/docs).
- ColBase: `contentsUrl` e `contentsRightsType` («ccby») nei dati di Japan Search; citazione «出典: ColBase».
- eMuseum: la licenza KOGL della scheda (solo tipo 1); l'indirizzo dell'immagine nella pagina è un codice che cambia a
  ogni richiesta e, da qui, il server risponde con un errore (verificato il 4 dicembre 2026 anche con un browser vero).
"""
import hashlib, io, json, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

from . import ATLANTE

CARTELLA = ATLANTE / 'data/raw/immagini'
LATO = 240
UA = 'Mozilla/5.0 (compatible; armoni/0.1; +https://danielemiradoli.github.io/armoni/)'

LICENZE = {
    'met': 'CC0 (Metropolitan Museum of Art, Open Access)',
    'cma': 'CC0 (Cleveland Museum of Art, Open Access)',
    'aic': 'CC0 (Art Institute of Chicago, pubblico dominio)',
    'colbase': 'CC BY, condizioni ColBase — 出典: ColBase',
}


def _get(url, tentativi=3):
    for i in range(tentativi):
        try:
            url = urllib.parse.quote(url, safe=':/?&=%,!~+@#;')  # indirizzi con lettere non ASCII («–» nel Met)
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if getattr(e, 'code', None) == 404 or i == tentativi - 1:
                raise
            time.sleep(2 * (i + 1))


def _cache(fonte):
    f = CARTELLA / f'{fonte}.jsonl'
    if not f.exists():
        return {}
    return {d['id']: d for d in map(json.loads, open(f, encoding='utf-8'))}


_CACHE = {}


def dalla_cache(fonte, ident):
    """L'indirizzo dell'immagine chiesto all'API (passo 1), o None se non è stato chiesto."""
    if fonte not in _CACHE:
        _CACHE[fonte] = _cache(fonte)
    return _CACHE[fonte].get(str(ident))


def da_api(fonte, ident, pubblico_dominio):
    """I campi dell'immagine per i lettori delle fonti che danno l'indirizzo solo con l'API (Met, Art Institute)."""
    if not pubblico_dominio:
        return dict(immagine='', immagine_licenza='', immagine_motivo='immagine non di pubblico dominio')
    c = dalla_cache(fonte, ident)
    if c is None:
        return dict(immagine='', immagine_licenza='', immagine_motivo='indirizzo dell\'immagine non ancora chiesto alla fonte')
    if c.get('pubblico_dominio') is False:  # l'API può essere più aggiornata del file scaricato
        return dict(immagine='', immagine_licenza='', immagine_motivo='immagine non di pubblico dominio')
    if not c.get('immagine'):
        return dict(immagine='', immagine_licenza='', immagine_motivo='la fonte non ha una fotografia' if not c.get('errore')
                    else 'la fonte non ha risposto')
    return dict(immagine=c['immagine'], immagine_licenza=LICENZE[fonte], immagine_motivo='')


def _scrivi(fonte, righe):
    CARTELLA.mkdir(parents=True, exist_ok=True)
    with open(CARTELLA / f'{fonte}.jsonl', 'a', encoding='utf-8') as f:
        for r in righe:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def met(ids):
    """Una richiesta per pezzo all'API del Met, in parallelo ma ben sotto le 80 al secondo."""
    gia = _cache('met')
    mancano = [i for i in ids if str(i) not in gia]

    def uno(i):
        try:
            d = json.loads(_get(f'https://collectionapi.metmuseum.org/public/collection/v1/objects/{i}'))
            return {'id': str(i), 'immagine': d.get('primaryImageSmall') or '', 'pubblico_dominio': bool(d.get('isPublicDomain'))}
        except Exception as e:  # noqa: BLE001
            return {'id': str(i), 'immagine': '', 'pubblico_dominio': None, 'errore': str(e)[:120]}
    t = time.time()
    with ThreadPoolExecutor(8) as ex:
        righe = list(ex.map(uno, mancano))
    _scrivi('met', righe)
    print(f'met: {len(righe)} richieste in {time.time() - t:.0f} s; con immagine {sum(1 for r in righe if r["immagine"])}')


def aic(ids):
    """L'Art Institute accetta più identificativi per richiesta (`ids`): 100 per volta, una richiesta al secondo."""
    gia = _cache('aic')
    mancano = [i for i in ids if str(i) not in gia]
    righe = []
    for k in range(0, len(mancano), 100):
        parte = mancano[k:k + 100]
        d = json.loads(_get('https://api.artic.edu/api/v1/artworks?limit=100&fields=id,image_id,is_public_domain&ids=' + ','.join(map(str, parte))))
        base = d['config']['iiif_url']
        visti = {str(x['id']): x for x in d['data']}
        for i in parte:
            x = visti.get(str(i), {})
            righe.append({'id': str(i), 'immagine': f'{base}/{x["image_id"]}/full/400,/0/default.jpg' if x.get('image_id') else '',
                          'pubblico_dominio': x.get('is_public_domain')})
        time.sleep(1)
    _scrivi('aic', righe)
    print(f'aic: {len(righe)} pezzi; con immagine {sum(1 for r in righe if r["immagine"])}')


def colbase(voci):
    """ColBase: per circa metà delle schede l'indirizzo che Japan Search dà (`contentsUrl`) risponde 404 (misurato il
    4 dicembre 2026: 616 su 1.338). La pagina pubblica della scheda mostra la stessa fotografia, con lo stesso nome di
    file, da un altro indirizzo. Si apre la pagina con un browser senza schermo, come farebbe una persona, una alla volta
    con un secondo di pausa, e si tiene l'indirizzo dell'immagine che ha lo stesso nome di file. voci: [(id, contentsUrl,
    linkUrl)]."""
    from playwright.sync_api import sync_playwright
    gia = _cache('colbase')
    mancano = [v for v in voci if v[0] not in gia]
    righe, t = [], time.time()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for i, url, pagina in mancano:
            nome = url.rsplit('/', 1)[-1]
            visti = []
            pg = b.new_page()
            pg.on('response', lambda r, visti=visti: r.status == 200 and r.url.endswith('/' + nome) and visti.append(r.url))
            try:
                pg.goto(pagina, timeout=60000)
                pg.wait_for_timeout(2500)
            except Exception:  # noqa: BLE001
                pass
            pg.close()
            righe.append({'id': i, 'immagine': visti[0] if visti else '', 'da': 'pagina della scheda'})
            time.sleep(1)
    _scrivi('colbase', righe)
    print(f'colbase: {len(righe)} pagine in {time.time() - t:.0f} s; immagine trovata {sum(1 for r in righe if r["immagine"])}')


def colbase_rotti():
    """Le schede ColBase il cui `contentsUrl` non risponde: una richiesta HEAD per scheda, sei per volta."""
    from . import GREZZI
    voci = [(x['common']['id'], x['common']['contentsUrl'][0], x['common']['linkUrl'])
            for x in json.load(open(GREZZI / 'colbase.json', encoding='utf-8')) if x['common'].get('contentsUrl')]

    def stato(v):
        try:
            return urllib.request.urlopen(urllib.request.Request(v[1], method='HEAD', headers={'User-Agent': UA}), timeout=30).status
        except Exception as e:  # noqa: BLE001
            return getattr(e, 'code', 'errore')
    with ThreadPoolExecutor(6) as ex:
        stati = list(ex.map(stato, voci))
    return [v for v, s in zip(voci, stati) if s != 200]


def indirizzi(fili=('blu', 'lacca')):
    from . import filo as F
    sys.path.insert(0, str(ATLANTE / 'src'))  # il motore del filo legge il tipo da atlante/src/tipi.py
    ids = {'met': set(), 'aic': set()}
    for n in fili:
        for o in F.costruisci(n)['opere']:
            fonte, _, i = o['id'].partition(':')
            if fonte in ids:
                ids[fonte].add(i)
    met(sorted(ids['met'], key=int))
    aic(sorted(ids['aic'], key=int))
    colbase(colbase_rotti())


def nome_file(ident):
    return ident.replace(':', '_').replace('/', '_') + '.webp'


def miniatura(url, cache=CARTELLA / 'miniature'):
    """(byte WebP, secondi) della miniatura di un'immagine; la copia locale si riusa finché l'indirizzo non cambia."""
    from PIL import Image
    cache.mkdir(parents=True, exist_ok=True)
    f = cache / (hashlib.sha1(url.encode()).hexdigest() + '.webp')
    if f.exists():
        return f.read_bytes(), 0.0
    t = time.time()
    im = Image.open(io.BytesIO(_get(url)))
    im = im.convert('RGB')
    im.thumbnail((LATO, LATO))
    b = io.BytesIO()
    im.save(b, 'WEBP', quality=72, method=6)
    f.write_bytes(b.getvalue())
    return b.getvalue(), time.time() - t


def miniature(pezzi, cartella):
    """Scarica e riduce le immagini dei pezzi [(id, url, fonte)] nella cartella del sito. L'Art Institute chiede
    un'immagine per volta: le sue si scaricano in fila, con un secondo di pausa; le altre quattro per volta.
    Restituisce {id: (byte, secondi) | errore}."""
    cartella.mkdir(parents=True, exist_ok=True)
    esito = {}

    def uno(p):
        i, url, _ = p
        try:
            b, s = miniatura(url)
            (cartella / nome_file(i)).write_bytes(b)
            return i, (len(b), s)
        except Exception as e:  # noqa: BLE001
            return i, str(e)[:120]
    fila = [p for p in pezzi if p[2] == 'aic']
    with ThreadPoolExecutor(4) as ex:
        esito.update(ex.map(uno, [p for p in pezzi if p[2] != 'aic']))
    for p in fila:
        i, r = uno(p)
        esito[i] = r
        if isinstance(r, tuple) and r[1]:
            time.sleep(1)
    return esito


if __name__ == '__main__':
    if sys.argv[1:2] == ['indirizzi']:
        indirizzi(tuple(sys.argv[2:]) or ('blu', 'lacca'))


# ---- l'equilibrio delle immagini, per il riepilogo della base ----

def _regione():
    """La macro-regione di un punto, con la stessa regola dell'Atlante (atlante/src/contesti.py, macroregioni: il paese
    di oggi, confini 2010, che contiene il punto), così il riepilogo e la guardia dell'Atlante contano allo stesso modo."""
    import contesti
    from shapely.geometry import shape
    from shapely.strtree import STRtree
    fs = json.load(open(ATLANTE / 'data/raw/confini/world_2010.geojson', encoding='utf-8'))['features']
    geo = [(shape(f['geometry']), (f['properties'] or {}).get('NAME')) for f in fs if f.get('geometry')]
    return contesti.macroregioni({2010: (STRtree([g for g, _ in geo]), geo)})


def ha_miniatura(url):
    return bool(url) and (CARTELLA / 'miniature' / (hashlib.sha1(url.encode()).hexdigest() + '.webp')).exists()


def equilibrio(db):
    """Righe di markdown: per ogni filo, pezzi con immagine nella fonte e con miniatura già fatta, per regione d'origine
    e per regione della sede di oggi."""
    from collections import Counter, defaultdict
    sys.path.insert(0, str(ATLANTE / 'src'))
    reg = _regione()
    coord = {}
    for i, d in db.execute("select id, dati from entita where tipo in ('luogo', 'gruppo')"):
        d = json.loads(d or '{}')
        if d.get('lat') is not None:
            coord[i] = (float(d['lon']), float(d['lat']))
        elif d.get('sede'):  # un'istituzione senza QID: la sede che la fonte dichiara (per eMuseum la Corea del Sud)
            coord[i] = d['sede']
    from . import luoghi as L
    sedi = L._sedi()
    from . import vocabolari as V
    voci = V.vocabolario('luogo')[0]
    regione_di = {}

    def regione(ident):
        if ident not in regione_di:
            q = ident.split(':')[-1]
            v = voci.get(q, {})
            c = coord.get(ident)
            if isinstance(c, str):
                q, c = c, None
            c = c or ((sedi[q]['lon'], sedi[q]['lat']) if q in sedi else None) or \
                ((v['lon'], v['lat']) if v.get('lat') is not None else None)
            regione_di[ident] = (reg(*c) if c else None) or 'non determinata'
        return regione_di[ident]
    origine, sede, img = {}, {}, {}
    for s, rel, o, v in db.execute("select soggetto, relazione, oggetto, valore from asserzioni where relazione in "
                                   "('produzione.luogo', 'custode', 'immagine')"):
        if rel == 'produzione.luogo' and s not in origine:
            origine[s] = regione(o)
        elif rel == 'custode':
            sede[s] = regione(o)
        elif rel == 'immagine':
            img[s] = v
    fili = defaultdict(set)
    for s, o in db.execute("select soggetto, oggetto from asserzioni where relazione = 'membro_di'"):
        fili[o.split(':', 1)[1]].add(s)
    righe = ['', '## Le immagini dei pezzi, per regione', '',
             'Per ogni filo: quanti pezzi hanno una fotografia con licenza libera nella fonte, e quanti hanno già la '
             'miniatura che ArMoni ospita. La regione d\'origine è quella del primo luogo di produzione; la sede è il '
             'museo che conserva il pezzo. Regola di Daniele (4 dicembre 2026): niente squilibri; la guardia sta '
             'nell\'Atlante (per ogni regione con almeno 100 pezzi, la quota con immagine non scende sotto i tre quarti '
             'della quota totale).', '']
    for f in sorted(fili):
        ps = fili[f]
        n_img = sum(1 for s in ps if s in img)
        n_min = sum(1 for s in ps if ha_miniatura(img.get(s)))
        righe += [f'### {f}: {len(ps)} pezzi, con immagine {n_img} ({round(100 * n_img / len(ps))}%), con miniatura {n_min} '
                  f'({round(100 * n_min / len(ps))}%)', '']
        for titolo, per in (('regione d\'origine', origine), ('sede di oggi', sede)):
            c = Counter(per.get(s, 'luogo non indicato') for s in ps)
            ci = Counter(per.get(s, 'luogo non indicato') for s in ps if s in img)
            cm = Counter(per.get(s, 'luogo non indicato') for s in ps if ha_miniatura(img.get(s)))
            righe += [f'| {titolo} | pezzi | con immagine | con miniatura |', '| --- | ---: | ---: | ---: |']
            righe += [f'| {r} | {n} | {ci[r]} ({round(100 * ci[r] / n)}%) | {cm[r]} ({round(100 * cm[r] / n)}%) |'
                      for r, n in c.most_common()]
            righe.append('')
    return righe


def pezzi_dei_fili(db):
    """[(id, indirizzo, fonte)] dei pezzi dei fili che hanno una fotografia con licenza libera nella base."""
    fili = {s for (s,) in db.execute("select distinct soggetto from asserzioni where relazione = 'membro_di'")}
    return sorted((s.split(':', 1)[1], v, f) for s, v, f in db.execute(
        "select soggetto, valore, fonte from asserzioni where relazione = 'immagine'") if s in fili)


def pubblica_miniature(db, cartella):
    """Le miniature dei pezzi dei fili nella cartella del sito, e il loro indice (immagini/indice.json):
    {id del pezzo: [file, licenza]}. Solo le miniature riuscite: un pezzo che non c'è non ha immagine."""
    lic = {s.split(':', 1)[1]: v for s, v in db.execute("select soggetto, valore from asserzioni where relazione = 'immagine.licenza'")}
    # la guardia dell'equilibrio (atlante/src/equilibrio_immagini.py) ha già tolto la licenza ai pezzi dei fili
    # squilibrati in opere.json: si fanno le miniature solo dei pezzi che la conservano
    sys.path.insert(0, str(ATLANTE / 'src'))
    import equilibrio_immagini
    ammessi = equilibrio_immagini.ids_con_immagine()
    tutti = pezzi_dei_fili(db)
    pezzi = [p for p in tutti if p[0] in ammessi]
    if len(pezzi) < len(tutti):
        print(f'miniature: {len(tutti) - len(pezzi)} pezzi con immagine nella fonte restano fuori '
              '(filo non in equilibrio, o pezzo che non sta nei file dei fili)')
    t = time.time()
    esito = miniature(pezzi, cartella)
    # ColBase: un indirizzo che rispondeva può smettere di rispondere; si legge la pagina della scheda e si riprova
    rotti = {i for i, r in esito.items() if not isinstance(r, tuple) and '404' in r and i.startswith('cobas-')}
    if rotti:
        from . import GREZZI
        pagine = {x['common']['id']: x['common'] for x in json.load(open(GREZZI / 'colbase.json', encoding='utf-8'))}
        colbase([(i, pagine[i]['contentsUrl'][0], pagine[i]['linkUrl']) for i in sorted(rotti) if i in pagine])
        _CACHE.pop('colbase', None)
        nuovi = [(i, (dalla_cache('colbase', i) or {}).get('immagine'), 'colbase') for i in sorted(rotti)]
        esito.update(miniature([p for p in nuovi if p[1]], cartella))
    ok = {i: [nome_file(i), lic.get(i, '')] for i, r in esito.items() if isinstance(r, tuple)}
    json.dump(ok, open(cartella / 'indice.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    peso = sum(r[0] for r in esito.values() if isinstance(r, tuple))
    print(f'miniature: {len(ok)} su {len(pezzi)} pezzi con immagine, {peso / 2**20:.1f} MB, {time.time() - t:.0f} s; '
          f'non riuscite {len(pezzi) - len(ok)}')
    return ok
