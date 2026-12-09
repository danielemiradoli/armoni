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
from . import fonti as Fonti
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
                         licenza text not null, prova text, filo text, prelievo text);
create index a_s on asserzioni(soggetto); create index a_o on asserzioni(oggetto); create index a_r on asserzioni(relazione);
'''
# datazioni che il catalogo non scrive in anni: le ricava ArMoni (epoca → anni, secolo → anni)


IMMAGINI = {'Q110910970', 'Q56055236'}  # opera visuale; stampa fotografica (su Wikidata non sta sotto opera visuale)


@lru_cache(None)
def ambigui():
    f = RADICE / 'armoni/dati/concetti_ambigui.json'
    return json.load(open(f, encoding='utf-8'))['concetti'] if f.exists() else {}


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


DATA_DEDOTTA = re.compile(r'\((?:epoca \(Wikidata\)|secolo|secolo ∩ epoca)\)$')


def asserzioni_pezzo(o, nome_filo):
    s, fonte, lic = 'oggetto:' + o['id'], o['fonte'], o['licenza']
    dich = o.get('_dichiarati', {})
    a = [dict(soggetto=s, relazione='membro_di', oggetto='filo:' + nome_filo, fonte=fonte, metodo=o['criterio'],
              grado=o['grado'], dominio='atlante/appartenenza', licenza=lic,
              prova=(re.search(r'«(.+?)»', o['criterio']) or [None, None])[1])]
    D = lambda rel, grado, metodo, oggetto=None, valore=None, prova=None, licenza=None: a.append(dict(
        soggetto=s, relazione=rel, oggetto=oggetto, valore=valore, fonte=fonte, metodo=metodo, grado=grado,
        dominio='nucleo/dichiarazione', licenza=licenza or lic, prova=prova))
    # il luogo di produzione è un territorio, compatibile con le date (armoni/luoghi.py)
    testo = o.get('_luogo_testo', o.get('cultura')) or ''
    trovati = [(f, q, m) for f, q, m in L.luoghi_di_produzione(testo, o['inizio'], o['fine']) if q]
    per_luogo = {}
    for f, q, m in trovati:  # un'asserzione per luogo, con tutti i frammenti che la sostengono (한국 e 조선 → Corea)
        per_luogo.setdefault(q, []).append(f'«{f}»: {m}')
    for q, motivi in per_luogo.items():
        D('produzione.luogo', 'dichiarato', 'luogo scritto nel catalogo (' + '; '.join(motivi) + ')', oggetto='luogo:' + q,
          prova=testo[:200] or None)
    # senza un luogo scritto, la nazionalità dell'artefice dichiarata dalla fonte indica un luogo probabile: dedotto
    if not trovati and o.get('_nazionalita'):
        naz = [(f, q, m) for f, q, m in L.luoghi_di_produzione(o['_nazionalita'], o['inizio'], o['fine']) if q]
        for f, q, m in naz:
            D('produzione.luogo', 'dedotto', f'luogo ricavato dalla nazionalità dell\'artefice scritta dal catalogo («{f}»), '
              f'{m}; un\'opera può essere fatta altrove', oggetto='luogo:' + q, prova=o['_nazionalita'][:200])
        trovati = naz
    # il luogo strutturato della fonte, o quello del gazzettiere del filo (ripiego): il motore del filo l'ha già
    # riconosciuto con le regole della base (filo.origine)
    # il luogo di ritrovamento (scavo, rinvenimento) è un'asserzione a sé, distinta dalla produzione
    rtesto, rcontesto = o.get('_ritrovamento') or ('', '')
    rtrovati = [(f, q, m) for f, q, m in L.luoghi_di_ritrovamento(rtesto) if q] if rtesto else []
    for q in dict.fromkeys(q for _, q, _ in rtrovati):
        D('ritrovamento.luogo', 'dichiarato', 'luogo di ritrovamento scritto nel catalogo', oggetto='luogo:' + q, prova=rtesto[:200])
    if rtesto and not rtrovati:  # la base non riconosce il luogo: resta il testo della fonte
        D('ritrovamento.luogo', 'dichiarato', 'luogo di ritrovamento scritto nel catalogo, non riconosciuto fra i luoghi', valore=rtesto[:200],
          prova=rtesto[:200])
    if rcontesto:
        D('ritrovamento.contesto', 'dichiarato', 'contesto del ritrovamento (campagna di scavo) scritto nel catalogo',
          valore=rcontesto[:300], prova=rcontesto[:300])
    if not trovati and o.get('origine'):
        ricavato = (o.get('origine_metodo') or '').startswith('ricavato')
        D('produzione.luogo', 'dedotto' if ricavato else 'dichiarato', o.get('origine_metodo') or 'luogo dichiarato dalla fonte',
          oggetto='luogo:' + o['origine'], prova=(rtesto if ricavato else testo)[:200] or None)
    elif not trovati and o.get('origine_dedotta'):
        D('produzione.luogo', 'dedotto', o.get('criterio_luogo', ''), oggetto='luogo:' + o['origine_dedotta'])
    if o['inizio'] is not None:
        ded = bool(DATA_DEDOTTA.search(o['data_testo'] or '')) or 'convenzional' in o['criterio']
        D('produzione.data', 'dedotto' if ded else 'dichiarato',
          'anni ricavati dall\'epoca o dal secolo nominati dalla scheda' if ded else 'anni scritti dal catalogo',
          valore=f"{o['inizio']}/{o['fine']}", prova=o['data_testo'] or None)
    if o.get('_metodo_datazione') and o['inizio'] is not None:
        _, qm, _ = next(iter(V.trova(o['_metodo_datazione'], 'concetto')), (None, None, None))
        D('produzione.data.metodo', 'dichiarato', 'metodo di datazione scritto nel testo della data', oggetto='tipo:' + qm if qm else None,
          valore=o['_metodo_datazione'], prova=o['data_testo'] or None)
    iurl, ilic, _ = o.get('_immagine') or ('', '', '')
    if iurl and ilic:
        D('immagine', 'dichiarato', 'indirizzo della fotografia nella fonte', valore=iurl, prova=iurl, licenza=ilic)
        D('immagine.licenza', 'dichiarato', 'licenza della fotografia dichiarata dalla fonte, distinta da quella dei metadati',
          valore=ilic, prova=ilic, licenza=ilic)
    custode, cq = o.get('_custode') or (None, None)
    if custode:  # la stessa istituzione nominata in lingue diverse è una sola, se la fonte ne dà il QID
        D('custode', 'dichiarato', 'istituzione che conserva il pezzo, come la nomina la fonte', oggetto='gruppo:' + (cq or custode),
          prova=custode)
    # lo stato di allora, per ogni luogo preciso (armoni/luoghi.py, stato_allora)
    for l in sorted({x['oggetto'][6:] for x in a if x['relazione'] == 'produzione.luogo'}):
        q, metodo, licenza, valore = L.stato_allora(l, o['inizio'], o['fine'])
        if q or valore:
            D('produzione.stato_allora', 'dedotto', metodo, oggetto='luogo:' + q if q else None, valore=valore, licenza=licenza)
    if o['mercato']:
        D('mercato_destinazione', 'dichiarato', 'mercato di destinazione scritto nel catalogo («for the … market»)',
          oggetto='luogo:' + o['mercato'], prova=o['cultura'][:200])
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
            nota = ''
            if {'materiale', 'tecnica'} <= amb:  # Wikidata lo mette sotto tutte e due: si decide con regole dichiarate
                dec = ambigui().get(q, {'ambito': None, 'regola': 4})
                if not dec['ambito']:
                    continue  # regola 4: non si decide, il testo della fonte resta nella prova delle altre asserzioni
                amb = {dec['ambito']}
                nota = f"; Wikidata lo pone sia fra i materiali sia fra le tecniche: {dec['ambito']} per la regola {dec['regola']} " \
                       '(armoni/scarica_vocabolari.py, ambigui)'
            rel, ent = ('materiale', 'materiale:') if 'materiale' in amb else ('produzione.tecnica', 'tipo:')
            D(rel, 'dichiarato', f'«{f}» scritto nel campo materia e tecnica del catalogo, riconosciuto fra i concetti '
              'Getty AAT' + nota, oggetto=ent + q, prova=materia[:200])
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
    ent, errori = {}, Counter()
    cols = ('soggetto', 'relazione', 'oggetto', 'valore', 'fonte', 'metodo', 'grado', 'dominio', 'licenza', 'prova', 'filo',
            'prelievo')
    # la data in cui i dati della fonte sono stati scaricati (armoni/fonti, data_prelievo): vale anche per ciò che ArMoni
    # ne ricava. Le asserzioni che non vengono da un lettore (le definizioni dei periodi, dai vocabolari) non l'hanno
    prelievi = {f: Fonti.data_prelievo(f) for f in Fonti.LETTORI}
    citati, fonti, lotto = set(), set(), []
    def scrivi(asserzioni):  # le asserzioni vanno nell'archivio a lotti: per le collezioni intere non stanno in memoria
        for a in asserzioni:
            for p in problemi(a):
                errori[p] += 1
            if a.get('oggetto'):
                citati.add(a['oggetto'])
            if a['soggetto'].startswith('periodo:'):
                citati.add(a['soggetto'])
            fonti.add(a['fonte'])
            a.setdefault('prelievo', prelievi.get(a['fonte']))
            lotto.append(tuple(a.get(c) for c in cols))
        if len(lotto) >= 50000 or not asserzioni:
            db.executemany(f'insert into asserzioni values ({",".join("?" * len(cols))})', lotto)
            lotto.clear()
    visti = set()
    for n in fili:
        r = F.costruisci(n)
        ESCLUSI.update({k: v for k, v in r['esclusi'].items() if k.startswith('resti umani')})
        collezione = r['cfg'].get('collezione', False)
        if not collezione:
            ent['filo:' + n] = ('filo', r['cfg']['titolo'], None, {})
        for k, l in r['luoghi'].items():
            ent.setdefault('luogo:' + k, ('luogo', l.get('nome'), l.get('qid') or None,
                                         {c: l.get(c) for c in ('lat', 'lon', 'precisione', 'metodo', 'sito_archeologico')}))
        for o in r['opere']:
            a = asserzioni_pezzo(o, n)
            # un pezzo già descritto da un altro filo: qui conta solo l'appartenenza; una collezione intera non è un filo
            # e non dà appartenenza
            if o['id'] in visti:
                a = [x for x in a if x['relazione'] == 'membro_di']
            if collezione:
                a = [x for x in a if x['relazione'] != 'membro_di']
            visti.add(o['id'])
            ent['oggetto:' + o['id']] = ('oggetto', o['titolo'], o.get('wikidata') or None, {'url': o['url']})
            c, cq = o.get('_custode') or (None, None)
            if c:
                # il nome: quello italiano di Wikidata per i musei che i lettori conoscono, altrimenti quello della fonte
                nome = L.scheda(cq)['nome'] if cq in L._sedi() else c
                ent.setdefault('gruppo:' + (cq or c), ('gruppo', nome, cq, {'ruolo': 'istituzione custode',
                                                                       'sede': o.get('sede')}))  # il luogo della sede (QID)
            scrivi([dict(x, filo=n) for x in a])
        del r
    d = definizioni_periodo(ent)
    scrivi([dict(x, filo=None) for x in d])
    scrivi([])
    concetti = V.vocabolario('concetto')[0]
    for e in {x for x in citati if x.startswith(('materiale:', 'tipo:Q'))} - set(ent):
        tipo, q = e.split(':', 1)
        ent[e] = (tipo, V.etichetta('concetto', q, ('it', 'en')), q, {'aat': concetti[q]['aat']})
    voci = V.vocabolario('luogo')[0]
    for e in {x for x in citati if x.startswith('luogo:')} - set(ent):
        q = e[6:]
        v = voci.get(q.split(':')[-1], {})
        ent[e] = ('luogo', L.etichetta(q), None if q.startswith('territorio:') else (q if q.startswith('Q') else None),
                  {'lat': v.get('lat'), 'lon': v.get('lon'), 'territorio_attuale': q.startswith('territorio:')})
    for f in fonti:
        ent['fonte:' + f] = ('fonte', f, None, {})
    voc, _ = PER.vocabolario()
    for q in {x[8:] for x in citati if x.startswith('periodo:')}:
        p = voc[q]
        ent['periodo:' + q] = ('periodo', PER.etichetta(q), q, {'inizio': p['inizio'], 'fine': p['fine'], 'classi': p['classi'],
                                                              'lingue': sorted(p['etichette'])})
    db.executemany('insert into entita values (?,?,?,?,?)', [(k, t, nm, q, json.dumps(d, ensure_ascii=False)) for k, (t, nm, q, d) in ent.items()])
    db.commit()
    riepilogo(db, errori)
    return db, errori


ESCLUSI = Counter()  # i pezzi che non entrano nelle schede per una regola della base, contati


def riepilogo(db, errori):
    q = lambda sql: db.execute(sql).fetchall()
    righe = ['# Archivio delle asserzioni — riepilogo', '',
             'Rigenerato da `python3 -m armoni.asserzioni`. L\'archivio completo è `out/armoni.sqlite` (si rigenera).', '',
             f"Entità: {q('select count(*) from entita')[0][0]} · asserzioni: {q('select count(*) from asserzioni')[0][0]} · "
             f"asserzioni fuori dall'accordo (comune.py): {sum(errori.values())}", '',
             '| entità | quante |', '| --- | ---: |'] + [f'| {t} | {n} |' for t, n in q('select tipo, count(*) from entita group by tipo order by 2 desc')]
    righe += ['', 'Pezzi che non entrano nelle schede, solo contati: ' +
              ('; '.join(f'{k}: {v}' for k, v in sorted(ESCLUSI.items())) or 'nessuno') + '.']
    righe += ['', '| relazione | grado | asserzioni |', '| --- | --- | ---: |']
    righe += [f'| {r} | {g} | {n} |' for r, g, n in q('select relazione, grado, count(*) from asserzioni group by 1,2 order by 1, 3 desc')]
    from . import immagini as I
    righe += I.equilibrio(db)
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
