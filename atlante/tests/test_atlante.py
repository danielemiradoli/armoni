"""Guardie sul filo, e sull-accordo fra i moduli.

Eseguire dopo src/build.py, in uno dei due modi - entrambi validi:
    python3 -m pytest atlante/tests
    python3 atlante/tests/test_atlante.py

Il secondo modo prima definiva i test senza eseguirne nessuno e usciva 0:
un-invocazione sbagliata dava verde silenzioso, che e- la classe di errore
che questo progetto passa il tempo a cercare. Il runner in fondo al file la
rende impossibile."""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OPERE = json.load(open(ROOT / 'web/opere.json', encoding='utf-8'))
LUOGHI = {r['id']: r for r in csv.DictReader(open(ROOT / 'data/luoghi.csv', encoding='utf-8'))}
# I luoghi come l'atlante li pubblica, cioe' come li da' la base: la chiave e'
# l'identificativo Wikidata, e dentro c'e' il nome italiano. Diverso da LUOGHI, che
# e' il gazzettiere, cioe' l'elenco di nomi che resta come ripiego.
LUOGHI_WEB = {l['id']: l for l in json.load(open(ROOT / 'web/luoghi.json', encoding='utf-8'))}


def test_nessun_tessile():
    # 'Tile' prendeva 'Textiles': i tessili blu e bianchi non sono ceramica
    # (sul materiale, non sul titolo: 'Dish with ... Textile Curtains' e' un piatto)
    assert not [o for o in OPERE if re.search(r'\b(silk|cotton|linen|wool)\b', o['tecnica'], re.I)]


def test_luoghi_omonimi_nel_paese_giusto():
    # il criterio 'piu' sitelinks' metteva Worcester, Chelsea e Bow negli Stati Uniti
    for k in ('Worcester', 'Chelsea', 'Bow'):
        assert -3 < float(LUOGHI[k]['lon']) < 0.5 and 51 < float(LUOGHI[k]['lat']) < 53, k
    # le fornaci reali coreane sono a Gwangju nel Gyeonggi, non a Gwangju nel Jeolla
    assert LUOGHI['Gwangju']['qid'] == 'Q42069'


def test_documentato_solo_con_blu_nel_testo():
    for o in OPERE:
        if o['fonte'] != 'colbase':
            assert (o['grado'] == 'documentato') == o['criterio'].startswith('blu dichiarato'), o['id']


def test_intervalli_validi():
    assert all(o['inizio'] <= o['fine'] for o in OPERE if o['inizio'] is not None)


def test_incertezza_conservata():
    o = [o for o in OPERE if 'possibly Valencia or Talavera' in o['cultura']]
    assert all(x['origine_incerta'] for x in o)


def test_nessuna_talavera_precolombiana():
    assert not [o for o in OPERE if o['grado'] == 'ipotetico' and 'Talavera' in o['criterio'] and o['inizio'] < 1500]


def test_mercato_non_inventato():
    # un mercato si emette solo se il catalogo scrive 'for ... market'
    for o in OPERE:
        if o['mercato']:
            assert re.search(r'market', o['cultura'], re.I), o['id']


def test_cina_per_portogallo():
    """Il catalogo scrive «Chinese, for Portuguese market»: l'origine e' la Cina e il
    mercato il Portogallo. Da quando i luoghi vengono dalla base, un'opera porta
    l'identificativo del luogo e non il suo nome, quindi il controllo passa per
    luoghi.json: quello che deve restare vero e' il nome, non la forma dell'id."""
    o = [o for o in OPERE if o['cultura'] == 'Chinese, for Portuguese market']
    assert o
    for x in o:
        assert LUOGHI_WEB[x['origine']]['nome'].startswith('Cina'), LUOGHI_WEB[x['origine']]['nome']
        assert LUOGHI_WEB[x['mercato']]['nome'].startswith('Portogallo'), LUOGHI_WEB[x['mercato']]['nome']


WD = [o for o in OPERE if o['fonte'] == 'wd']


def test_azulejo_non_e_azul():
    # 'azulejo' contiene 'azul' ma significa piastrella: senza blu dichiarato resta ipotetico
    az = [o for o in WD if 'azulejo' in o['titolo'].lower()]
    assert az and all(o['grado'] == 'ipotetico' for o in az)


def test_monocromi_esclusi():
    assert not [o for o in WD if re.search(r'sky blue glaze|cobalt blue glaze', o['titolo'] + o['tecnica'], re.I)
                and not re.search(r'underglaze', o['titolo'] + o['tecnica'], re.I)]


def test_secolo_ambiguo_tiene_entrambe_le_letture():
    import sys; sys.path.insert(0, str(ROOT / 'src'))
    from build import intervallo_wd
    assert intervallo_wd('+1800-00-00T00:00:00Z', '7', '', '') [:2] == (1701, 1900)


def test_date_vam():
    import sys; sys.path.insert(0, str(ROOT / 'src'))
    from densita_vam import intervallo
    assert intervallo('ca. 1760-65') == (1755, 1770)
    assert intervallo('mid 18th century') == (1733, 1766)
    assert intervallo('17th-18th century') == (1600, 1799)
    assert intervallo('200 BC') is None


def test_vam_solo_conteggi():
    # condizioni V&A: nessuna scheda, titolo o numero d'inventario nella pagina pubblicata
    v = json.load(open(ROOT / 'web/densita_vam.json', encoding='utf-8'))
    assert set(v['celle'][0]) == {'l', 'd', 'n'}
    testo = json.dumps(v)
    assert 'systemNumber' not in testo and 'accessionNumber' not in testo and 'primaryTitle' not in testo


CB = [o for o in OPERE if o['fonte'] == 'colbase']


def test_museo_non_e_luogo_d_origine():
    # 'Kyoto National Museum' fra i contributori faceva risultare Kyoto origine di 464 pezzi
    assert sum(o['origine'] == 'Kyoto' for o in CB) < 50


def test_donatore_non_e_paese():
    # 'Gift of Dr. Hirano Kosuke' conteneva 'iran'
    assert not [o for o in OPERE if o['origine'] == 'Iran' and 'hirano' in o['cultura'].lower()]
    import sys; sys.path.insert(0, str(ROOT / 'src'))
    from build import trova, PAESI
    assert trova(PAESI, 'Hirano') is None and trova(PAESI, 'capital') is None


def test_meiji_non_e_ming():
    import sys; sys.path.insert(0, str(ROOT / 'src'))
    from build import intervallo_cb
    per = {'Periodo Meiji': (1868, 1912), 'Dinastia Ming': (1368, 1644)}
    assert intervallo_cb(['明治時代'], per)[:2] == (1868, 1912)
    assert intervallo_cb(['明時代・17世紀'], per)[:2] == (1600, 1644)


def test_colbase_documentato_solo_dal_titolo():
    for o in CB:
        assert (o['grado'] == 'documentato') == o['criterio'].startswith('blu nel titolo'), o['id']


def test_periodo_regioni_e_autorita():
    po = json.load(open(ROOT / 'web/periodo.json', encoding='utf-8'))
    regioni = {p['r'] for p in po['periodi']}
    assert 'Corea' in regioni  # PeriodO la chiama 'Korean Peninsula'
    assert all(p['au'] in po['autorita'] for p in po['periodi'])
    assert all(10 <= p['b'] - p['a'] <= 800 for p in po['periodi'])


def test_japan_search_epoche():
    po = json.load(open(ROOT / 'web/periodo.json', encoding='utf-8'))
    jps = {p['n']: (p['a'], p['b'], p['r']) for p in po['periodi'] if p['au'] == 'jps'}
    assert jps['中世'] == (1192, 1600, 'Giappone')
    assert jps['中国・明時代'] == (1368, 1644, 'Cina')   # prefisso 中国・ -> Cina, non Giappone
    assert jps['朝鮮・李氏朝鮮時代'][2] == 'Corea'


def test_letteratura_rifiuta_numeri_senza_provenienza():
    import sys; sys.path.insert(0, str(ROOT / 'src'))
    from letteratura import valida
    siti, fonti = {'Songo Mnara': {}}, {'zhao2012': {}}
    buona = dict(sito_id='Songo Mnara', inizio='1300', fine='1500', tipo='qingbai', misura='conteggio', frammenti='10', percentuale='', base='', fonte_id='zhao2012', pagina='tab. 2', nota='')
    assert valida([buona], siti, fonti) == []
    assert valida([{**buona, 'pagina': ''}], siti, fonti)           # senza pagina
    assert valida([{**buona, 'fonte_id': 'boh'}], siti, fonti)      # fonte sconosciuta
    assert valida([{**buona, 'inizio': '1600'}], siti, fonti)       # anni invertiti
    assert valida([{**buona, 'misura': 'presenza'}], siti, fonti)    # presenza con un numero
    assert valida([{**buona, 'misura': 'presenza', 'frammenti': ''}], siti, fonti) == []


def test_qualita_conta_tutti_i_pezzi():
    """Ogni pezzo sta in una cella, nella colonna delle datazioni larghe o in una voce
    «fuori»: nessuno sparisce dal denominatore. Dal 4/12/2026 c'e' la terza strada, e
    senza questo controllo i pezzi con una datazione larga potevano uscire dal conto
    senza che niente lo dicesse."""
    q = json.load(open(ROOT / 'web/qualita.json', encoding='utf-8'))
    fuori = sum(v for k, v in q['fuori'].items() if k != 'di cui con luogo dedotto')  # sottoinsieme di 'senza luogo'
    larghe = sum(q['larghe'].values())
    assert sum(c['n'] for c in q['celle']) + larghe + fuori == len(OPERE)
    assert q['fuori']['regione non determinata'] == 0


def test_nessuna_cella_tiene_una_datazione_larga():
    """Una cella e' un secolo, e un pezzo ci entra solo se la sua datazione lo colloca
    in quel secolo. La regola e' quella di `comune.data_precisa`, non una scritta qui:
    sessant'anni per un pezzo recente, un decimo della distanza dal 2000 per uno antico.

    L'errore che chiude: 4.013 pezzi datati 1392-1897, cioe' la dinastia Joseon per
    intero, finivano nel Seicento perche' il punto medio cade li'. La cella diceva
    «Corea, 1600: 3.859» e sembrava una misura.
    """
    import sys
    sys.path.insert(0, str(ROOT.parent))
    import comune
    q = json.load(open(ROOT / 'web/qualita.json', encoding='utf-8'))
    regola = q['regola_date']
    catalogo = json.load(open(ROOT / 'web/domanda/catalogo.json', encoding='utf-8'))['parametri']
    assert (regola['minimo'], regola['quota'], regola['riferimento']) == (
        catalogo['precisa'], catalogo['precisa_quota'], catalogo['precisa_riferimento']), (
        'la regola delle date non e\' piu\' quella della base')
    assert (regola['minimo'], regola['quota'], regola['riferimento']) == (
        comune.DATA_PRECISA_MIN, comune.DATA_PRECISA_QUOTA, comune.DATA_PRECISA_RIFERIMENTO)
    luoghi = {l['id']: l for l in json.load(open(ROOT / 'web/luoghi.json', encoding='utf-8'))}
    dentro = sum(c['n'] for c in q['celle'])
    stretti = sum(1 for o in OPERE if o['origine'] in luoghi
                  and comune.data_precisa(o['inizio'], o['fine']))
    assert dentro <= stretti, f'nelle celle {dentro} pezzi, ma con datazione stretta sono {stretti}'
    assert sum(q['larghe'].values()) > 0, 'nessun pezzo con datazione larga: il conto non si fa'


def test_luogo_dedotto_non_tocca_il_dichiarato():
    """Il luogo dedotto vale solo per le schede del Museo nazionale di Tokyo che il
    luogo non lo dichiarano, e non riempie mai il campo dichiarato. La sede ora e' il
    QID del museo (Q653433), non il suo nome inglese."""
    ded = [o for o in OPERE if o.get('origine_dedotta')]
    assert ded
    for o in ded:
        assert o['fonte'] == 'colbase' and o['origine'] is None, o['id']
        assert LUOGHI_WEB[o['sede']]['nome'] == 'Museo nazionale di Tokyo', LUOGHI_WEB[o['sede']]['nome']


def test_fonti_mancanti_dichiarate():
    q = json.load(open(ROOT / 'web/qualita.json', encoding='utf-8'))
    assert {m['regione'] for m in q['mancanti']} >= {'Cina'}  # Taipei; la Corea ora arriva da eMuseum
    assert all(m['esito'] and m['prossimo_passo'] for m in q['mancanti'])


def test_contesti_accostano_non_collegano():
    c = json.load(open(ROOT / 'web/contesti.json', encoding='utf-8'))
    el = c['elementi']
    assert el and all(e['quando']['da'] is not None and e['luoghi'] for e in el)
    assert not any(k in e for e in el for k in ('opere', 'opera', 'pezzi'))  # nessun legame con le opere
    assert all(l['stato_allora'] is None for e in el for l in e['luoghi'] if l['precisione'] == 'regione')
    assert all(x['via'] in ('territorio', 'partecipante') for e in el for x in e['contesto'])
    assert all('dedotto' in e['quando']['metodo'] for e in el if e['quando'].get('dedotto'))


def test_macroregioni_e_tipi():
    tab = {r['paese_2010']: r['macroregione'] for r in csv.DictReader(open(ROOT / 'data/macroregioni.csv', encoding='utf-8'))}
    assert tab['United States'] == 'Nord America' and tab['Netherlands'] == 'Europa' and tab['Guinea'] == 'Africa subsahariana'
    assert len(set(tab.values())) == 11 and all(tab.values())
    el = json.load(open(ROOT / 'web/contesti.json', encoding='utf-8'))['elementi']
    assert {e['tipo'] for e in el} <= {'movimento', 'scuola', 'stile', 'periodizzazione'}
    assert all(e['nome'] for e in el)


def test_relazioni_solo_dichiarate():
    el = json.load(open(ROOT / 'web/contesti.json', encoding='utf-8'))['elementi']
    rel = [(e['id'], r) for e in el for r in e['relazioni']]
    assert rel and all(r['verso'] in '<>' and r['id'] != i for i, r in rel)
    assert {r['rel'] for _, r in rel} <= {'influenzato da', 'parte di', 'caso particolare di', 'segue', 'sostituisce'}
    ids = {e['id'] for e in el}  # ogni arco fra voci collocate compare da entrambi i lati
    for i, r in rel:
        if r['collocata']:
            altra = next(e for e in el if e['id'] == r['id'])
            assert any(x['id'] == i and x['verso'] != r['verso'] for x in altra['relazioni'])


def test_anno_finale_abbreviato():
    import sys; sys.path.insert(0, str(ROOT / 'src'))
    import build as B
    assert B.intervallo_cb(['明時代・嘉靖年間(1522～66)'], {})[:2] == (1522, 1566)
    assert B.intervallo_cb(['江戸時代･天明年間(1781～89)'], {'明': (1368, 1644)})[:2] == (1781, 1789)
    assert B.intervallo_cb(['(1795～05)'], {})[:2] == (1795, 1805)


def test_emuseum_solo_kogl1():
    import json, pathlib
    o = json.load(open(pathlib.Path(__file__).parent.parent / 'web/opere.json'))
    o = o['opere'] if isinstance(o, dict) else o
    k = [x for x in o if str(x.get('id', '')).startswith('emu:')]
    assert k and all('KOGL tipo 1' in x['licenza'] for x in k)
    assert all('emuseum.go.kr/detail?relicId=' in x['url'] for x in k)


def test_filo_lacca_inclusione():
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / 'src'))
    import filo_lacca as f
    assert f.inclusione('Lacquer on wood, gold maki-e')[0] == 'documentato'
    assert f.inclusione('Japanned tinplate')[2] is True
    assert f.inclusione('Nitrocellulose lacquer on canvas')[0] is None
    assert f.inclusione('Porcelain painted in underglaze blue')[0] is None
    assert f.origine('Edo period (1615–1868)', 'Japan') == 'Japan'  # «Edo» è un'epoca, non il centro
    assert f.origine('Ryūkyū Islands', 'Japan') == 'Okinawa'
    assert f.inclusione('Cotton, silk, and silver-leaf-over-lacquered-paper-strip-wrapped bast fiber, plain weave')[0] is None
    import json, pathlib
    o = json.load(open(pathlib.Path(__file__).parent.parent / 'web/fili/lacca/opere.json'))
    assert all('KOGL tipo 1' in x['licenza'] for x in o if x['fonte'] == 'emuseum')


def test_tipi_oggetto():
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / 'src'))
    import tipi
    assert tipi.tipo('Plate with floral design')[0] == 'piatto'  # «design» non fa un disegno
    assert tipi.tipo('청화백자 구연부편')[0] == 'frammento'
    assert tipi.tipo('백자 청화 풀무늬 작은 항아리')[0] == 'vaso'
    assert tipi.tipo('青花柘榴文皿')[0] == 'piatto'
    assert tipi.tipo('Inrō')[0] == 'inrō'
    assert tipi.tipo('Openwork fruit basket') == (None, None)


def test_luoghi_hanno_macroregione():
    import json, pathlib
    w = pathlib.Path(__file__).parent.parent / 'web'
    for p in [w / 'luoghi.json', *w.glob('fili/*/luoghi.json')]:
        assert all(l.get('macroregione') for l in json.load(open(p))), p


def test_vocabolari_rispettano_l_accordo_comune():
    """I termini dell-atlante sono quelli dichiarati in comune.py.

    Non unifica i gradi col motore: le due scale rispondono a domande diverse,
    e comune.py spiega perche- non vanno fuse. Verifica soltanto che l-atlante
    non introduca termini nuovi senza dichiararli.
    """
    import sys as _s
    _s.path.insert(0, str(ROOT.parent))
    import comune

    for p in [ROOT / "web/opere.json", *ROOT.glob("web/fili/*/opere.json")]:
        pezzi = json.load(open(p, encoding="utf-8"))
        fuori = {x["grado"] for x in pezzi
                 if not comune.grado_valido("atlante/appartenenza", x["grado"])}
        assert not fuori, "%s: gradi non dichiarati %s" % (p, fuori)
        guasti = [g for x in pezzi[:200]
                  for g in comune.problemi_asserzione(x, "atlante/appartenenza")]
        assert not guasti, "%s: %s" % (p, guasti[:3])

    c = json.load(open(ROOT / "web/contesti.json", encoding="utf-8"))["elementi"]
    ammessi = comune.gradi("atlante/datazione")
    for x in c:
        m = (x.get("quando") or {}).get("metodo")
        if m:
            assert m.split()[0] in ammessi, "metodo non dichiarato: %r" % m
    tipi = {x.get("tipo") for x in c}
    assert tipi <= set(comune.TIPI_FENOMENO), \
        "tipi non dichiarati: %s" % (tipi - set(comune.TIPI_FENOMENO))
    # I luoghi dei FILI: solo i cinque livelli canonici, nessuna indulgenza.
    # Questo controllo mancava, ed e' il motivo per cui comune.py ha registrato
    # per qualche ora tre livelli invece di cinque: il test guardava solo i
    # contesti, cioe' l'unico file che non li usa tutti.
    for f in [ROOT / "web/luoghi.json", *ROOT.glob("web/fili/*/luoghi.json")]:
        pr = {l.get("precisione") for l in json.load(open(f, encoding="utf-8"))}
        # Ammesso in piu' il campo vuoto, che la base usa quando Wikidata non dice
        # di che cosa si tratta: una precisione mancante dichiarata vale piu' di una
        # scelta a caso (comune.PRECISIONE_ASSENTE).
        fuori = pr - set(comune.PRECISIONE_LUOGO) - {comune.PRECISIONE_ASSENTE}
        assert not fuori, "%s: precisioni non dichiarate %s" % (f, fuori)

    # I CONTESTI: ammesso in piu' il solo valore transitorio, e confinato qui.
    prec = {l.get("precisione") for x in c for l in x.get("luoghi", [])}
    ammesse = set(comune.PRECISIONE_LUOGO) | set(comune.PRECISIONE_TRANSITORIA)
    assert prec <= ammesse, "precisioni non dichiarate: %s" % (prec - ammesse)


def test_il_valore_transitorio_resta_confinato_nei_contesti():
    """'luogo' e' il secchio unico che contesti.py assegnava a tutto cio' che
    sta dentro un paese. La regola che lo suddivide e' scritta e misurata
    (query contesti_natura_luogo.rq, 97% su 297 luoghi) e i dati prendono i
    valori fini al prossimo build. Questo test impedisce che il valore
    transitorio si diffonda altrove nel frattempo, e quindi che la migrazione
    diventi permanente per dimenticanza."""
    import sys as _s
    _s.path.insert(0, str(ROOT.parent))
    import comune
    for f in [ROOT / "web/luoghi.json", *ROOT.glob("web/fili/*/luoghi.json")]:
        pr = {l.get("precisione") for l in json.load(open(f, encoding="utf-8"))}
        assert not pr & set(comune.PRECISIONE_TRANSITORIA), \
            "%s usa un valore transitorio: %s" % (f, pr & set(comune.PRECISIONE_TRANSITORIA))


# Quanti aloni, nei dati pubblicati, poggiano ancora sul poligono del paese
# contenitore pur non essendo paesi. La regola in aree.py non li produce piu':
# questi sono residui di aree.json, che si rigenera solo con data/raw/. Il
# numero puo' solo SCENDERE, e la prossima ricostruzione lo porta a 0.
ALONI_RIPIEGATI_RESIDUI = 23


def test_gli_aloni_ripiegati_possono_solo_diminuire():
    """Il ripiego sul poligono del paese contenitore vale solo per i paesi.

    Misurato il 23/11/2026: era attivo su 23 luoghi che non sono paesi, tutti
    stati storici senza corrispondenza con uno Stato di oggi — il regno di
    Gandhara con l'area del Pakistan (871.410 km2), il Regno Ahom con quella
    dell'India (3.151.482). Non e' un'approssimazione: e' l'estensione di
    un'altra cosa, e sbaglia piu' spesso fuori dall'Europa, dove i confini di
    oggi somigliano meno a quelli di allora.

    Il test e' una cricca, non un rosso atteso: misura i dati pubblicati, che
    si rigenerano solo con data/raw/, e passa finche' il numero non sale. Alla
    prossima ricostruzione scende a 0 e la costante si abbassa. Un rosso
    atteso, qui, sarebbe diventato verde da solo e avrebbe richiesto a qualcuno
    di ricordarsi di togliere il marcatore: una cricca non chiede di ricordare
    niente.
    """
    import json as _j, sys as _s
    _s.path.insert(0, str(ROOT.parent))
    import comune
    aree = _j.load(open(ROOT / 'web/aree.json', encoding='utf-8'))
    prec = {}
    for l in _j.load(open(ROOT / 'web/luoghi.json', encoding='utf-8')):
        if l.get('qid'):
            prec.setdefault(l['qid'], l['precisione'])
    for e in _j.load(open(ROOT / 'web/contesti.json', encoding='utf-8'))['elementi']:
        for l in e['luoghi']:
            prec.setdefault(l['id'], l['precisione'])
    residui = [q for q, v in aree.items()
               if v['fonte'] != 'wikidata'
               and prec.get(q) not in comune.PRECISIONE_CON_RIPIEGO_PAESE]
    assert len(residui) <= ALONI_RIPIEGATI_RESIDUI, (
        f"gli aloni ripiegati sono saliti a {len(residui)} (soglia "
        f"{ALONI_RIPIEGATI_RESIDUI}): {residui[:5]}")
    if len(residui) < ALONI_RIPIEGATI_RESIDUI:
        print(f"    [la cricca puo' scendere: {len(residui)} residui, "
              f"abbassare ALONI_RIPIEGATI_RESIDUI]")


def test_comune_e_coerente_con_se_stesso():
    """Due sessioni modificano comune.py senza vedersi: git fonde il testo, non
    il significato. Questo test sta in ENTRAMBI i moduli di proposito, cosi' chi
    tocca l'accordo lo scopre da qualunque lato stia lavorando.
    """
    import sys as _s
    _s.path.insert(0, str(ROOT.parent))
    import comune
    assert not comune.incoerenze(), comune.incoerenze()


def test_nessun_sito_si_pubblica_con_le_sue_coordinate():
    """Decisione di Daniele, 4 dicembre 2026: un sito archeologico si pubblica come la
    cella che lo contiene, mai come il suo punto.

    Il controllo non si fida del campo `sito_archeologico` nei file dell'Atlante:
    prende l'elenco dei siti dalla base (`armoni/dati/luoghi_precisione.json`) e
    guarda OGNI file pubblicato che porti coordinate. Cosi' prende anche un sito che
    arrivasse da un'altra strada — i contesti, i conteggi del V&A — dove il campo non
    c'e'. Un luogo che e' un sito e che non sta al centro di una cella e' un punto
    pubblicato, qualunque file lo porti.
    """
    import sys as _s
    _s.path.insert(0, str(ROOT.parent))
    import comune
    siti = set(json.load(open(ROOT.parent / 'armoni/dati/luoghi_precisione.json',
                              encoding='utf-8'))['siti_archeologici'])
    assert siti, 'la base non dichiara nessun sito archeologico: il test non prova niente'

    def controlla(nome, voci):
        for v in voci:
            q = str(v.get('qid') or v.get('id') or '').split(':')[-1]
            if q not in siti or v.get('lat') is None:
                continue
            centro, bordi = comune.cella_sito(float(v['lat']), float(v['lon']))
            assert (round(float(v['lat']), 6), round(float(v['lon']), 6)) == centro, (
                f"{nome}: {q} pubblicato in {v['lat']}, {v['lon']} invece del centro della sua cella {centro}")
            if 'cella' in v:
                assert list(v['cella']) == list(bordi), f'{nome}: {q} ha una cella che non e\' la sua'
            visti.append(q)

    visti = []
    for f in [ROOT / 'web/luoghi.json', *sorted((ROOT / 'web/fili').glob('*/luoghi.json'))]:
        controlla(f.relative_to(ROOT), json.load(open(f, encoding='utf-8')))
    c = json.load(open(ROOT / 'web/contesti.json', encoding='utf-8'))
    controlla('contesti.json', [l for e in c['elementi'] for l in e['luoghi']])
    controlla('densita_vam.json', json.load(open(ROOT / 'web/densita_vam.json', encoding='utf-8'))['luoghi'])
    assert visti, 'nessun sito archeologico nei file pubblicati: il test non sta controllando niente'


def _equilibrio():
    import sys; sys.path.insert(0, str(ROOT / 'src'))
    import equilibrio_immagini
    return equilibrio_immagini


def test_la_guardia_delle_immagini_trova_lo_squilibrio():
    """La regola di Daniele (4 dicembre 2026): immagini da tutte le fonti libere o da nessuna. I numeri del primo caso
    sono quelli misurati nel filo blu senza eMuseum: Asia orientale 29%, Europa 92%."""
    E = _equilibrio()
    pezzi = [('Asia orientale', i < 290) for i in range(1000)] + [('Europa', i < 920) for i in range(1000)]
    assert [r for r, _, _ in E.squilibri(pezzi)] == ['Asia orientale']
    # 80% contro 90%: la soglia è 3/4 di 85%, cioè 64%; nessuna regione sotto
    assert E.squilibri([('Asia orientale', i < 80) for i in range(100)] + [('Europa', i < 90) for i in range(100)]) == []
    # sotto i 100 pezzi una regione non si misura: troppo pochi per dire che la quota è bassa
    assert E.squilibri([('Oceania', False)] * 99 + [('Europa', True)] * 500) == []
    # i pezzi senza luogo d'origine non formano una regione, ma contano nella quota di tutto il filo:
    # 300 senza luogo e senza immagine abbassano la soglia, e l'Asia orientale al 50% torna sopra
    sotto = [('Asia orientale', i < 50) for i in range(100)] + [('Europa', True)] * 100
    assert E.squilibri(sotto) and not E.squilibri(sotto + [(None, False)] * 300)


def test_la_guardia_sospende_le_immagini_e_si_ferma_sui_dati_mancanti():
    import tempfile
    from pathlib import Path as P
    E = _equilibrio()
    luoghi = [{'id': 'Q1', 'macroregione': 'Asia orientale'}, {'id': 'Q2', 'macroregione': 'Europa'}]
    opere = [{'id': f'a{i}', 'origine': 'Q1', 'immagine_licenza': 'CC0' if i < 29 else None,
              'immagine_motivo': None if i < 29 else 'la fonte non ha una fotografia'} for i in range(100)] + \
            [{'id': f'e{i}', 'origine': 'Q2', 'immagine_licenza': 'CC0' if i < 92 else None,
              'immagine_motivo': None if i < 92 else 'la fonte non ha una fotografia'} for i in range(100)]
    with tempfile.TemporaryDirectory() as d:
        d = P(d)
        json.dump(luoghi, open(d / 'luoghi.json', 'w'))
        json.dump(opere, open(d / 'opere.json', 'w'))
        assert [r for r, _, _ in E.applica(d)] == ['Asia orientale']
        dopo = json.load(open(d / 'opere.json'))
        assert not [o for o in dopo if o['immagine_licenza']], 'il filo squilibrato ha ancora immagini'
        assert sum(o['immagine_motivo'] == E.MOTIVO_SOSPESO for o in dopo) == 29 + 92
        assert E.applica(d) == [] and json.load(open(d / 'opere.json')) == dopo  # una seconda volta non cambia nulla
        # un luogo senza regione ferma la guardia: altrimenti i suoi pezzi sparirebbero dalla misura in silenzio
        json.dump([luoghi[0], {'id': 'Q2', 'macroregione': None}], open(d / 'luoghi.json', 'w'))
        try:
            E.applica(d)
            assert False, 'un luogo senza regione è passato'
        except SystemExit:
            pass
        # un opere.json di prima dei campi delle immagini ferma la guardia
        json.dump(luoghi, open(d / 'luoghi.json', 'w'))
        json.dump([{'id': 'x', 'origine': 'Q1'}], open(d / 'opere.json', 'w'))
        try:
            E.applica(d)
            assert False, 'un opere.json senza campi delle immagini è passato'
        except SystemExit:
            pass


def test_le_immagini_pubblicate_sono_in_equilibrio():
    """Sui file del ramo main. Finché la rigenerazione completa non porta i campi delle immagini in opere.json,
    il test si salta e lo dice; non passa come se fosse tutto a posto."""
    import pytest
    E = _equilibrio()
    for c in E.cartelle_dei_fili():
        if not all('immagine_licenza' in o for o in json.load(open(c / 'opere.json', encoding='utf-8'))):
            pytest.skip(f'{c.relative_to(ROOT)}/opere.json è di prima dei campi delle immagini: serve la rigenerazione')
        _, pezzi = E.pezzi_del_filo(c)
        assert E.squilibri(pezzi) == [], f'{c.relative_to(ROOT)}: immagini squilibrate pubblicate'


def test_lo_stato_di_allora_e_lo_stesso_nei_fili_e_nei_temi():
    """La scheda del pezzo nell'Atlante e l'elenco dei pezzi di «Cerca un tema» leggono la stessa asserzione della base:
    devono dire lo stesso stato con lo stesso nome. Il campo deve esserci in ogni pezzo (null se la base tace)."""
    temi = {}
    for f in sorted((ROOT / 'web/domanda/pezzi').glob('*.json')):
        for r in json.load(open(f, encoding='utf-8')):
            temi[r[13]] = r[12]
    import sys; sys.path.insert(0, str(ROOT / 'src'))
    from equilibrio_immagini import cartelle_dei_fili
    con = 0
    for c in cartelle_dei_fili():
        for o in json.load(open(c / 'opere.json', encoding='utf-8')):
            assert 'stato_allora' in o, f'{o["id"]}: opere.json senza il campo stato_allora (manca un passo della procedura)'
            fili = [v['nome'] for v in o['stato_allora'] or []]
            t = temi.get(o['id'], '')
            assert len(fili) == len(set(fili)), f'{o["id"]}: lo stesso stato due volte: {fili}'
            assert set(fili) == set(t.split('; ') if t else []), f'{o["id"]}: fili «{fili}», Temi «{t}»'
            for v in o['stato_allora'] or []:
                assert v['metodo'] and v['licenza'], f'{o["id"]}: stato di allora senza metodo o licenza'
            con += bool(o['stato_allora'])
    assert con > 1000, f'solo {con} pezzi con lo stato di allora: la base è stata letta?'


def test_lo_stato_di_allora_si_ferma_se_un_pezzo_non_e_nella_base():
    import sys, tempfile
    from pathlib import Path as P
    sys.path.insert(0, str(ROOT / 'src'))
    import stato_allora as S
    with tempfile.TemporaryDirectory() as d:
        d = P(d)
        json.dump([{'id': 'met:1'}, {'id': 'met:2'}], open(d / 'opere.json', 'w'))
        voce = {'nome': 'Repubblica delle Sette Province Unite', 'id': 'Q170072', 'metodo': 'confini', 'licenza': 'GPL-3.0'}
        assert S.applica(d, {'met:1': [voce]}, {'met:1', 'met:2'}) == 1
        dopo = json.load(open(d / 'opere.json'))
        assert dopo[0]['stato_allora'] == [voce] and dopo[1]['stato_allora'] is None
        try:
            S.applica(d, {}, {'met:1'})
            assert False, 'un pezzo assente dalla base è passato con stato_allora vuoto'
        except SystemExit:
            pass


if __name__ == "__main__":
    # Senza questo blocco il file, lanciato direttamente, definiva i test e non
    # ne eseguiva nessuno, uscendo 0.
    _rossi = []
    for _nome, _f in list(globals().items()):
        if not _nome.startswith("test_"):
            continue
        try:
            _f()
        except BaseException as _e:
            if type(_e).__name__ == 'Skipped':  # pytest.skip: lo si dice, non lo si conta come superato
                print("saltato %s\n         %s" % (_nome, _e))
                continue
            if not isinstance(_e, AssertionError):
                raise
            _rossi.append(_nome)
            print("FALLITO  %s\n         %s" % (_nome, _e))
        else:
            print("ok", _nome)
    print("\n%d falliti" % len(_rossi))
    raise SystemExit(1 if _rossi else 0)
