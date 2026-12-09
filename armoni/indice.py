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
import json, math, os, sqlite3, tomllib
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from . import ATLANTE, RADICE
from . import luoghi as L
from . import periodi as PER
from . import vocabolari as V
from . import m49 as M49
import sys
sys.path.insert(0, str(RADICE))
import comune  # noqa: E402

DB = RADICE / 'out/armoni.sqlite'
USCITA = ATLANTE / 'web/domanda/indice.json'
DOMANDE = Path(__file__).parent / 'domande'
# una datazione è precisa se l'incertezza è piccola per la sua epoca: la regola è in comune.py (data_precisa)
QUARTO = 25
LINGUE = ('it', 'en', 'fr', 'de', 'es', 'ja', 'zh', 'ko', 'nl', 'pt')
DICH = {'dichiarato', 'documentato'}


def etichette(tipo, q, nome_base=None):
    """Le etichette di un concetto in tutte le lingue, per la ricerca; la prima è il nome da mostrare."""
    try:
        return _etichette(tipo, q)
    except KeyError:  # un concetto che il vocabolario non conosce (un luogo dei vecchi gazzettieri): il nome della base
        return [nome_base or q]


def lingua_nome(c):
    """None se il nome che la pagina mostra è italiano; altrimenti la lingua del nome (per esempio 'en'): è il termine
    come lo scrivono le fonti e Wikidata, che la pagina mette in corsivo. I nomi dei luoghi non si segnano."""
    tipo, q = c.split(':', 1)
    try:
        if tipo == 'periodo':
            e, nome = PER.vocabolario()[0][q]['etichette'], PER.etichetta(q)
        elif tipo in ('materiale', 'tipo'):
            v = V.vocabolario('concetto')[0][q]
            if v.get('nomi', {}).get('it'):
                return None
            e, nome = v['etichette'], V.etichetta('concetto', q, ('it', 'en'))
        else:
            return None
    except KeyError:
        return None
    if nome in e.get('it', []):
        return None
    return next((l for l in ('en', 'ja', 'zh', 'ko', 'fr', 'de') if nome in e.get(l, [])), 'en')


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
        elif r == 'produzione.stato_allora':  # lo stato di allora, ricavato: si mostra nell'elenco dei pezzi
            p.setdefault('allora', []).append(ent[o]['nome'] if o in ent else a['valore'])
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
                      custodi.index(p['c']) if p.get('c') else None, dati.get('url'), sorted(set(p['mer'])), p.get('fili', []),
                      '; '.join(dict.fromkeys(p.get('allora', [])))])
    # le licenze dei dati di ogni fonte (quelle che la fonte dichiara; la parte «— fonte: …» è l'attribuzione, che la
    # pagina dà pezzo per pezzo con il nome dell'istituzione)
    licenze = defaultdict(Counter)
    for f, l, n in db.execute("select fonte, licenza, count(*) from asserzioni where grado = 'dichiarato' "
                              "and soggetto like 'oggetto:%' and relazione not like 'immagine%' group by 1, 2"):
        if f in fonti:
            # la licenza dei dati che la pagina mostra: i metadati («metadati CC0; immagine …» → CC0)
            licenze[f][l.split(' — ')[0].split(';')[0].replace('metadati ', '').split(' (')[0]] += n
    return {'pezzi': pezzi, 'fonti': fonti, 'custodi': [ent[c]['nome'] for c in custodi], 'concetti': concetti,
            'licenze': [[l for l, _ in licenze[f].most_common()] for f in fonti]}


def genere(c):
    """Il genere di un tema: per i concetti Getty AAT lo dice il loro ambito (una tecnica, o un tipo d'opera)."""
    tipo, q = c.split(':', 1)
    if tipo != 'tipo':
        return tipo
    amb = V.vocabolario('concetto')[0].get(q, {}).get('ambiti', [])
    return 'tecnica' if 'tecnica' in amb or 'oggetto' not in amb else 'tipo'


def preciso(d):
    return bool(d) and comune.data_precisa(d[0], d[1])


# --- criteri delle proposte «Da dove partire» (decisione di Daniele, 4 dicembre 2026) ---
#
# Le regole di prima premiavano solo i numeri, e i numeri piu' grandi stanno nelle
# collezioni americane ed europee, dove stanno anche i disegni e le stampe. La prima
# schermata dei Temi proponeva cosi' «Grafite: Stati Uniti e Francia a confronto»:
# ripeteva lo squilibrio che ArMoni esiste per mostrare.
#
# I criteri, tutti verificati da un test:
#  1. niente strumenti per disegnare o scrivere come tema di un confronto;
#  2. i luoghi di un confronto stanno in macroregioni UN M49 diverse, e almeno uno
#     fuori da Europa e America settentrionale; nessuno dentro l'altro;
#  3. al massimo due proposte per tipo di domanda, e mai due sullo stesso tema.
#
# I criteri 1 e 2 risalgono e scendono i rami dei concetti, quindi la bussola si chiama
# dopo che la scala (`su` e `giu`) e' costruita. Fino al 4 dicembre si chiamava prima, e
# i due criteri erano scritti e non applicati: nessun concetto aveva ancora un ramo.
#
# Se una regola lascia meno proposte, la pagina ne mostra meno: non si riempie il posto
# abbassando le soglie.

# I due rami di Wikidata/AAT che tengono gli strumenti per disegnare e per scrivere.
# Sono rami, non nomi: una matita e' esclusa perche' sta sotto «strumento di scrittura»,
# e ogni strumento che arrivera' domani lo sara' per la stessa ragione.
#
# LIMITE DICHIARATO. La grafite non sta sotto nessuno dei due: in Wikidata e' un
# minerale, cioe' un materiale come la seta. Nessun ramo universale la separa dagli altri
# materiali, perche' a renderla «mezzo di uno schizzo» e' l'uso, non la sua natura. La
# gerarchia di Getty AAT non si puo' leggere: vocab.getty.edu esclude i suoi record dalla
# lettura automatica, e una soglia sui dati non la tocca (qui sotto).
STRUMENTI = ('Q121916', 'Q26972858')   # strumento di scrittura, strumento per disegnare
PROPOSTE_PER_TIPO = 2                  # quindi otto in tutto, se tutte le regole trovano materia
#
# PROVATO E SCARTATO (4 dicembre, sera). Al posto del vocabolario potevano decidere i
# dati: un tema alla prima schermata solo se attestato in almeno tre macroregioni UN M49.
# Misurato sulle collezioni intere, non cambia nessuna proposta e non tocca la grafite,
# che sta in 10 macroregioni con 18.053 pezzi. L'unica soglia che la toglierebbe e' la
# quota di pezzi fuori da Europa e Nord America (grafite 2%), e quella toglie anche la
# tela (4%), il guazzo (2%), il carboncino (0%) e la tempera (11%), che sono temi d'arte.
# Una regola che non cambia nulla non si tiene, quindi la grafite resta un limite
# dichiarato.


def _antenati(con, i, visti=None):
    """Tutti i concetti sopra questo, risalendo `su`."""
    visti = set() if visti is None else visti
    for j in con[i].get('su', []):
        if j not in visti:
            visti.add(j)
            _antenati(con, j, visti)
    return visti


def _strumento(con, i):
    """Vero se il concetto sta sotto «strumento di scrittura» o «strumento per
    disegnare»: e' il mezzo di uno schizzo, non la materia di un'opera."""
    return any(con[j].get('q') in STRUMENTI for j in _antenati(con, i) | {i})


def _paese(con, i):
    q = str(con[i].get('q') or '').split(':')[-1]
    return V.vocabolario('luogo')[0].get(q, {}).get('paese') or q


def _macroregione(con, i, giu=2):
    """La macroregione UN M49 di un luogo del catalogo.

    Quasi sempre basta il paese che la base gli da'. Alcuni luoghi pero' non hanno un
    paese perche' sono piu' grandi di uno stato: «Cina» (Q29520) e' il territorio sotto
    cui sta la Repubblica popolare, e Wikidata non gli mette un P17. Per questi si
    guarda che cosa contengono: se i luoghi dentro stanno tutti nella stessa
    macroregione, quella vale anche per il contenitore. Se non concordano, il luogo
    resta senza macroregione e non entra nelle proposte.
    """
    r = M49.regione(_paese(con, i))
    if r or giu <= 0:
        return r
    dentro = {_macroregione(con, j, giu - 1) for j in con[i].get('giu', [])[:12]}
    dentro.discard(None)
    return next(iter(dentro)) if len(dentro) == 1 else None


def _europa_o_nordamerica(con, i):
    r = _macroregione(con, i)
    return bool(r) and M49.blocco_ricco(r)


def _dentro(con, a, b):
    """Vero se uno dei due luoghi sta dentro l'altro secondo `su` (Corea del Sud dentro
    Corea), oltre alla regola sui luoghi che compaiono negli stessi pezzi."""
    return a in _antenati(con, b) or b in _antenati(con, a)


def bussola(ind, con=None):
    """Punti di partenza e concetti vicini, con regole dichiarate.

    `con` sono i concetti con la scala dentro (`su` e `giu`, nomi di concetti). Senza la
    scala i criteri che risalgono i rami non possono funzionare, quindi la bussola si
    chiama dopo che la scala e' costruita (scrivi()).
    """
    con = ind['concetti'] if con is None else con
    if not any(con[c].get('su') for c in con):
        raise ValueError("la bussola vuole i concetti con la scala (`su` e `giu`): va chiamata "
                         "dopo averla costruita, altrimenti i criteri che risalgono i rami non si applicano")
    nome = lambda c: con[c]['e'][0]
    partenze = []
    antenati = lambda i: _antenati(con, i)
    strumento = lambda i: _strumento(con, i)
    macroregione = lambda i: _macroregione(con, i)
    dentro = lambda a, b: _dentro(con, a, b)

    def coppia_valida(a, b):
        ra, rb = macroregione(a), macroregione(b)
        if not ra or not rb or ra == rb or dentro(a, b):
            return False
        return not (_europa_o_nordamerica(con, a) and _europa_o_nordamerica(con, b))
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
    # criterio 3: al massimo due proposte per tipo di domanda, e mai due sullo stesso
    # tema. `posto` risponde se c'e' ancora spazio, e tiene il conto.
    quante, temi = Counter(), set()

    def posto(tipo, tema=None):
        if quante[tipo] >= PROPOSTE_PER_TIPO or (tema is not None and tema in temi):
            return False
        quante[tipo] += 1
        if tema is not None:
            temi.add(tema)
        return True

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
        if strumento(m):
            continue                      # criterio 1: non e' materia di un'opera
        grandi = sorted(perl, key=lambda l: (-sum(perl[l].values()), l))[:12]
        for a, b in combinations(grandi, 2):
            if annidati(a, b) or not coppia_valida(a, b):
                continue                  # criterio 2: macroregioni diverse, non solo Europa e Nord America
            comuni = [q for q in perl[a] if perl[a][q] >= 5 and perl[b][q] >= 5]
            if len(comuni) >= 2:
                punti = min(sum(perl[a][q] for q in comuni), sum(perl[b][q] for q in comuni))
                cand.append((punti, m, a, b, min(comuni), max(comuni) + QUARTO - 1))
    for punti, m, a, b, da, fino in sorted(cand, reverse=True):
        if not posto('confronta_nel_tempo', m):
            continue
        partenze.append({'tipo': 'confronta_nel_tempo', 'valori': {'che_cosa': m, 'dove_a': a, 'dove_b': b, 'da': da, 'a': fino},
                         'regola': f'{punti} pezzi datati con precisione in ciascun luogo, in almeno due quarti di secolo comuni; '
                                   f'due macroregioni diverse ({nome(a)} e {nome(b)}), almeno una fuori da Europa e Nord America'})
    # 2. periodi dichiarati da più fonti: dove confrontare come le fonti datano lo stesso periodo
    per_per = defaultdict(Counter)
    for p in ind['pezzi']:
        for c in p[6]:
            per_per[c][p[2]] += 1
    multi = sorted(((sum(1 for n in v.values() if n >= 10), sum(v.values()), c) for c, v in per_per.items()), reverse=True)
    for nf, tot, c in multi:
        if nf >= 2 and posto('chi_lo_dichiara', c):
            partenze.append({'tipo': 'chi_lo_dichiara', 'valori': {'quando': c},
                             'regola': f'{nf} fonti dichiarano questo periodo per almeno 10 pezzi ciascuna ({tot} pezzi)'})
    # 3. silenzi: i materiali più presenti con la quota più alta di pezzi senza date precise
    tot, vaghi = Counter(), Counter()
    for p in ind['pezzi']:
        for m in p[7]:
            tot[m] += 1
            vaghi[m] += not preciso(p[3])
    sil = sorted(((vaghi[m] / tot[m], m) for m in tot if tot[m] >= 300 and not strumento(m)), reverse=True)
    for quota, m in sil:
        if posto('dove_tacciono', m):
            partenze.append({'tipo': 'dove_tacciono', 'valori': {'che_cosa': m},
                             'regola': f'{round(100 * quota)}% dei pezzi senza una data precisa per la loro epoca'})
    # 4. dispersione: luoghi i cui pezzi sono conservati da molte istituzioni
    disp = defaultdict(set)
    for p in ind['pezzi']:
        for l in p[4]:
            if p[9] is not None:
                disp[l].add(p[9])
    scelti = []
    for n, l in sorted(((len(v), l) for l, v in disp.items()), reverse=True):
        r = macroregione(l)
        if not r or any(r == macroregione(x) or dentro(l, x) for x in scelti):
            continue                      # criterio 2: una macroregione per proposta, e nessun luogo dentro un altro
        if not posto('dove_si_trova', l):
            continue
        scelti.append(l)
        partenze.append({'tipo': 'dove_si_trova', 'valori': {'dove': l},
                         'regola': f'pezzi conservati da {n} istituzioni; una proposta per macroregione'})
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
CARTELLA = Path(os.environ['ARMONI_DOMANDA']) if os.environ.get('ARMONI_DOMANDA') else ATLANTE / 'web/domanda'  # armoni/pubblica.py
PEZZI_PER_FILE = int(os.environ.get('ARMONI_PEZZI_PER_FILE', 2000))  # pezzi per file: circa 180 KB, 50 KB compressi
PER_PACCHETTO = int(os.environ.get('ARMONI_TEMI_PER_FILE', 48))  # temi per file: i temi sono ordinati per grandezza e distribuiti a rotazione, un tema grande per pacchetto


def distingui(con, ids):
    """Due temi con lo stesso nome a schermo si distinguono: uno stato di oggi diventa «Cina (stato di oggi)» accanto
    al territorio «Cina», un periodo «Cina (periodo)»; due concetti prendono tra parentesi il loro nome inglese di Wikidata («lacca (lacquer)»,
    «lacca (varnish)»); se anche quello coincide, il codice Wikidata. Il nome cambia solo a schermo: le etichette per
    la ricerca restano tutte."""
    voci_c = V.vocabolario('concetto')[0]
    per_nome = defaultdict(list)
    for c in ids:
        per_nome[con[c]['e'][0]].append(c)
    for nome, cs in per_nome.items():
        if len(cs) < 2:
            continue
        nuovi = {}
        for c in cs:
            tipo, q = c.split(':', 1)
            if tipo == 'luogo' and not q.startswith('territorio:') and L.precisione(q) == 'paese' and \
                    any(x != c and x.split(':', 1)[0] == 'luogo' for x in cs):
                nuovi[c] = f'{nome} (stato di oggi)'
            elif tipo in ('materiale', 'tipo') and sum(x.split(':', 1)[1] == q for x in cs) > 1:
                # lo stesso concetto come materiale e come tipo (il tessuto di cui è fatto, il tessuto che è)
                nuovi[c] = f"{nome} ({ {'materiale': 'materiale', 'tecnica': 'tecnica', 'tipo': 'tipo di oggetto'}[genere(c)] })"
            elif tipo in ('materiale', 'tipo'):
                en = voci_c.get(q, {}).get('nomi', {}).get('en')
                nuovi[c] = f'{nome} ({en})' if en and en.lower() != nome.lower() else f'{nome} ({q})'
            elif tipo == 'periodo' and any(x.split(':', 1)[0] != 'periodo' for x in cs):
                nuovi[c] = f'{nome} (periodo)'
        conta = Counter(nuovi.get(c, nome) for c in cs)
        for c in cs:  # chi resta uguale a un altro prende anche il codice Wikidata
            if conta[nuovi.get(c, nome)] > 1:
                nuovi[c] = f'{nuovi.get(c, nome)} ({c.split(":")[-1]})'
        for c, n in nuovi.items():
            con[c]['e'] = [n] + con[c]['e']


def intervalli(xs):
    """[3, 4, 5, 9] → [[3, 3], [9, 1]]: inizio e lunghezza delle sequenze consecutive."""
    out = []
    for x in xs:
        if out and out[-1][0] + out[-1][1] == x:
            out[-1][1] += 1
        else:
            out.append([x, 1])
    return out


def sommario(k, righe, genere_di):
    """I conteggi di un tema, gli stessi che la pagina mostrava calcolandoli sui pezzi: la pagina scarica questi, non i
    pezzi. Colonne di una riga: fonte, inizio, fine, data scritta dalla fonte, luoghi, luogo scritto, periodi,
    materiali e tipi, custode, mercati."""
    F, D0, D1, DS, LU, LS, PE, MA, CU, ME = range(10)
    preciso = lambda r: r[D0] is not None and comune.data_precisa(r[D0], r[D1])
    quarto = lambda r: (r[D0] + r[D1]) // 2 // QUARTO * QUARTO
    conta = lambda col, rr: Counter(x for r in rr for x in r[col]).most_common()
    def luoghi(rr):  # [luogo, pezzi, di cui con il luogo scritto dalla fonte]; gli altri li ha ricavati ArMoni
        scritti = Counter(x for r in rr if r[LS] for x in r[LU])
        return [[x, n, scritti.get(x, 0)] for x, n in conta(LU, rr)]
    def quarti(rr):
        return dict(sorted(Counter(quarto(r) for r in rr if preciso(r)).items()))
    datati = [r for r in righe if r[D0] is not None]
    s = {'n': len(righe), 'nf': len({r[F] for r in righe}), 'ni': len({r[CU] for r in righe if r[CU] is not None}),
         'lu': luoghi(righe)[:300], 'ma': conta(MA, righe)[:60], 'nd': len(datati),
         'vaghi': sum(1 for r in righe if not preciso(r)), 'q': quarti(righe)}
    if datati:
        mezzi = sorted((r[D0] + r[D1]) / 2 for r in datati)
        pct = lambda p: mezzi[min(len(mezzi) - 1, int(p * len(mezzi)))]
        (d0, d1), n = Counter((r[D0], r[D1]) for r in datati).most_common(1)[0]
        s.update(p10=round(pct(.1) / 10) * 10, p90=round(pct(.9) / 10) * 10, moda=[d0, d1, n])
    # fonte per fonte: pezzi, datati, con data scritta, mediane, luogo scritto, silenzi
    per = defaultdict(list)
    for r in righe:
        per[r[F]].append(r)
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
    s['fonti'] = sorted(([f, len(rr), sum(1 for r in rr if r[D0] is not None), sum(1 for r in rr if r[D0] is not None and r[DS]),
                          med([r[D0] for r in rr if r[D0] is not None]), med([r[D1] for r in rr if r[D0] is not None]),
                          sum(1 for r in rr if r[LS]), sum(1 for r in rr if r[D0] is not None and not preciso(r)),
                          sum(1 for r in rr if not r[LU]), sum(1 for r in rr if not any(genere_di[x] == 'materiale' for x in r[MA])),
                          sum(1 for r in rr if r[ME])] for f, rr in per.items()), key=lambda x: -x[1])
    cu = Counter(r[CU] for r in righe)
    s['cu'] = [[c, n] for c, n in cu.most_common() if c is not None][:25]
    s['cu0'] = cu.get(None, 0)
    # il confronto: dentro un luogo si confrontano materiali, altrimenti luoghi; le dodici voci più presenti
    col = MA if genere_di[k] == 'luogo' else LU
    opz = [x for x, _ in conta(col, righe) if x != k and (col == LU or genere_di[x] == 'materiale')][:12]
    s['cf'] = []
    for x in opz:
        rr = [r for r in righe if x in r[col]]
        s['cf'].append([x, len(rr), sum(1 for r in rr if preciso(r)), quarti(rr), sum(1 for r in rr if r[ME])])
    return s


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
        # il luogo sta dentro i paesi e territori di oggi che ne contengono il punto (carta del 2010); uno stato sta
        # anche sotto il suo territorio attuale («Francia» sotto «Francia (territorio attuale)»)
        dentro = ['luogo:' + c for c in L.contenitori(q)]
        if L.precisione(q) == 'paese':
            dentro.append('luogo:territorio:' + q)
        if dentro:
            return dentro
        paese = V.vocabolario('luogo')[0].get(q, {}).get('paese')
        if paese and paese != q:
            t, _ = L.come_luogo(paese, None, None)
            if t and t != q:
                return ['luogo:' + t]
    return []


RADICI = {q for qs in __import__('armoni.scarica_vocabolari', fromlist=['x']).AMBITI.values() for q in qs}
# temi troppo larghi per orientare: le radici degli ambiti, ciò che sta sopra di loro su Wikidata («opera», «opera
# d'arte», «entità artificiale») e «oggetto fisico artificiale», che è la stessa radice ristretta agli oggetti materiali
# e «documento» e «registrazione», le classi di Wikidata dei supporti d'informazione, che stanno sopra la fotografia e
# raccoglierebbero quasi tutte le foto in un tema che non dice nulla dell'opera
GENERICI = RADICI | {p for r in RADICI for p in __import__('armoni.asserzioni', fromlist=['x']).antenati(r)} | \
    {'Q8205328', 'Q49848', 'Q107435521'}


def scrivi():
    """Un catalogo piccolo per cercare e orientarsi, e un file per tema: la pagina scarica solo ciò che serve."""
    import shutil
    ind = costruisci()
    ind['tipi'] = [tomllib.load(open(f, 'rb')) for f in sorted(DOMANDE.glob('*.toml'))]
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
    # la bussola risale e scende i rami (uno strumento per disegnare, un luogo dentro un altro):
    # vuole la scala, quindi si calcola qui e non prima
    for c in con:
        con[c]['su'] = su.get(c, [])
        con[c]['giu'] = sorted(figli[c], key=lambda f: (-con[f]['n'], f))  # a parità di pezzi, l'ordine dell'identificativo: lo stesso a ogni giro
    ind['bussola'] = bussola(ind, con)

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
    distingui(con, ids)
    # 1. i pezzi, una volta sola, in file da PEZZI_PER_FILE, ordinati per fonte, luogo, materiale e data: così i pezzi
    #    di un tema stanno vicini e una pagina dell'elenco tocca pochi file
    P = ind['pezzi']
    ordine = sorted(range(len(P)), key=lambda j: (P[j][2], P[j][4][:1], (P[j][7] + P[j][8])[:1], (P[j][3] or [9999])[0], P[j][0]))
    pos = {j: k for k, j in enumerate(ordine)}
    for d in ('temi', 'prove', 'pezzi', 'elenchi'):
        shutil.rmtree(CARTELLA / d, ignore_errors=True)
    for d in ('temi', 'pezzi', 'elenchi'):
        (CARTELLA / d).mkdir(parents=True)
    # gli indirizzi delle schede: la parte comune a tutta una fonte si scrive una volta nel catalogo
    prefissi = {}
    for f in range(len(ind['fonti'])):
        urls = [p[10] for p in P if p[2] == f and p[10]]
        pre = os.path.commonprefix(urls) if urls else ''
        prefissi[f] = pre if pre.startswith('http') and len(urls) > 1 else ''
    url = lambda p: (p[10][len(prefissi[p[2]]):] if prefissi[p[2]] and (p[10] or '').startswith(prefissi[p[2]]) else p[10])
    riga = {}
    for k in range(0, len(ordine), PEZZI_PER_FILE):
        blocco = []
        for j in ordine[k:k + PEZZI_PER_FILE]:
            p = P[j]
            d = p[3] or [None, None, 0]
            riga[j] = (p[2], d[0], d[1], d[2], [num[x] for x in p[4] if x in num], p[5], [num[x] for x in p[6] if x in num],
                       [num[x] for x in p[7] + p[8] if x in num], p[9], len(p[11]))
            # in coda, sempre: lo stato di allora (anche vuoto), il codice del pezzo e i suoi fili
            blocco.append([p[1], url(p), *riga[j], p[13] or '', p[0], p[12]])
        json.dump(blocco, open(CARTELLA / f'pezzi/{k // PEZZI_PER_FILE}.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    # 2. per ogni tema, i conteggi già fatti (sommario) e l'elenco dei suoi pezzi come intervalli di posizioni
    genere_di = [con[c]['k'] for c in ids]
    n_pac = max(1, math.ceil(len(ids) / PER_PACCHETTO))
    temi_pac, elenchi_pac, catalogo, etichette_tutte = defaultdict(dict), defaultdict(dict), [], []
    for c in ids:
        js, k = pezzi_di[c], num[c]
        temi_pac[k % n_pac][k] = sommario(k, [riga[j] for j in js], genere_di)
        elenchi_pac[k % n_pac][k] = intervalli(sorted(pos[j] for j in js))
        v = con[c]
        etichette_tutte.append(v['e'])
        voce = {'id': c, 'k': v['k'], 'e': v['e'][:1], 'n': len(js), 'f': k % n_pac,
                'su': [num[p] for p in su.get(c, []) if p in num],
                'giu': sorted((num[f] for f in figli[c] if f in num), key=lambda i: (-len(pezzi_di[ids[i]]), i))}
        for kk in ('lat', 'lon', 'aat', 'q', 'inizio', 'fine'):
            if kk in v:
                voce[kk] = v[kk]
        ln = lingua_nome(c)
        if ln:  # il nome non è italiano: né Wikidata né Getty AAT hanno un nome italiano; la pagina lo scrive in corsivo
            voce['lingua'] = ln
        catalogo.append(voce)
    # tutti i nomi di ogni tema, in tutte le lingue, per la ricerca: la pagina li scarica quando si comincia a scrivere
    json.dump(etichette_tutte, open(CARTELLA / 'etichette.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    for pac in range(n_pac):
        json.dump(temi_pac[pac], open(CARTELLA / f'temi/{pac}.json', 'w', encoding='utf-8'), separators=(',', ':'))
        json.dump(elenchi_pac[pac], open(CARTELLA / f'elenchi/{pac}.json', 'w', encoding='utf-8'), separators=(',', ':'))
    vic = {num[c]: [[num[b], n] for b, n in l if b in num] for c, l in ind['bussola']['vicini'].items() if c in num}
    partenze = []
    for x in ind['bussola']['partenze']:
        x = dict(x, valori={k: (num[v] if isinstance(v, str) else v) for k, v in x['valori'].items()})
        partenze.append(x)
    json.dump({'concetti': catalogo, 'fonti': ind['fonti'], 'custodi': ind['custodi'], 'tipi': ind['tipi'],
               'partenze': partenze, 'vicini': vic, 'regole': ind['bussola']['regole'],
               'parametri': {'precisa': comune.DATA_PRECISA_MIN, 'precisa_quota': comune.DATA_PRECISA_QUOTA,
                             'precisa_riferimento': comune.DATA_PRECISA_RIFERIMENTO, 'quarto': QUARTO, 'pezzi_per_file': PEZZI_PER_FILE},
               'indirizzi': [prefissi[f] for f in range(len(ind['fonti']))], 'licenze': ind['licenze']},
              open(CARTELLA / 'catalogo.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    (CARTELLA / 'indice.json').unlink(missing_ok=True)
    kb = lambda d: sum(f.stat().st_size for f in (CARTELLA / d).glob('*.json')) // 1024
    massimo = lambda d: max(f.stat().st_size for f in (CARTELLA / d).glob('*.json')) // 1024
    print(f'{len(catalogo)} temi ({len(catalogo) - len(ind["concetti"])} aggiunti dalla scala), {len(P)} pezzi; catalogo '
          f'{(CARTELLA / "catalogo.json").stat().st_size // 1024} KB; sommari {kb("temi")} KB (il file più grande '
          f'{massimo("temi")} KB); elenchi {kb("elenchi")} KB; pezzi {kb("pezzi")} KB (il file più grande {massimo("pezzi")} KB)')


if __name__ == '__main__':
    scrivi()
