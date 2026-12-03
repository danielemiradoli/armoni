"""L'archivio delle asserzioni: la base comune da cui gli strumenti leggono.

Ogni dato su un pezzo diventa un'asserzione con soggetto, relazione, oggetto (un'entità) o valore (un testo),
e i quattro attributi obbligatori del protocollo: fonte, metodo, grado, licenza; più la prova (le parole del
catalogo che la sostengono) e il dominio del grado (comune.GRADI). Le entità hanno un identificativo ArMoni
(`oggetto:met:1234`, `luogo:Jingdezhen`, `filo:blu`) e, dove esiste, il QID di Wikidata come equivalenza.

Archivio: out/armoni.sqlite (si rigenera; non è nel repository). Riepilogo: out/asserzioni.md.
Uso: python3 -m armoni.asserzioni blu lacca
"""
import json, re, sqlite3, sys
from collections import Counter

from . import RADICE, ATLANTE
from . import filo as F
from . import periodi as PER
from . import modello as M
from . import luoghi as L
from . import vocabolari as V
import csv
from functools import lru_cache

sys.path.insert(0, str(RADICE))
import comune  # noqa: E402

DB = RADICE / 'out/armoni.sqlite'
SCHEMA = '''
create table entita (id text primary key, tipo text not null, nome text, qid text, dati text);
create table asserzioni (soggetto text not null, relazione text not null, oggetto text, valore text,
                         fonte text not null, metodo text not null, grado text not null, dominio text not null,
                         licenza text not null, prova text, filo text);
create index a_s on asserzioni(soggetto); create index a_o on asserzioni(oggetto); create index a_r on asserzioni(relazione);
'''
# datazioni che il catalogo non scrive in anni: le ricava ArMoni (epoca → anni, secolo → anni)


IMMAGINI = {'Q110910970', 'Q56055236'}  # opera visuale; stampa fotografica (su Wikidata non sta sotto opera visuale)


@lru_cache(None)
def genitori_concetti():
    return json.load(open(RADICE / 'armoni/dati/concetti_genitori.json', encoding='utf-8'))['genitori']


@lru_cache(None)
def antenati(q):
    gen = genitori_concetti()
    out, coda = set(), list(gen.get(q, []))
    while coda:
        p = coda.pop()
        if p not in out:
            out.add(p)
            coda += gen.get(p, [])
    return frozenset(out)


def tipo_dichiarato(testi, lingua=None):
    """(termine, concetto | None, motivo): il primo dei termini (il nome dell'oggetto e le sue riduzioni, dal più lungo)
    che corrisponde per intero a un concetto Getty AAT di tipo oggetto."""
    voci, idx = V.vocabolario('concetto')[:2]
    for t in ([testi] if isinstance(testi, str) else testi):
        k = V.norma(t)
        cand = idx.get(k, set())
        # il termine scritto dal catalogo è il nome del tipo: vale prima il concetto che lo porta come nome principale
        # nella lingua della fonte («vessel» il recipiente, non la nave; «box» la scatola, non il box per bambini)
        nel_nome = {q for q in cand if V.norma(voci[q].get('nomi', {}).get(lingua or '', '')) == k}
        q, m = V.scegli('concetto', nel_nome or cand, 'oggetto', k)
        if q:
            return t, q, m
    return None, None, 'nessun tipo riconosciuto'


@lru_cache(None)
def qid_gazzettiere():
    """I luoghi dei vecchi gazzettieri dei fili, già riconciliati con Wikidata (transitorio: servono finché i fili
    deducono luoghi con i loro gazzettieri)."""
    return {r['id']: r['qid'] for r in csv.DictReader(open(ATLANTE / 'data/luoghi.csv', encoding='utf-8')) if r['qid']}


def luogo_id(nome):
    return 'luogo:' + (qid_gazzettiere().get(nome) or nome)


DATA_DEDOTTA = re.compile(r'\((?:epoca \(Wikidata\)|secolo|secolo ∩ epoca)\)$')


def asserzioni_pezzo(o, nome_filo):
    s, fonte, lic = 'oggetto:' + o['id'], o['fonte'], o['licenza']
    dich = o.get('_dichiarati', {})
    a = [dict(soggetto=s, relazione='membro_di', oggetto='filo:' + nome_filo, fonte=fonte, metodo=o['criterio'],
              grado=o['grado'], dominio='atlante/appartenenza', licenza=lic,
              prova=(re.search(r'«(.+?)»', o['criterio']) or [None, None])[1])]
    D = lambda rel, grado, metodo, oggetto=None, valore=None, prova=None: a.append(dict(
        soggetto=s, relazione=rel, oggetto=oggetto, valore=valore, fonte=fonte, metodo=metodo, grado=grado,
        dominio='nucleo/dichiarazione', licenza=lic, prova=prova))
    # il luogo di produzione è un territorio, compatibile con le date (armoni/luoghi.py)
    trovati = [(f, q, m) for f, q, m in L.luoghi_di_produzione(o.get('cultura') or '', o['inizio'], o['fine']) if q]
    per_luogo = {}
    for f, q, m in trovati:  # un'asserzione per luogo, con tutti i frammenti che la sostengono (한국 e 조선 → Corea)
        per_luogo.setdefault(q, []).append(f'«{f}»: {m}')
    for q, motivi in per_luogo.items():
        D('produzione.luogo', 'dichiarato', 'luogo scritto nel catalogo (' + '; '.join(motivi) + ')', oggetto='luogo:' + q,
          prova=o['cultura'][:200] or None)
    # senza un luogo scritto, la nazionalità dell'artefice dichiarata dalla fonte indica un luogo probabile: dedotto
    if not trovati and o.get('_nazionalita'):
        naz = [(f, q, m) for f, q, m in L.luoghi_di_produzione(o['_nazionalita'], o['inizio'], o['fine']) if q]
        for f, q, m in naz:
            D('produzione.luogo', 'dedotto', f'luogo ricavato dalla nazionalità dell\'artefice scritta dal catalogo («{f}»), '
              f'{m}; un\'opera può essere fatta altrove', oggetto='luogo:' + q, prova=o['_nazionalita'][:200])
        trovati = naz
    if not trovati and (o['origine'] or o.get('origine_dedotta')):
        q, m = L.come_luogo(luogo_id(o['origine'] or o['origine_dedotta'])[6:], o['inizio'], o['fine'])
        if q is None:
            pass
        elif o['origine']:
            D('produzione.luogo', 'dichiarato', 'luogo scritto nel catalogo, riconosciuto con il gazzettiere del filo '
              '(transitorio)' + (f'; {m}' if m else ''), oggetto='luogo:' + q, prova=o['cultura'][:200] or None)
        else:
            D('produzione.luogo', 'dedotto', o.get('criterio_luogo', '') + (f'; {m}' if m else ''), oggetto='luogo:' + q)
    if o['inizio'] is not None:
        ded = bool(DATA_DEDOTTA.search(o['data_testo'] or '')) or 'convenzional' in o['criterio']
        D('produzione.data', 'dedotto' if ded else 'dichiarato',
          'anni ricavati dall\'epoca o dal secolo nominati dalla scheda' if ded else 'anni scritti dal catalogo',
          valore=f"{o['inizio']}/{o['fine']}", prova=o['data_testo'] or None)
    custode, _ = o.get('_custode') or (None, None)
    if custode:
        D('custode', 'dichiarato', 'istituzione che conserva il pezzo, come la nomina la fonte', oggetto='gruppo:' + custode)
    if o['mercato']:
        D('mercato_destinazione', 'dichiarato', 'mercato di destinazione scritto nel catalogo («for the … market»)',
          oggetto=luogo_id(o['mercato']), prova=o['cultura'][:200])
    for k in ('periodo', 'dinastia'):
        for parte, qid, motivo in PER.riconosci(dich.get(k, ''), o['inizio'], o['fine']):
            if qid:
                D('produzione.periodo', 'dichiarato', f'periodo scritto nel campo «{k}» del catalogo, riconosciuto fra le etichette '
                  f'multilingue di Wikidata ({motivo}); compatibile con le date del pezzo', oggetto='periodo:' + qid, valore=parte, prova=parte)
            else:
                D('produzione.periodo', 'dichiarato', f'campo «{k}» del catalogo, riportato com\'è: periodo non collegato ({motivo})',
                  valore=parte, prova=parte)
    if dich.get('artefice'):
        D('produzione.artefice', 'dichiarato', 'campo «artefice» del catalogo, riportato com\'è', valore=dich['artefice'][:300])
    # materiali e tecniche: con la tabella di corrispondenza del lettore, se c'è; altrimenti riconosciuti nel testo
    # in cui la fonte dichiara materia e tecnica, solo fra i concetti AAT di quegli ambiti (vocabolari.py)
    materia, tabella = o.get('_materia') or ('', None)
    tipi_dich = set()
    if tabella is not None:
        for q in tabella:
            D('materiale', 'dichiarato', f'materiale del vocabolario della fonte («{materia}»), con la tabella di '
              'corrispondenza del lettore (armoni/fonti/corrispondenze)', oggetto='materiale:' + q, prova=materia[:200])
    elif materia:
        visti = set()
        for f, q, _ in V.trova(materia, 'concetto'):
            amb = set(V.vocabolario('concetto')[0][q]['ambiti']) if q else set()
            if not q or q in visti or not amb & {'materiale', 'tecnica'}:
                continue
            visti.add(q)
            rel, ent = ('materiale', 'materiale:') if 'materiale' in amb else ('produzione.tecnica', 'tipo:')
            D(rel, 'dichiarato', f'«{f}» scritto nel campo materia e tecnica del catalogo, riconosciuto fra i concetti '
              'Getty AAT', oggetto=ent + q, prova=materia[:200])
    # il tipo d'opera: il nome dell'oggetto che la fonte dichiara, cercato per intero fra i concetti Getty AAT di tipo
    # oggetto (il lettore passa il nome e le sue riduzioni al nome principale); se nessuno corrisponde, niente: un
    # pezzo di frase non basta («drawers» non sono le mutande). L'elenco di parole chiave dei titoli
    # (atlante/src/tipi.py) resta solo come riserva, dedotta
    tipo_testo = o.get('_tipo_dichiarato') or []
    t, q, m = tipo_dichiarato(tipo_testo, o.get('_lingua'))
    if q:
        tipi_dich.add(q)
        D('classificato_come', 'dichiarato', f'tipo d\'opera scritto dal catalogo («{t}»), {m} fra i concetti Getty AAT',
          oggetto='tipo:' + q, prova=' | '.join(tipo_testo)[:200] if not isinstance(tipo_testo, str) else tipo_testo)
    # nel campo della tecnica le fonti scrivono spesso il genere d'immagine («Commercial color lithograph», «Albumen
    # silver print»): vale come tipo solo se è un'opera visiva o una stampa fotografica (Wikidata P279), non un
    # materiale («Silk», «Paper»)
    t, q, m = tipo_dichiarato(o.get('_tipo_in_materia') or [], o.get('_lingua'))
    if q and q not in tipi_dich and antenati(q) & IMMAGINI:
        tipi_dich.add(q)
        D('classificato_come', 'dichiarato', f'genere d\'immagine scritto nel campo materia e tecnica («{t}»), {m} fra i '
          'concetti Getty AAT', oggetto='tipo:' + q, prova=materia[:200])
    if not tipi_dich and o.get('tipo'):
        D('classificato_come', 'dedotto', 'tipo di oggetto letto per parole chiave nel nome (atlante/src/tipi.py)',
          valore=o['tipo'], prova=o.get('tipo_parola'))
    return a


def definizioni_periodo(ent):
    """I periodi citati diventano entità; PeriodO aggiunge le sue definizioni (chi, quando, dove) allo stesso concetto."""
    voc, _ = PER.vocabolario()
    usati = {}
    a_out = []
    # PeriodO: ogni definizione di un'autorità che porta un'etichetta riconosciuta diventa «periodo.definizione»
    p0d = json.load(open(ATLANTE / 'data/p0d.json', encoding='utf-8'))
    for aid, au in p0d['authorities'].items():
        src = au.get('source', {}); tit = (src.get('title') or (src.get('partOf') or {}).get('title') or aid)[:120]
        for pid, p in au.get('periods', {}).items():
            def y(t):
                i = (t or {}).get('in', {})
                for k in ('year', 'earliestYear', 'latestYear'):
                    try: return int(i[k])
                    except (KeyError, ValueError, TypeError): pass
            a, b = y(p.get('start')), y(p.get('stop'))
            if a is None or b is None:
                continue
            for parte, qid, motivo in PER.riconosci(p.get('label', ''), a, b)[:1]:
                if qid:
                    usati[qid] = 1
                    dove = ', '.join(x.get('label', '') for x in p.get('spatialCoverage', []))[:150]
                    a_out.append(dict(soggetto='periodo:' + qid, relazione='periodo.definizione', oggetto='autorita:periodo:' + aid,
                                      valore=f'{a}/{b}', fonte='periodo', metodo=f'definizione PeriodO «{p.get("label")}» ({tit}); '
                                      f'collegata per etichetta ({motivo})' + (f'; copertura: {dove}' if dove else ''),
                                      grado='dichiarato', dominio='nucleo/dichiarazione', licenza='CC0 (PeriodO)', prova=pid, filo=None))
                    ent['autorita:periodo:' + aid] = ('autorita', tit, None, {'periodo': aid})
    return a_out


def problemi(a):
    p = [f'manca {c}' for c in comune.CAMPI_ASSERZIONE if not a.get(c)]
    if a.get('grado') and not comune.grado_valido(a['dominio'], a['grado']):
        p.append(f"grado {a['grado']!r} fuori da {a['dominio']}")
    if not (a.get('oggetto') or a.get('valore')):
        p.append('né oggetto né valore')
    return p + M.problemi_modello(a)


def costruisci(fili):
    DB.parent.mkdir(exist_ok=True)
    if DB.exists():
        DB.unlink()
    db = sqlite3.connect(DB)
    db.executescript(SCHEMA)
    ent, tutte, errori = {}, [], Counter()
    for n in fili:
        r = F.costruisci(n)
        ent['filo:' + n] = ('filo', r['cfg']['titolo'], None, {})
        for k, l in r['luoghi'].items():
            ent.setdefault(luogo_id(k), ('luogo', l.get('nome'), l.get('qid') or None,
                                         {c: l.get(c) for c in ('lat', 'lon', 'precisione', 'metodo')}))
        for o in r['opere']:
            ent['oggetto:' + o['id']] = ('oggetto', o['titolo'], o.get('wikidata') or None, {'url': o['url']})
            c, cq = o.get('_custode') or (None, None)
            if c:
                ent.setdefault('gruppo:' + c, ('gruppo', c, cq, {'ruolo': 'istituzione custode'}))
            for a in asserzioni_pezzo(o, n):
                for p in problemi(a):
                    errori[p] += 1
                tutte.append(dict(a, filo=n))
    d = definizioni_periodo(ent)
    for a in d:
        for p in problemi(a):
            errori[p] += 1
    tutte += d
    concetti = V.vocabolario('concetto')[0]
    for e in {a['oggetto'] for a in tutte if (a.get('oggetto') or '').startswith(('materiale:', 'tipo:Q'))} - set(ent):
        tipo, q = e.split(':', 1)
        ent[e] = (tipo, V.etichetta('concetto', q, ('it', 'en')), q, {'aat': concetti[q]['aat']})
    voci = V.vocabolario('luogo')[0]
    for e in {a['oggetto'] for a in tutte if (a.get('oggetto') or '').startswith('luogo:')} - set(ent):
        q = e[6:]
        v = voci.get(q.split(':')[-1], {})
        ent[e] = ('luogo', L.etichetta(q), None if q.startswith('territorio:') else (q if q.startswith('Q') else None),
                  {'lat': v.get('lat'), 'lon': v.get('lon'), 'territorio_attuale': q.startswith('territorio:')})
    for f in {a['fonte'] for a in tutte}:
        ent['fonte:' + f] = ('fonte', f, None, {})
    voc, _ = PER.vocabolario()
    for q in {x['oggetto'][8:] for x in tutte if (x.get('oggetto') or '').startswith('periodo:')} | {x['soggetto'][8:] for x in tutte if x['soggetto'].startswith('periodo:')}:
        p = voc[q]
        ent['periodo:' + q] = ('periodo', PER.etichetta(q), q, {'inizio': p['inizio'], 'fine': p['fine'], 'classi': p['classi'],
                                                              'lingue': sorted(p['etichette'])})
    db.executemany('insert into entita values (?,?,?,?,?)', [(k, t, nm, q, json.dumps(d, ensure_ascii=False)) for k, (t, nm, q, d) in ent.items()])
    cols = ('soggetto', 'relazione', 'oggetto', 'valore', 'fonte', 'metodo', 'grado', 'dominio', 'licenza', 'prova', 'filo')
    db.executemany(f'insert into asserzioni values ({",".join("?" * len(cols))})', [tuple(a.get(c) for c in cols) for a in tutte])
    db.commit()
    riepilogo(db, errori)
    return db, errori


def riepilogo(db, errori):
    q = lambda sql: db.execute(sql).fetchall()
    righe = ['# Archivio delle asserzioni — riepilogo', '',
             'Rigenerato da `python3 -m armoni.asserzioni`. L\'archivio completo è `out/armoni.sqlite` (si rigenera).', '',
             f"Entità: {q('select count(*) from entita')[0][0]} · asserzioni: {q('select count(*) from asserzioni')[0][0]} · "
             f"asserzioni fuori dall'accordo (comune.py): {sum(errori.values())}", '',
             '| entità | quante |', '| --- | ---: |'] + [f'| {t} | {n} |' for t, n in q('select tipo, count(*) from entita group by tipo order by 2 desc')]
    righe += ['', '| relazione | grado | asserzioni |', '| --- | --- | ---: |']
    righe += [f'| {r} | {g} | {n} |' for r, g, n in q('select relazione, grado, count(*) from asserzioni group by 1,2 order by 1, 3 desc')]
    righe += ['', '## Che cosa i cataloghi dichiarano, e quanto la base collega', '',
              'I periodi scritti dai cataloghi si collegano ai concetti di periodo (riconosciuti in qualunque lingua fra le etichette di Wikidata); quelli non riconosciuti restano testo, con il motivo. Gli artefici sono ancora testo: il prossimo ponte, attraverso il motore delle identità.', '',
              '| relazione | collegate a un\'entità | solo testo | pezzi |', '| --- | ---: | ---: | ---: |']
    righe += [f'| {r} | {c} | {t} | {n} |' for r, c, t, n in q("select relazione, sum(oggetto is not null), sum(oggetto is null), count(distinct soggetto) from asserzioni where relazione in ('produzione.periodo','produzione.artefice') group by 1")]
    n_per = q("select count(distinct oggetto) from asserzioni where relazione='produzione.periodo' and oggetto is not null")[0][0]
    n_pez = q("select count(distinct soggetto) from asserzioni where relazione='produzione.periodo' and oggetto is not null")[0][0]
    n_def = q("select count(*) from asserzioni where relazione='periodo.definizione'")[0][0]
    tab = q("select a.oggetto, e.nome, count(distinct a.soggetto), (select count(*) from asserzioni d where d.soggetto=a.oggetto and d.relazione='periodo.definizione') "
            "from asserzioni a join entita e on e.id=a.oggetto where a.relazione='produzione.periodo' group by a.oggetto order by 3 desc limit 25")
    righe += ['', '## Periodi', '',
              f'Periodi citati dai cataloghi e riconosciuti: {n_per} · pezzi con almeno un periodo collegato: {n_pez} · '
              f'definizioni PeriodO collegate a un periodo: {n_def}', '',
              '| periodo | pezzi | definizioni PeriodO |', '| --- | ---: | ---: |']
    righe += [f'| {n} ({o[8:]}) | {k} | {d} |' for o, n, k, d in tab]
    if errori:
        righe += ['', '## Fuori accordo', ''] + [f'- {k}: {v}' for k, v in errori.most_common()]
    (RADICE / 'out/asserzioni.md').write_text('\n'.join(righe) + '\n', encoding='utf-8')
    print('\n'.join(righe))


if __name__ == '__main__':
    sys.path.insert(0, str(ATLANTE / 'src'))
    costruisci(sys.argv[1:] or ['blu', 'lacca'])
