"""L'indice statico del costruttore della domanda: dalla base (out/armoni.sqlite) a un file che la pagina legge.

Niente AI nella versione pubblicata (decisione del 2 dicembre 2026): tutto ciò che la pagina mostra viene dalla base o
da regole scritte qui, calcolate in anticipo.

Contiene:
- i pezzi, ciascuno con date, luoghi, periodi, materiali, tecniche, custode, fonte, e se data e luogo sono dichiarati
  dalla fonte o dedotti da ArMoni;
- i concetti presenti nei dati, con le etichette in tutte le lingue dei vocabolari (si cerca in qualunque lingua);
- i tipi di domanda (armoni/domande/*.toml);
- la bussola: punti di partenza e concetti vicini, con la regola che li ha prodotti.

Uso: python3 -m armoni.indice → atlante/web/domanda/indice.json
"""
import json, math, sqlite3, tomllib
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from . import ATLANTE, RADICE
from . import luoghi as L
from . import periodi as PER
from . import vocabolari as V

DB = RADICE / 'out/armoni.sqlite'
USCITA = ATLANTE / 'web/domanda/indice.json'
DOMANDE = Path(__file__).parent / 'domande'
PRECISA = 60      # anni: una datazione più larga non entra nei confronti per quarto di secolo
QUARTO = 25
LINGUE = ('it', 'en', 'fr', 'de', 'es', 'ja', 'zh', 'ko', 'nl', 'pt')
DICH = {'dichiarato', 'documentato'}


def etichette(tipo, q, nome_base=None):
    """Le etichette di un concetto in tutte le lingue, per la ricerca; la prima è il nome da mostrare."""
    try:
        return _etichette(tipo, q)
    except KeyError:  # un concetto che il vocabolario non conosce (un luogo dei vecchi gazzettieri): il nome della base
        return [nome_base or q]


def _etichette(tipo, q):
    if tipo == 'luogo':
        base = q.split(':')[-1]
        e = V.vocabolario('luogo')[0].get(base, {}).get('etichette', {})
        nome = L.etichetta(q)
    elif tipo == 'periodo':
        e = PER.vocabolario()[0][q[8:]]['etichette']
        nome = PER.etichetta(q[8:])
    else:
        voce = V.vocabolario('concetto')[0][q.split(':', 1)[1]]
        e = voce['etichette']
        nome = V.etichetta('concetto', q.split(':', 1)[1], ('it', 'en'))
    tutte = [nome] + [t for l in LINGUE for t in e.get(l, [])[:4]]
    return list(dict.fromkeys(t for t in tutte if t))


def costruisci():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    ent = {r['id']: r for r in db.execute('select * from entita')}
    pz = defaultdict(lambda: {'l': [], 'p': [], 'm': [], 't': [], 'mer': []})
    for a in db.execute("select * from asserzioni where soggetto like 'oggetto:%'"):
        p = pz[a['soggetto']]
        r, o, g = a['relazione'], a['oggetto'], a['grado'] in DICH
        p['fonte'] = a['fonte'] if r != 'membro_di' else p.get('fonte', a['fonte'])
        if r == 'membro_di':
            p.setdefault('fili', []).append(o[5:])
        elif r == 'produzione.data':
            a0, b0 = (int(x) for x in a['valore'].split('/'))
            p['d'] = [a0, b0, 1 if g else 0]
        elif r == 'produzione.luogo':
            p['l'].append(o)
            p['lg'] = max(p.get('lg', 0), 1 if g else 0)
        elif r == 'produzione.periodo' and o:
            p['p'].append(o)
        elif r == 'materiale':
            p['m'].append(o)
        elif r in ('produzione.tecnica', 'classificato_come') and o:
            p['t'].append(o)
        elif r == 'custode':
            p['c'] = o
        elif r == 'mercato_destinazione':
            p['mer'].append(o)
    fonti = sorted({p['fonte'] for p in pz.values()})
    custodi = sorted({p['c'] for p in pz.values() if p.get('c')})
    conta = Counter(x for p in pz.values() for k in ('l', 'p', 'm', 't', 'mer') for x in set(p[k]))
    concetti = {}
    for c, n in conta.items():
        tipo = c.split(':', 1)[0]
        tipo_c = genere(c)
        if c not in ent:
            continue
        voce = {'k': tipo_c, 'n': n, 'e': etichette(tipo, c[len(tipo) + 1:] if tipo == 'luogo' else c, ent[c]['nome'] if c in ent else None)}
        dati = json.loads(ent[c]['dati'] or '{}')
        for k in ('lat', 'lon', 'aat', 'inizio', 'fine'):
            if dati.get(k) is not None:
                voce[k] = dati[k]
        if ent[c]['qid']:
            voce['q'] = ent[c]['qid']
        concetti[c] = voce
    pezzi = []
    for s, p in pz.items():
        e = ent[s]
        dati = json.loads(e['dati'] or '{}')
        pezzi.append([s[8:], e['nome'], fonti.index(p['fonte']), p.get('d'), sorted(set(p['l'])), p.get('lg', 0),
                      sorted(set(p['p'])), sorted(set(p['m'])), sorted(set(p['t'])),
                      custodi.index(p['c']) if p.get('c') else None, dati.get('url'), sorted(set(p['mer'])), p.get('fili', [])])
    return {'pezzi': pezzi, 'fonti': fonti, 'custodi': [ent[c]['nome'] for c in custodi], 'concetti': concetti}


def genere(c):
    """Il genere di un tema: per i concetti Getty AAT lo dice il loro ambito (una tecnica, o un tipo d'opera)."""
    tipo, q = c.split(':', 1)
    if tipo != 'tipo':
        return tipo
    amb = V.vocabolario('concetto')[0].get(q, {}).get('ambiti', [])
    return 'tecnica' if 'tecnica' in amb or 'oggetto' not in amb else 'tipo'


def preciso(d):
    return d and d[1] - d[0] <= PRECISA


def bussola(ind):
    """Punti di partenza e concetti vicini, con regole dichiarate."""
    con = ind['concetti']
    nome = lambda c: con[c]['e'][0]
    partenze = []
    # 1. confronti ricchi: per i materiali più presenti, le coppie di luoghi con molti pezzi datati con precisione in
    #    quarti di secolo comuni
    per_mat = defaultdict(lambda: defaultdict(Counter))
    for p in ind['pezzi']:
        if not preciso(p[3]):
            continue
        q = (p[3][0] + p[3][1]) // 2 // QUARTO * QUARTO
        for m in p[7]:
            for l in p[4]:
                per_mat[m][l][q] += 1
    # due luoghi che compaiono insieme negli stessi pezzi più di una volta su tre sono uno dentro l'altro
    # («China, Jingdezhen»): non si propongono come confronto
    insieme_l, conta_l = Counter(), Counter()
    for p in ind['pezzi']:
        for l in p[4]:
            conta_l[l] += 1
        for a, b in combinations(sorted(p[4]), 2):
            insieme_l[a, b] += 1
    annidati = lambda a, b: insieme_l[tuple(sorted((a, b)))] > 0.3 * min(conta_l[a], conta_l[b])
    cand = []
    for m, perl in per_mat.items():
        grandi = sorted(perl, key=lambda l: -sum(perl[l].values()))[:6]
        for a, b in combinations(grandi, 2):
            if annidati(a, b):
                continue
            comuni = [q for q in perl[a] if perl[a][q] >= 5 and perl[b][q] >= 5]
            if len(comuni) >= 2:
                punti = min(sum(perl[a][q] for q in comuni), sum(perl[b][q] for q in comuni))
                cand.append((punti, m, a, b, min(comuni), max(comuni) + QUARTO - 1))
    for punti, m, a, b, da, fino in sorted(cand, reverse=True)[:6]:
        partenze.append({'tipo': 'confronta_nel_tempo', 'valori': {'che_cosa': m, 'dove_a': a, 'dove_b': b, 'da': da, 'a': fino},
                         'regola': f'{punti} pezzi datati con precisione in ciascun luogo, in almeno due quarti di secolo comuni'})
    # 2. periodi dichiarati da più fonti: dove confrontare come le fonti datano lo stesso periodo
    per_per = defaultdict(Counter)
    for p in ind['pezzi']:
        for c in p[6]:
            per_per[c][p[2]] += 1
    multi = sorted(((sum(1 for n in v.values() if n >= 10), sum(v.values()), c) for c, v in per_per.items()), reverse=True)
    for nf, tot, c in multi[:4]:
        if nf >= 2:
            partenze.append({'tipo': 'chi_lo_dichiara', 'valori': {'quando': c},
                             'regola': f'{nf} fonti dichiarano questo periodo per almeno 10 pezzi ciascuna ({tot} pezzi)'})
    # 3. silenzi: i materiali più presenti con la quota più alta di pezzi senza date precise
    tot, vaghi = Counter(), Counter()
    for p in ind['pezzi']:
        for m in p[7]:
            tot[m] += 1
            vaghi[m] += not preciso(p[3])
    sil = sorted(((vaghi[m] / tot[m], m) for m in tot if tot[m] >= 300), reverse=True)[:3]
    for quota, m in sil:
        partenze.append({'tipo': 'dove_tacciono', 'valori': {'che_cosa': m},
                         'regola': f'{round(100 * quota)}% dei pezzi senza una data precisa (entro {PRECISA} anni)'})
    # 4. dispersione: luoghi i cui pezzi sono conservati da molte istituzioni
    disp = defaultdict(set)
    for p in ind['pezzi']:
        for l in p[4]:
            if p[9] is not None:
                disp[l].add(p[9])
    for n, l in sorted(((len(v), l) for l, v in disp.items()), reverse=True)[:3]:
        partenze.append({'tipo': 'dove_si_trova', 'valori': {'dove': l}, 'regola': f'pezzi conservati da {n} istituzioni'})
    for x in partenze:
        x['nomi'] = {k: nome(v) for k, v in x['valori'].items() if isinstance(v, str)}
    # concetti vicini: quelli che compaiono negli stessi pezzi più di quanto il caso farebbe pensare
    n_tot = len(ind['pezzi'])
    insieme = Counter()
    for p in ind['pezzi']:
        cs = set(p[4]) | set(p[6]) | set(p[7]) | set(p[8])
        for a, b in combinations(sorted(cs), 2):
            insieme[a, b] += 1
    vicini = defaultdict(list)
    for (a, b), n in insieme.items():
        if n < 5:
            continue
        forza = n / math.sqrt(con[a]['n'] * con[b]['n'])
        vicini[a].append((forza, b, n))
        vicini[b].append((forza, a, n))
    vic = {c: [[b, n] for f, b, n in sorted(v, reverse=True)[:6]] for c, v in vicini.items() if con[c]['n'] >= 10}
    return {'partenze': partenze, 'vicini': vic,
            'regole': {'partenze': 'calcolate dai dati con le regole scritte in armoni/indice.py, una per tipo di domanda',
                       'vicini': 'concetti presenti negli stessi pezzi (almeno 5), ordinati per co-presenza rispetto alla frequenza di ciascuno'}}


GENITORI = Path(__file__).parent / 'dati/concetti_genitori.json'
CARTELLA = ATLANTE / 'web/domanda'
PER_PACCHETTO = 8  # temi per file: i temi sono ordinati per grandezza e distribuiti a rotazione, un tema grande per pacchetto


def genitori(c, voci_c, gen):
    """I temi che contengono c: per i concetti AAT i genitori su Wikidata; per un luogo il territorio del suo paese."""
    tipo, q = c.split(':', 1)
    if tipo in ('materiale', 'tipo'):
        out = []
        for p in gen.get(q, []):
            amb = voci_c.get(p, {}).get('ambiti', [])
            if p in GENERICI or not amb:
                continue
            out.append(('materiale:' if 'materiale' in amb else 'tipo:') + p)
        return out
    if tipo == 'luogo' and not q.startswith('territorio:'):
        paese = V.vocabolario('luogo')[0].get(q, {}).get('paese')
        if paese and paese != q:
            t, _ = L.come_luogo(paese, None, None)
            if t and t != q:
                return ['luogo:' + t]
    return []


RADICI = {q for qs in __import__('armoni.scarica_vocabolari', fromlist=['x']).AMBITI.values() for q in qs}
# temi troppo larghi per orientare: le radici degli ambiti, ciò che sta sopra di loro su Wikidata («opera», «opera
# d'arte», «entità artificiale») e «oggetto fisico artificiale», che è la stessa radice ristretta agli oggetti materiali
GENERICI = RADICI | {p for r in RADICI for p in __import__('armoni.asserzioni', fromlist=['x']).antenati(r)} | {'Q8205328'}


def scrivi():
    """Un catalogo piccolo per cercare e orientarsi, e un file per tema: la pagina scarica solo ciò che serve."""
    import shutil
    ind = costruisci()
    ind['tipi'] = [tomllib.load(open(f, 'rb')) for f in sorted(DOMANDE.glob('*.toml'))]
    ind['bussola'] = bussola(ind)
    voci_c = V.vocabolario('concetto')[0]
    gen = json.load(open(GENITORI, encoding='utf-8'))['genitori']
    con = dict(ind['concetti'])
    # la scala: si risale dai concetti presenti ai loro antenati, anche se nessun pezzo li nomina direttamente
    su, coda = {}, list(con)
    while coda:
        c = coda.pop()
        if c in su:
            continue
        su[c] = [p for p in genitori(c, voci_c, gen) if p != c]
        for p in su[c]:
            if p not in con:
                tipo = p.split(':', 1)[0]
                con[p] = {'k': genere(p), 'n': 0,
                          'e': etichette(tipo, p[len(tipo) + 1:] if tipo == 'luogo' else p)}
                if tipo in ('materiale', 'tipo'):
                    con[p]['aat'] = voci_c[p.split(':')[1]]['aat']
                coda.append(p)
    # i pezzi di un tema: quelli del concetto e di tutto ciò che contiene
    figli = defaultdict(set)
    for c, ps in su.items():
        for p in ps:
            figli[p].add(c)
    def discendenti(c, visti=None):
        visti = visti if visti is not None else set()
        for f in figli[c]:
            if f not in visti:
                visti.add(f)
                discendenti(f, visti)
        return visti
    ids = sorted(con, key=lambda c: (-con[c]['n'], c))
    per_tema = defaultdict(list)
    for j, p in enumerate(ind['pezzi']):
        for c in set(p[4]) | set(p[6]) | set(p[7]) | set(p[8]):
            per_tema[c].append(j)
    # prima si scelgono i temi che hanno pezzi, poi si numerano: la pagina usa la posizione nel catalogo
    pezzi_di = {c: sorted(set(per_tema.get(c, [])).union(*(per_tema.get(d, []) for d in discendenti(c)))) for c in ids}
    ids = [c for c in ids if pezzi_di[c]]
    num = {c: i for i, c in enumerate(ids)}
    for d in ('temi', 'prove'):
        shutil.rmtree(CARTELLA / d, ignore_errors=True)
        (CARTELLA / d).mkdir(parents=True)
    n_pac = max(1, math.ceil(len(ids) / PER_PACCHETTO))
    temi_pac, prove_pac, catalogo = defaultdict(dict), defaultdict(dict), []
    for c in ids:
        js, k = pezzi_di[c], num[c]
        righe = []
        for j in js:
            p = ind['pezzi'][j]
            d = p[3] or [None, None, 0]
            righe.append([p[2], d[0], d[1], d[2], [num[x] for x in p[4] if x in num], p[5], [num[x] for x in p[6] if x in num],
                          [num[x] for x in p[7] + p[8] if x in num], p[9], len(p[11])])
        temi_pac[k % n_pac][k] = righe
        prove_pac[k % n_pac][k] = [[ind['pezzi'][j][1], ind['pezzi'][j][10]] for j in js]
        v = con[c]
        voce = {'id': c, 'k': v['k'], 'e': v['e'], 'n': len(js), 'f': k % n_pac,
                'su': [num[p] for p in su.get(c, []) if p in num],
                'giu': sorted((num[f] for f in figli[c] if f in num), key=lambda i: -len(pezzi_di[ids[i]]))}
        for kk in ('lat', 'lon', 'aat', 'q', 'inizio', 'fine'):
            if kk in v:
                voce[kk] = v[kk]
        catalogo.append(voce)
    for pac in range(n_pac):
        json.dump(temi_pac[pac], open(CARTELLA / f'temi/{pac}.json', 'w', encoding='utf-8'), separators=(',', ':'))
        json.dump(prove_pac[pac], open(CARTELLA / f'prove/{pac}.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    vic = {num[c]: [[num[b], n] for b, n in l if b in num] for c, l in ind['bussola']['vicini'].items() if c in num}
    partenze = []
    for x in ind['bussola']['partenze']:
        x = dict(x, valori={k: (num[v] if isinstance(v, str) else v) for k, v in x['valori'].items()})
        partenze.append(x)
    json.dump({'concetti': catalogo, 'fonti': ind['fonti'], 'custodi': ind['custodi'], 'tipi': ind['tipi'],
               'partenze': partenze, 'vicini': vic, 'regole': ind['bussola']['regole'],
               'parametri': {'precisa': PRECISA, 'quarto': QUARTO}},
              open(CARTELLA / 'catalogo.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    (CARTELLA / 'indice.json').unlink(missing_ok=True)
    temi = list((CARTELLA / 'temi').glob('*.json'))
    print(f'{len(catalogo)} temi ({len(catalogo) - len(ind["concetti"])} aggiunti dalla scala); catalogo '
          f'{(CARTELLA / "catalogo.json").stat().st_size // 1024} KB; file di tema: il più grande '
          f'{max(f.stat().st_size for f in temi) // 1024} KB ({len(temi)} pacchetti)')


if __name__ == '__main__':
    scrivi()
