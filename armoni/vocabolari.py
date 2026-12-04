"""Riconoscere luoghi e concetti (materiali, tecniche, tipi di oggetto) in qualunque lingua, con le stesse regole per ogni fonte.

Generalizza il metodo dei periodi (periodi.py) ai vocabolari scaricati da scarica_vocabolari.py:
- un testo si confronta con le etichette, gli alias e (per i luoghi) i gentilizi dei concetti, in 17 lingue;
- nelle lingue con spazi si cercano sequenze di 1–4 parole; nelle scritture senza spazi (cinese, giapponese) sottostringhe;
- vince la corrispondenza più lunga: «blue-and-white porcelain» prima di «porcelain»;
- i suffissi amministrativi sono facoltativi in ogni lingua (伊万里市 = 伊万里, 경기도 = 경기, «Hizen Province» = «Hizen»);
- fra omonimi vale il concetto che Wikidata documenta in almeno il doppio delle edizioni di Wikipedia del secondo
  (Japan, non un villaggio che si chiama così); a parità, quello per cui il nome è l'etichetta principale in qualche
  lingua e non un semplice alias («China»: la Cina, non Taiwan); altrimenti la base non sceglie e lo dice ('ambiguo').
  oppure quello che porta il nome in almeno il doppio delle lingue («中国»). L'ordine conta: l'etichetta principale da
  sola sbaglia con i falsi amici fra lingue («tin» è il peltro in olandese);
- per i concetti, una parola sola vale solo come nome principale, non come alias («are» non è la meditazione);
- le parole unite da trattino sono un'unità («tin-glazed»), e le etichette latine di due lettere (codici come BY) non contano.

Nessuna regola nomina una fonte. Quello che non si riconosce non viene inventato: resta testo.
"""
import csv, gzip, json, re, unicodedata
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

DATI = Path(__file__).resolve().parent / 'dati'
FILE = {'luogo': ('luoghi_wikidata.json', 'luoghi'), 'concetto': ('concetti_aat.json', 'concetti')}
CJK = re.compile(r'[぀-ヿ㐀-鿿가-힯豈-﫿]')
# scritture senza spazi fra le parole (cinese, giapponese): si cercano sottostringhe. Il coreano separa le parole con
# gli spazi: cercare sillabe dentro le parole trova luoghi inesistenti (바리 → Bari), quindi si legge per parole.
SENZA_SPAZI = re.compile('[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]')
# parole che da sole non identificano niente (articoli, preposizioni, «stile», «tipo»): non bastano mai per un concetto
VUOTE = set('the of and with in a an for de la le les el los di del della e et und y da do der die das van ware style type '
            'stile tipo ware objects object oggetto'.split())


SUFFISSI = (r'(?<=..)(?:市|町|村|県|縣|府|省|区|區|郡|州|시|군|구|도)$|'
            r' (?:city|prefecture|province|county|district|municipality|città|provincia|prefettura)$')


def norma(t):
    # le parentesi si tolgono ma il loro contenuto resta: in «Japan (Arita)» c'è un luogo
    t = unicodedata.normalize('NFKC', t or '').lower()
    t = re.sub(r"[\-‐–—_/.,;:'’\"«»()\[\]?!]", ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


@lru_cache(None)
def vocabolario(tipo):
    nome, chiave = FILE[tipo]
    voci = {v['qid']: v for v in json.load(gzip.open(DATI / (nome + '.gz'), 'rt', encoding='utf-8'))[chiave]}
    # etichette italiane corrette, ciascuna con il motivo (dati/etichette_it.csv): solo dove quella di Wikidata inganna
    for r in csv.DictReader(open(DATI / 'etichette_it.csv', encoding='utf-8')):
        if r['qid'] in voci:
            v = voci[r['qid']]
            v.setdefault('nomi', {})['it'] = r['etichetta']
            v['etichette']['it'] = [r['etichetta']] + [e for e in v['etichette'].get('it', []) if e != r['etichetta']]
    # il nome italiano di Getty AAT, dove Wikidata non ha l'etichetta italiana (scarica_vocabolari.py, aat_italiano)
    ait = DATI / 'concetti_aat_it.json'
    if tipo == 'concetto' and ait.exists():
        for q, n in json.load(open(ait, encoding='utf-8'))['nomi'].items():
            if q in voci and not voci[q].get('nomi', {}).get('it'):
                voci[q].setdefault('nomi', {})['it'] = n
                voci[q]['etichette'].setdefault('it', []).append(n)
                voci[q]['nome_it_da'] = 'Getty AAT'
    agg = DATI / 'luoghi_riconciliati.json.gz'  # i luoghi nominati dalle fonti e riconciliati (riconcilia.py)
    if tipo == 'luogo' and agg.exists():
        for v in json.load(gzip.open(agg, 'rt', encoding='utf-8'))['luoghi']:
            voci.setdefault(v['qid'], v)
    # etichette aggiunte, ciascuna con il motivo (dati/etichette_aggiunte.csv): un nostro supplemento dichiarato, solo per
    # voci che Wikidata ha perso e che le fonti usano
    for r in csv.DictReader(open(DATI / 'etichette_aggiunte.csv', encoding='utf-8')):
        if r['qid'] in voci and r['etichetta'] not in voci[r['qid']]['etichette'].setdefault(r['lingua'], []):
            voci[r['qid']]['etichette'][r['lingua']].append(r['etichetta'])
    idx, principali, lingue = defaultdict(set), defaultdict(set), defaultdict(set)
    for v in voci.values():
        nomi = {norma(n) for n in v.get('nomi', {}).values()}
        for lingua, ts in v['etichette'].items():
            for t in ts:
                n = norma(t)
                for k in {n, re.sub(SUFFISSI, '', n).strip()} if tipo == 'luogo' else {n}:
                    # le etichette latine di due lettere sono codici (BY, ME), non nomi
                    if len(k) >= (2 if CJK.search(k) else 3) and k not in VUOTE and not k.isdigit():
                        idx[k].add(v['qid'])
                        lingue[(k, v['qid'])].add(lingua)
                        if n in nomi:
                            principali[k].add(v['qid'])
    return voci, dict(idx), dict(principali), dict(lingue)


def etichetta(tipo, qid, lingue=('it', 'en', 'ja', 'zh', 'ko')):
    voci = vocabolario(tipo)[0]
    n, e = voci[qid].get('nomi', {}), voci[qid]['etichette']
    return next((n[l] for l in lingue if n.get(l)), None) or next((e[l][0] for l in lingue if e.get(l)), qid)


def lingua_etichetta(tipo, qid, lingue=('it', 'en', 'ja', 'zh', 'ko')):
    """La lingua del nome che etichetta() mostra: 'it', oppure la lingua straniera che la pagina scrive in corsivo."""
    voci = vocabolario(tipo)[0]
    n, e = voci[qid].get('nomi', {}), voci[qid]['etichette']
    return next((l for l in lingue if n.get(l)), None) or next((l for l in lingue if e.get(l)), None)


def scegli(tipo, cand, ambito=None, chiave=None):
    """Fra i concetti con la stessa etichetta: (qid | None, motivo)."""
    voci, _, principali, lingue = vocabolario(tipo)
    if ambito:
        cand = {q for q in cand if ambito in voci[q].get('ambiti', [ambito])}
    if not cand:
        return None, 'fuori ambito'
    if len(cand) == 1:
        return next(iter(cand)), 'riconosciuto'
    peso = sorted(((voci[q].get('sitelinks', 0), q) for q in cand), reverse=True)
    if peso[0][0] >= 2 * max(peso[1][0], 1):
        return peso[0][1], 'riconosciuto (fra omonimi, il più documentato)'
    # a parità di documentazione, per i luoghi contano prima quelli che Getty TGN conosce. Non prima: Wikidata non
    # dà l'identificativo TGN a tutti i luoghi (Damasco non l'ha), e un omonimo minore che l'ha vincerebbe
    if tipo == 'luogo' and any(voci[q].get('tgn') for q in cand) and not all(voci[q].get('tgn') for q in cand):
        cand = {q for q in cand if voci[q].get('tgn')}
        if len(cand) == 1:
            return next(iter(cand)), 'riconosciuto (fra omonimi, il luogo noto a Getty TGN)'
    # a parità di documentazione, il concetto per cui il nome è l'etichetta principale (non un alias)
    pr = cand & principali.get(chiave, set())
    if len(pr) == 1:
        return next(iter(pr)), 'riconosciuto (fra omonimi, è il suo nome principale)'
    # oppure quello che porta questo nome in almeno il doppio delle lingue del secondo
    nl = sorted(((len(lingue.get((chiave, q), ())), q) for q in cand), reverse=True)
    if nl[0][0] >= 2 * max(nl[1][0], 1):
        return nl[0][1], 'riconosciuto (fra omonimi, è il nome usato in più lingue)'
    return None, 'ambiguo'


def trova(testo, tipo, ambito=None):
    """Tutti i concetti nominati in un testo libero: [(frammento, qid | None, motivo)], corrispondenze più lunghe prima,
    senza sovrapposizioni."""
    idx = vocabolario(tipo)[1]
    # le parole unite da trattino restano un'unità: «tin-glazed» non è «tin» + «glazed»
    n = norma(re.sub(r'(?<=\w)-(?=\w)', '\x00', testo or ''))
    if not n:
        return []
    presi, out = [], []
    def libero(a, b):
        return all(b <= x or a >= y for x, y in presi)
    if SENZA_SPAZI.search(n):
        s = ''.join(p for p in n.replace('\x00', '').split() if SENZA_SPAZI.search(p))
        for L in range(min(12, len(s)), 1, -1):
            for i in range(len(s) - L + 1):
                f = s[i:i + L]
                if f in idx and libero(i, i + L):
                    q, m = scegli(tipo, idx[f], ambito, f)
                    if q or m == 'ambiguo':
                        presi.append((i, i + L)); out.append((f, q, m))
    parole = [p.replace('\x00', ' ') for p in n.split() if not SENZA_SPAZI.search(p)]  # le parti senza spazi sono già state cercate sopra
    off = 10 ** 6  # posizioni delle parole, separate da quelle dei caratteri CJK
    for L in range(min(4, len(parole)), 0, -1):
        for i in range(len(parole) - L + 1):
            f = ' '.join(parole[i:i + L])
            if f in idx and libero(off + i, off + i + L):
                cand = idx[f]
                # per i concetti una parola sola vale solo se è il nome principale in qualche lingua, non un alias:
                # su Wikidata «are» è un alias di «meditazione», «ground» del suolo, «fly» della cerniera lampo
                if tipo == 'concetto' and ' ' not in f:  # parole vere: «mother-of-pearl» ne ha tre
                    cand = cand & vocabolario(tipo)[2].get(f, set())
                    if not cand:
                        continue
                q, m = scegli(tipo, cand, ambito, f)
                if q or m == 'ambiguo':
                    presi.append((off + i, off + i + L)); out.append((f, q, m))
    return out


def suggerisci(prefisso, tipo, ambito=None, n=10):
    """Per costruire una domanda: concetti la cui etichetta comincia con il prefisso, i più documentati prima."""
    voci, idx = vocabolario(tipo)[:2]
    p = norma(prefisso)
    if len(p) < 2:
        return []
    cand = {q for t, qs in idx.items() if t.startswith(p) for q in qs}
    if ambito:
        cand = {q for q in cand if ambito in voci[q].get('ambiti', [ambito])}
    return sorted(cand, key=lambda q: -voci[q].get('sitelinks', 0))[:n]
