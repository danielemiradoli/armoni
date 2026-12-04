"""Riepilogo di affidabilita' dell'atlante: dove i dati reggono e dove no, per regione e secolo.

Per ogni cella regione x secolo: quanti pezzi, quota documentata (il record nomina il blu),
quota localizzata per citta', quota con attribuzione dichiarata incerta; accanto, i conteggi
aggregati del V&A e le asserzioni bibliografiche. A parte: pezzi senza luogo e senza data.
Il secolo e' quello del punto medio dell'intervallo di datazione.
Regione: dal paese (P17 su Wikidata, data/paesi_luoghi.csv); i tre luoghi senza P17 sono assegnati qui.
Uscite: out/qualita.md, web/qualita.json."""
import csv, json, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent))
import comune  # noqa: E402
REGIONE_PAESE = {
    "People's Republic of China": 'Cina', 'Taiwan': 'Cina', 'Japan': 'Giappone', 'Empire of Japan': 'Giappone',
    'Joseon': 'Corea', 'Goryeo': 'Corea', 'Korean Empire': 'Corea', 'Later Silla': 'Corea',
    'South Korea': 'Corea', 'North Korea': 'Corea',
    'Ancient Rome': 'Anatolia e Mediterraneo',
    'Later Three Kingdoms': 'Corea', 'Three Kingdoms of Korea': 'Corea', 'Vietnam': 'Sud-est asiatico',
    'Thailand': 'Sud-est asiatico', 'Myanmar': 'Sud-est asiatico', 'Indonesia': 'Sud-est asiatico', 'Philippines': 'Sud-est asiatico',
    'Iran': 'Iran e Asia centrale', 'Iraq': 'Iran e Asia centrale', 'Uzbekistan': 'Iran e Asia centrale', 'Afghanistan': 'Iran e Asia centrale',
    'Azerbaijan': 'Iran e Asia centrale', 'India': 'Asia meridionale', 'Pakistan': 'Asia meridionale',
    'Turkey': 'Anatolia e Mediterraneo', 'Syria': 'Anatolia e Mediterraneo', 'Egypt': 'Anatolia e Mediterraneo',
    'Morocco': 'Africa', 'Tunisia': 'Africa', 'Nigeria': 'Africa', 'Mexico': 'Americhe', 'United States': 'Americhe', 'Brazil': 'Americhe'}
EUROPA = {'Austria', 'Belgium', 'Denmark', 'Kingdom of Denmark', 'France', 'Germany', 'Ireland', 'Italy', 'Netherlands',
          'Kingdom of the Netherlands', 'Norway', 'Poland', 'Portugal', 'Russia', 'Spain', 'Sweden', 'United Kingdom',
          'Switzerland', 'Hungary', 'Czech Republic'}
SENZA_P17 = {'Q46': 'Europa', 'Q9903': 'Cina', 'Q29520': 'Cina'}  # Europa, dinastia Ming, Cina (regione storica)
REGIONI = ['Cina', 'Corea', 'Giappone', 'Sud-est asiatico', 'Iran e Asia centrale', 'Asia meridionale',
           'Anatolia e Mediterraneo', 'Africa', 'Europa', 'Americhe']
SECOLI = list(range(800, 2000, 100))


def regioni_per_qid():
    out = dict(SENZA_P17)
    for r in csv.DictReader(open(ROOT / 'data/paesi_luoghi.csv', encoding='utf-8')):
        q = r['item'].rsplit('/', 1)[-1]
        p = r['paeseLabel']
        reg = 'Europa' if p in EUROPA else REGIONE_PAESE.get(p)
        if reg and q not in out:
            out[q] = reg
    return out


def regola_date():
    """La regola che dice se una datazione colloca un pezzo nel tempo, con i suoi
    numeri. Sta in `comune.py`, non qui: la usano anche la base e le altre pagine.

    CAMBIATA IL 4/12/2026 (decisione di Daniele). Prima era una soglia fissa di
    sessant'anni per tutti. Ma sessant'anni su un pezzo del 1750 sono una datazione
    stretta, e su uno del 3000 a.C. sono una precisione che nessuno ha: con
    l'archeologia nella base, una soglia sola scartava quasi tutto l'antico e teneva
    quasi tutto il moderno. Ora l'incertezza ammessa e' il piu' grande fra sessant'anni
    e un decimo della distanza fra il pezzo e il 2000.
    """
    return {'minimo': comune.DATA_PRECISA_MIN, 'quota': comune.DATA_PRECISA_QUOTA,
            'riferimento': comune.DATA_PRECISA_RIFERIMENTO}


def main():
    reg_q = regioni_per_qid()
    luoghi = {l['id']: l for l in json.load(open(ROOT / 'web/luoghi.json', encoding='utf-8'))}
    opere = json.load(open(ROOT / 'web/opere.json', encoding='utf-8'))
    celle = defaultdict(lambda: {'n': 0, 'doc': 0, 'citta': 0, 'incerta': 0, 'vam': 0.0})
    larghe = Counter()
    # I pezzi che un secolo non colloca non sono pezzi senza data: quasi sempre la fonte
    # ha dato il nome di un periodo. Qui si contano per periodo dichiarato, cosi' tornano
    # leggibili invece di restare un numero in fondo alla riga.
    per_periodo = defaultdict(lambda: {'pezzi': 0, 'regioni': Counter()})
    senza_periodo = Counter()
    descrizioni = json.load(open(ROOT / 'web/periodi_base.json', encoding='utf-8'))
    fuori = {'senza luogo': 0, 'di cui con luogo dedotto': 0, 'senza data': 0, 'regione non determinata': 0,
             'luogo senza coordinate': 0, 'fuori scala (prima dell\'800)': 0}
    # LE DATAZIONI LARGHE NON ENTRANO IN UN SECOLO (decisione di Daniele, 4/12/2026).
    #
    # Il secolo di una cella e' quello del punto medio. Finche' la datazione e'
    # stretta, il punto medio e' una buona approssimazione; quando e' larga non lo e'
    # piu': 4.013 pezzi dei musei coreani sono datati 1392-1897, cioe' la dinastia
    # Joseon per intero, e il punto medio li metteva tutti nel Seicento. Non e' una
    # datazione imprecisa, e' il nome di un periodo scritto nella casella della data.
    #
    # Ora un pezzo entra in un secolo solo se la sua datazione e' abbastanza stretta
    # da collocarlo; gli altri si contano in una colonna loro, regione per regione.
    # La regola e' quella di `comune.py` (data_precisa), la stessa che usano la base e
    # le altre pagine: una regola sola, scritta in un posto solo.
    regola = regola_date()
    for o in opere:
        if o['inizio'] is None:
            fuori['senza data'] += 1
            continue
        if not o['origine']:
            fuori['senza luogo'] += 1
            fuori['di cui con luogo dedotto'] += bool(o.get('origine_dedotta'))
            continue
        # Un luogo senza coordinate non entra in luoghi.json (lo dichiara la base):
        # il pezzo ha un'origine che qui non si trova, e si conta a parte invece di
        # fermare il programma con un KeyError.
        l = luoghi.get(o['origine'])
        if l is None:
            fuori['luogo senza coordinate'] += 1
            continue
        # «territorio:Q17» e «Q17» sono lo stesso posto: il territorio del Giappone e
        # il Giappone. La tabella delle regioni e' per identificativo Wikidata, quindi
        # il prefisso si toglie. Senza, 603 pezzi giapponesi finivano fra quelli di
        # regione non determinata.
        reg = reg_q.get(str(l['qid']).split(':')[-1])
        if not reg:
            fuori['regione non determinata'] += 1
            continue
        if not comune.data_precisa(o['inizio'], o['fine']):
            larghe[reg] += 1
            noti = [q for q in (o.get('periodi') or []) if q in descrizioni]
            if noti:
                for q in noti:
                    per_periodo[q]['pezzi'] += 1
                    per_periodo[q]['regioni'][reg] += 1
            else:
                senza_periodo[reg] += 1
            continue
        sec = (o['inizio'] + o['fine']) // 2 // 100 * 100
        if sec < 800:
            fuori['fuori scala (prima dell\'800)'] += 1
            continue
        c = celle[(reg, min(sec, 1900))]
        c['n'] += 1
        c['doc'] += o['grado'] == 'documentato'
        c['citta'] += l['precisione'] == 'citta'
        c['incerta'] += bool(o['origine_incerta'])
    vam = json.load(open(ROOT / 'web/densita_vam.json', encoding='utf-8'))
    vq = {l['id']: l['qid'] for l in vam['luoghi']}
    for k in vam['celle']:
        reg = reg_q.get(str(vq.get(k['l'])).split(':')[-1])
        if reg and 800 <= k['d'] < 2000:
            celle[(reg, k['d'] // 100 * 100)]['vam'] += k['n']
    let = json.load(open(ROOT / 'web/letteratura.json', encoding='utf-8'))
    n_let = len(let['asserzioni'])

    tab = [{'r': r, 's': s, **{k: (round(v, 1) if k == 'vam' else v) for k, v in celle[(r, s)].items()}}
           for r in REGIONI for s in SECOLI if (r, s) in celle]
    mancanti = list(csv.DictReader(open(ROOT / 'data/fonti_mancanti.csv', encoding='utf-8')))
    periodi = sorted(({'q': q, 'nome': descrizioni[q]['n'], 'inizio': descrizioni[q]['a'],
                       'fine': descrizioni[q]['b'], 'pezzi': v['pezzi'],
                       'regioni': dict(v['regioni'])} for q, v in per_periodo.items()),
                     key=lambda x: -x['pezzi'])
    json.dump({'celle': tab, 'fuori': fuori, 'letteratura': n_let, 'regioni': REGIONI, 'secoli': SECOLI,
               'larghe': dict(larghe), 'regola_date': regola, 'periodi_larghe': periodi,
               'senza_periodo': dict(senza_periodo), 'mancanti': mancanti},
              open(ROOT / 'web/qualita.json', 'w', encoding='utf-8'), ensure_ascii=False)

    righe = ['# Affidabilità dell\'atlante per regione e secolo', '',
             'Rigenerato da `src/qualita.py`. Cella: pezzi · % documentati (blu nel record) · % localizzati per città. '
             f'Secolo del punto medio della datazione; regione dal paese su Wikidata (P17). '
             f'Un pezzo entra in un secolo solo se la sua datazione lo colloca: l\'incertezza ammessa e\' '
             f'il piu\' grande fra {regola["minimo"]} anni e un decimo della distanza dal {regola["riferimento"]} '
             f'(per il 1750 bastano {regola["minimo"]} anni, per il 3000 a.C. ne servono 500). '
             f'Gli altri stanno nell\'ultima colonna.', '',
             '| regione | ' + ' | '.join(f'{s}' for s in SECOLI) + ' | datazione larga |',
             '| --- |' + ' ---: |' * (len(SECOLI) + 1)]
    for r in REGIONI:
        cel = []
        for s in SECOLI:
            c = celle.get((r, s))
            cel.append(f'{c["n"]} · {round(100 * c["doc"] / c["n"])}% · {round(100 * c["citta"] / c["n"])}%' if c and c['n'] else '—')
        righe.append(f'| {r} | ' + ' | '.join(cel) + f' | {larghe.get(r, 0) or "—"} |')
    dentro = sum(c['n'] for c in celle.values())
    tot_l = sum(larghe.values())
    righe += ['', f'Collocati in un secolo: {dentro} pezzi. Con una datazione che non li colloca: '
              f'{tot_l}, nell\'ultima colonna. Non sono pezzi senza data: la fonte spesso da\' il nome di un '
              f'periodo — 4.013 pezzi coreani sono datati 1392-1897, cioe\' la dinastia Joseon per intero — '
              f'e un periodo non si schiaccia su un secolo.',
              '', '## Le datazioni larghe, per periodo dichiarato', '',
              f'Dei {tot_l} pezzi con una datazione larga, {sum(p["pezzi"] for p in periodi)} portano il nome di '
              f'un periodo che ArMoni conosce; {sum(senza_periodo.values())} no, e di quelli la fonte da\' solo '
              f'un intervallo lungo.', '',
              '| periodo | anni | pezzi |', '| --- | ---: | ---: |']
    righe += [f'| {p["nome"]} | {p["inizio"]}-{p["fine"]} | {p["pezzi"]} |' for p in periodi[:15]]
    righe += ['',
              '', 'Fuori dalla tabella: ' + ', '.join(f'{k} {v}' for k, v in fuori.items()) + '.',
              f'Asserzioni bibliografiche (consumo): {n_let}, in `data/letteratura.csv`.']
    righe += ['', '## Fonti cercate e non raggiunte', ''] + [f'- **{m["fonte"]}** ({m["regione"]}, {m["ultimo_tentativo"]}): {m["esito"]}. Ripiego: {m["ripiego_misurato"]}. Prossimo passo: {m["prossimo_passo"]}.' for m in mancanti]
    (ROOT / 'out/qualita.md').write_text('\n'.join(righe) + '\n', encoding='utf-8')
    print('\n'.join(righe))


if __name__ == '__main__':
    main()
