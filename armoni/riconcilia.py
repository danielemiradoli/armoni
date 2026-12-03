"""Riconciliazione dei luoghi che le fonti nominano e che il vocabolario standard non conosce.

Il vocabolario dei luoghi di ArMoni è l'unione di:
1. i luoghi standard (scarica_vocabolari.py: Getty TGN, stati, stati storici, continenti);
2. i luoghi già riconciliati dai vecchi gazzettieri (riconciliati una volta con Wikidata, ora tenuti in questo file);
3. ogni luogo che una fonte nomina, riconciliato qui con le stesse regole per tutte le fonti.

Regole della riconciliazione (nessuna nomina una fonte):
- si cercano i frammenti di testo che il vocabolario non riconosce: parole latine con l'iniziale maiuscola nel testo
  originale, o sequenze di caratteri cinesi, giapponesi, coreani; solo se compaiono almeno due volte;
- si cerca l'etichetta esatta su Wikidata nelle lingue della scrittura, fra le voci con coordinate;
- un frammento che è anche il nome di un periodo (per la base o per Wikidata: Ming, Yongle, Momoyama, Edo) non si
  riconcilia come luogo: la base non sceglie fra l'epoca e il luogo;
- vale solo un candidato che è davvero un luogo (insediamento, entità amministrativa, regione storica o geografica,
  isola): le stazioni, gli edifici e le lingue hanno coordinate su Wikidata, ma un'opera non si fa in una stazione;
- un candidato poco documentato (meno di MINIMO_SITELINKS edizioni di Wikipedia) non basta: troppo facile che sia
  un omonimo minore (鍋島 → un isolotto);
- coerenza: se lo stesso testo nomina un paese, il luogo trovato deve stare in quel paese («Japan (Arita)»);
- si aggiunge solo un risultato univoco (il più documentato, con almeno il doppio delle edizioni di Wikipedia del
  secondo); il resto resta testo, con il motivo.

Uscita: armoni/dati/luoghi_riconciliati.json.gz. Uso: python3 -m armoni.riconcilia blu lacca
"""
import csv, gzip, json, re, sys, unicodedata
from collections import Counter, defaultdict

from . import ATLANTE
from . import vocabolari as V
from . import periodi as PER
from .scarica_vocabolari import etichette, in_parallelo, perdite, qid, sparql

USCITA = V.DATI / 'luoghi_riconciliati.json.gz'
LATINE = ('en', 'fr', 'de', 'it', 'es', 'nl', 'pt')
LUOGHI_VERI = ('Q486972', 'Q56061', 'Q82794', 'Q1620908', 'Q23442', 'Q15642541')  # vedi le regole sopra
PERIODO = 'Q186081'
MINIMO_SITELINKS = 5  # periodo di tempo
KANA, HANGUL = re.compile(r'[぀-ヿ]'), re.compile(r'[가-힯]')


def lingue(f):
    if HANGUL.search(f):
        return ('ko',)
    if KANA.search(f):
        return ('ja',)
    if V.CJK.search(f):
        return ('ja', 'zh')
    return LATINE


def frammenti(testo):
    """I pezzi di un testo che il vocabolario non riconosce e che potrebbero essere nomi di luogo, con il paese nominato."""
    trovati = V.trova(testo, 'luogo')
    noti = {f for f, q, _ in trovati if q}
    paesi = {q for _, q, _ in trovati if q and 'stato' in V.vocabolario('luogo')[0].get(q, {}).get('classi', [])}
    out = set()
    for f in re.findall(r'[぀-ヿ㐀-鿿가-힯]{2,}', testo or ''):
        if not any(n in f or f in n for n in noti):
            out.add(f)
    # un nome proprio può contenere preposizioni minuscole: «Talavera de la Reina», «Puente del Arzobispo»
    for f in re.findall(r"\b[A-ZÀ-Þ][\wÀ-ÿ'’]{3,}(?:[ -](?:(?:de|del|de la|di|du|da|von|van|le|la|al|el|sur|upon|on)[ -])?[A-ZÀ-Þ][\wÀ-ÿ'’]+)*", testo or ''):
        if V.norma(f) not in noti and V.norma(f) not in V.VUOTE:
            out.add(f)
    return [(f, next(iter(paesi)) if len(paesi) == 1 else None) for f in out
            if not any(q for _, q, _ in PER.riconosci(f, None, None))]


def da_gazzettieri():
    """I luoghi dei vecchi gazzettieri dei fili, riconciliati una volta con Wikidata e da allora tenuti nella base
    (questo stesso file, origine «gazzettiere: …»): la base non legge più il file dei luoghi della vista."""
    if not USCITA.exists():
        return {}
    return {v['qid']: v['origine'].split(': ', 1)[1] for v in json.load(gzip.open(USCITA, 'rt', encoding='utf-8'))['luoghi']
            if v.get('origine', '').startswith('gazzettiere: ')}


def cerca(frammenti_paese):
    """Etichetta esatta su Wikidata, voci con coordinate: {(frammento, paese): (qid | None, motivo)}."""
    per_nome = defaultdict(list)
    valori = sorted({f'"{f}"@{l}' for f, _ in frammenti_paese for l in lingue(f)})
    lavori = [(f'''SELECT ?i ?n ?s ?p WHERE {{ VALUES ?n {{ {' '.join(valori[i:i + 120])} }}
                  ?i rdfs:label|skos:altLabel ?n ; wdt:P625 ?c ; wikibase:sitelinks ?s . OPTIONAL {{ ?i wdt:P17 ?p }} }}''',
               None) for i in range(0, len(valori), 120)]
    for righe in in_parallelo(lavori):
        for r in righe:
            per_nome[r['n']].append((qid(r['i']), int(r['s']), qid(r['p']) if r.get('p') else None))
    tutti = sorted({q for c in per_nome.values() for q, _, _ in c})
    veri = set()
    lavori = [(f'''SELECT DISTINCT ?i WHERE {{ VALUES ?i {{ {' '.join('wd:' + q for q in tutti[i:i + 200])} }}
                  VALUES ?r {{ {' '.join('wd:' + q for q in LUOGHI_VERI)} }} ?i wdt:P31/wdt:P279* ?r }}''', None)
              for i in range(0, len(tutti), 200)]
    for r in (r for righe in in_parallelo(lavori) for r in righe):
        veri.add(qid(r['i']))
    epoche = set()
    lavori = [(f'''SELECT DISTINCT ?n WHERE {{ VALUES ?n {{ {' '.join(valori[i:i + 120])} }}
                  ?i rdfs:label|skos:altLabel ?n ; wdt:P31/wdt:P279* wd:{PERIODO} }}''', None) for i in range(0, len(valori), 120)]
    for r in (r for righe in in_parallelo(lavori) for r in righe):
        epoche.add(r['n'])
    esito = {}
    for f, paese in frammenti_paese:
        if f in epoche:
            esito[(f, paese)] = (None, 'è anche il nome di un periodo')
            continue
        cand = {}
        for q, s, p in per_nome.get(f, []):
            if q not in veri or s < MINIMO_SITELINKS or (paese and p != paese):
                continue
            cand[q] = s
        if not cand:
            esito[(f, paese)] = (None, 'non trovato' + (' nel paese nominato' if paese and per_nome.get(f) else ''))
            continue
        peso = sorted(((s, q) for q, s in cand.items()), reverse=True)
        if len(peso) == 1 or peso[0][0] >= 2 * max(peso[1][0], 1):
            esito[(f, paese)] = (peso[0][1], 'riconciliato')
        else:
            esito[(f, paese)] = (None, 'ambiguo')
    return esito


def scheda(qids, origine):
    """Le stesse informazioni del vocabolario standard, per le voci aggiunte."""
    qids = sorted(qids)
    base = {}
    lavori = [(f'''SELECT ?i ?s (SAMPLE(?c0) AS ?c) (SAMPLE(?p0) AS ?p) (SAMPLE(?t0) AS ?t) WHERE {{
                  VALUES ?i {{ {' '.join('wd:' + q for q in qids[i:i + 250])} }} ?i wikibase:sitelinks ?s .
                  OPTIONAL {{ ?i wdt:P625 ?c0 }} OPTIONAL {{ ?i wdt:P17 ?p0 }} OPTIONAL {{ ?i wdt:P1667 ?t0 }} }} GROUP BY ?i ?s''',
               None) for i in range(0, len(qids), 250)]
    for r in (r for righe in in_parallelo(lavori) for r in righe):
        v = {'qid': qid(r['i']), 'tgn': r.get('t') or None, 'sitelinks': int(r['s']), 'classi': [], 'origine': origine[qid(r['i'])]}
        if r.get('c'):
            lon, lat = r['c'].removeprefix('Point(').rstrip(')').split()
            v['lat'], v['lon'] = round(float(lat), 4), round(float(lon), 4)
        if r.get('p'):
            v['paese'] = qid(r['p'])
        base[v['qid']] = v
    et, nomi = etichette(sorted(base), 'riconciliati', gentilizi=True)
    for q, v in base.items():
        v['etichette'], v['nomi'] = et[q], nomi[q]
    return list(base.values())


def main(fili):
    gazz = da_gazzettieri()  # prima di ripartire: i luoghi dei gazzettieri si tengono
    USCITA.unlink(missing_ok=True)  # si riparte sempre dal solo vocabolario standard
    V.vocabolario.cache_clear()
    sys.path.insert(0, str(ATLANTE / 'src'))  # filo.py legge il tipo di oggetto da atlante/src/tipi.py
    from .filo import costruisci
    noti = V.vocabolario('luogo')[0]
    origine = {q: f'gazzettiere: {n}' for q, n in gazz.items() if q not in noti}
    conta = Counter()
    for nome in fili:
        for o in costruisci(nome)['opere']:
            for fp in frammenti(o.get('cultura')):
                conta[fp] += 1
    candidati = [fp for fp, n in conta.items() if n >= 2 and not re.search(r'["\\]', fp[0])]
    esito = cerca(candidati)
    motivi = Counter(m for _, m in esito.values())
    for (f, paese), (q, m) in esito.items():
        if q and q not in noti:
            origine.setdefault(q, f'riconciliazione: «{f}»' + (f' in {paese}' if paese else ''))
    voci = scheda(origine, origine)
    perdite(USCITA, 'luoghi', voci)
    json.dump({'fonte': 'Wikidata (CC0), riconciliazione dei luoghi nominati dalle fonti', 'luoghi': voci,
               'esiti': {f'{f}|{p or ""}': [q, m] for (f, p), (q, m) in sorted(esito.items(), key=lambda x: (x[0][0], x[0][1] or ""))}},
              gzip.open(USCITA, 'wt', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(candidati)} frammenti cercati (su {len(conta)}, quelli che compaiono almeno due volte): {dict(motivi)}')
    print(f'{len(voci)} luoghi aggiunti al vocabolario ({sum(1 for v in voci if v["origine"].startswith("gazz"))} dai gazzettieri)')


if __name__ == '__main__':
    main(sys.argv[1:] or ['blu', 'lacca'])
