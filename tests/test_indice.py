"""Il costruttore della domanda: tipi di domanda come configurazione e indice statico (armoni/indice.py)."""
import json, re, tomllib
from itertools import combinations
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
FORME = {'serie_temporale', 'custodi', 'per_fonte', 'silenzi'}   # le forme che domanda.js sa disegnare
CARTELLA = RADICE / 'atlante/web/domanda'
CAT = json.load(open(CARTELLA / 'catalogo.json', encoding='utf-8'))
C = CAT['concetti']
per_id = {v['id']: v for v in C}
_pac = {}


def PAC(cartella, f):
    if (cartella, f) not in _pac:
        _pac[cartella, f] = json.load(open(CARTELLA / f'{cartella}/{f}.json', encoding='utf-8'))
    return _pac[cartella, f]


def test_ogni_tipo_di_domanda_e_coerente():
    for f in sorted((RADICE / 'armoni/domande').glob('*.toml')):
        t = tomllib.load(open(f, 'rb'))
        caselle = {c['id'] for c in t['caselle']}
        assert set(re.findall(r'\{(\w+)\}', t['frase'])) == caselle, f.name
        assert t['risposta'] in FORME and t['orienta'], f.name
        for c in t['caselle']:
            assert c.get('tipo') == 'anno' or set(c['concetti']) <= {'materiale', 'tecnica', 'luogo', 'periodo'}, (f.name, c)
        # le parti facoltative [ … ] contengono solo caselle facoltative
        for parte in re.findall(r'\[([^\]]*)\]', t['frase']):
            for id in re.findall(r'\{(\w+)\}', parte):
                assert next(c for c in t['caselle'] if c['id'] == id).get('facoltativa'), (f.name, id)


def test_catalogo_e_temi_coerenti():
    for k, v in enumerate(C):
        assert all(0 <= j < len(C) for j in v['su'] + v['giu']), v['id']
        assert PAC('temi', v['f'])[str(k)]['n'] == v['n'], v['id']
        assert sum(n for _, n in PAC('elenchi', v['f'])[str(k)]) == v['n'], v['id']   # l'elenco ha tutti i pezzi


def pezzi_del_tema(k):
    ppf = CAT['parametri']['pezzi_per_file']
    pos = [a + j for a, n in PAC('elenchi', C[k]['f'])[str(k)] for j in range(n)]
    return [PAC('pezzi', p // ppf)[p % ppf] for p in pos]


def test_i_sommari_sono_i_conti_dei_pezzi():
    # il sommario di un tema deve dire ciò che si conterebbe sui suoi pezzi: luoghi, fonti, date
    from collections import Counter
    for id in ('materiale:Q130693', 'luogo:Q29520'):
        k = C.index(per_id[id])
        righe, S = pezzi_del_tema(k), PAC('temi', C[k]['f'])[str(k)]
        assert len(righe) == S['n']
        assert dict(Counter(x for r in righe for x in r[6]).most_common(300)) == {x: n for x, n, _ in S['lu']}
        assert dict(Counter(x for r in righe if r[7] for x in r[6])) == {x: s for x, _, s in S['lu'] if s}
        assert {f: n for f, n, *_ in S['fonti']} == dict(Counter(r[2] for r in righe))
        assert S['nd'] == sum(1 for r in righe if r[3] is not None)


def test_un_tema_contiene_i_temi_piu_specifici():
    porcellana, ceramica = per_id['materiale:Q130693'], per_id['materiale:Q45621']
    assert C.index(ceramica) in porcellana['su'] and ceramica['n'] >= porcellana['n']
    cina = per_id['luogo:Q29520']
    assert any(C[j]['e'][0] == 'Jingdezhen' for j in cina['giu'])


def test_la_bussola_non_confronta_un_luogo_con_uno_che_sta_dentro_di_lui():
    nomi = [tuple(sorted((x['nomi']['dove_a'], x['nomi']['dove_b']))) for x in CAT['partenze'] if x['tipo'] == 'confronta_nel_tempo']
    assert nomi and ('Cina', 'Jingdezhen') not in nomi and ('Delft', 'Olanda') not in nomi


def test_il_caso_di_prova_si_puo_confrontare():
    # porcellana: Cina e Giappone fra le voci del confronto (i punti di partenza cambiano con le collezioni caricate)
    k = C.index(per_id['materiale:Q130693'])
    voci = {C[x]['e'][0] for x, *_ in PAC('temi', C[k]['f'])[str(k)]['cf']}
    assert {'Cina', 'Giappone (territorio attuale)'} <= voci


def test_si_cerca_in_ogni_lingua():
    E = json.load(open(CARTELLA / 'etichette.json', encoding='utf-8'))
    assert len(E) == len(C) and all(e[0] == v['e'][0] for e, v in zip(E, C))
    porcellana = E[C.index(per_id['materiale:Q130693'])]
    assert {'porcellana', 'porcelain'} <= set(porcellana) and any('磁器' in e for e in porcellana)


def test_i_file_di_tema_restano_piccoli():
    # la pagina scarica solo il tema scelto: nessun file deve diventare l'intera base
    assert max(f.stat().st_size for f in (CARTELLA / 'temi').glob('*.json')) < 1_000_000
    assert (CARTELLA / 'catalogo.json').stat().st_size < 1_000_000


def test_gli_indirizzi_delle_schede_si_ricompongono():
    k = C.index(per_id['materiale:Q130693'])
    for r in pezzi_del_tema(k)[:200]:
        u = r[1] if not r[1] or r[1].startswith('http') else CAT['indirizzi'][r[2]] + r[1]
        assert not u or re.match(r'https?://[^ ]+$', u), u


def test_ogni_fonte_ha_la_sua_licenza_e_i_pezzi_la_loro_attribuzione():
    # KOGL tipo 1 e CC BY chiedono di citare la fonte: la pagina mostra la licenza di ogni fonte e, per ogni pezzo,
    # l'istituzione che lo conserva
    assert len(CAT['licenze']) == len(CAT['fonti']) and all(CAT['licenze'])
    per = dict(zip(CAT['fonti'], CAT['licenze']))
    assert per['emuseum'] == ['KOGL tipo 1'] and per['colbase'] == ['CC BY'] and per['met'] == ['CC0']
    ppf = CAT['parametri']['pezzi_per_file']
    for k in range(3):
        for r in PAC('pezzi', k):
            if CAT['fonti'][r[2]] in ('emuseum', 'colbase'):
                assert r[10] is not None, r[0]


def test_nessun_nome_doppio_a_schermo():
    # due temi con lo stesso nome a schermo non si distinguono (richiesta dell'interfaccia, 4/12/2026)
    from collections import Counter
    n = Counter(c['e'][0] for c in C)
    assert not [k for k, v in n.items() if v > 1]


def test_le_righe_dei_pezzi_finiscono_con_stato_codice_fili():
    # [titolo, url, fonte, inizio, fine, data scritta, luoghi, luogo scritto, periodi, materie, custode, mercati,
    #  stato di allora, codice, fili]: la pagina legge le colonne per posizione
    righe = PAC('pezzi', 0)
    r = next(iter(righe.values())) if isinstance(righe, dict) else righe[0]
    assert len(r) == 15 and isinstance(r[13], str) and r[13] and isinstance(r[14], list)


def test_le_proposte_rispettano_i_criteri_del_4_dicembre():
    """«Da dove partire»: i tre criteri approvati da Daniele il 4 dicembre 2026.

    Prima le regole premiavano solo i numeri, e i numeri piu' grandi stanno nelle
    collezioni americane ed europee, dove stanno anche i disegni e le stampe: la prima
    schermata dei Temi proponeva «Grafite: Stati Uniti e Francia a confronto» e
    ripeteva lo squilibrio che ArMoni esiste per mostrare.

    I criteri, uno per volta:
     1. il tema di un confronto non e' uno strumento per disegnare o scrivere;
     2. i due luoghi stanno in macroregioni UN M49 diverse, almeno uno fuori da Europa
        e America settentrionale, e nessuno dentro l'altro;
     3. al massimo due proposte per tipo di domanda, e mai due sullo stesso tema.
    """
    import sys
    sys.path.insert(0, str(RADICE))
    from armoni import indice as I
    from collections import Counter

    # Il numero sta scritto qui, non preso da indice.py: se lo prendesse di la', una
    # modifica del programma cambierebbe anche la misura che dovrebbe giudicarlo, e il
    # test direbbe sempre di si'. Alla fine si controlla che le due parti coincidano.
    MAX_PER_TIPO = 2
    STRUMENTI = ('Q121916', 'Q26972858')   # strumento di scrittura, strumento per disegnare

    part = CAT['partenze']
    # macroregione e contenimento si leggono con le funzioni del programma: qui si
    # giudicano i criteri, non il modo di risalire la geografia
    antenati = lambda i: I._antenati(C, i)
    macro = lambda i: I._macroregione(C, i)
    ricco = lambda i: I._europa_o_nordamerica(C, i)

    # nel catalogo pubblicato i valori di una proposta sono gia' posizioni in «concetti»
    def idx(x):
        return x if isinstance(x, int) and 0 <= x < len(C) else None

    # criterio 3
    per_tipo = Counter(x['tipo'] for x in part)
    assert all(n <= MAX_PER_TIPO for n in per_tipo.values()), f'troppe proposte per tipo: {per_tipo}'
    temi = [x['valori']['che_cosa'] for x in part if 'che_cosa' in x['valori']]
    assert len(temi) == len(set(temi)), f'due proposte sullo stesso tema: {temi}'

    dove_si_trova = []
    for x in part:
        v = x['valori']
        if 'che_cosa' in v:
            i = idx(v['che_cosa'])
            # criterio 1
            assert i is not None and not any(C[j].get('q') in STRUMENTI for j in antenati(i) | {i}), \
                f"{v['che_cosa']}: e' uno strumento per disegnare o scrivere, non materia di un'opera"
        if x['tipo'] == 'confronta_nel_tempo':
            a, b = idx(v['dove_a']), idx(v['dove_b'])
            assert a is not None and b is not None
            # criterio 2. Prima il contenimento: un luogo dentro un altro ha quasi
            # sempre anche la stessa macroregione, e il messaggio piu' preciso aiuta
            # chi legge il fallimento.
            assert a not in antenati(b) and b not in antenati(a), \
                f"{v['dove_a']} e {v['dove_b']}: uno sta dentro l'altro"
            ra, rb = macro(a), macro(b)
            assert ra and rb and ra != rb, f"{v['dove_a']} e {v['dove_b']}: stessa macroregione ({ra})"
            assert not (ricco(a) and ricco(b)), \
                f"{v['dove_a']} e {v['dove_b']}: tutti e due in Europa o Nord America"
        if x['tipo'] == 'dove_si_trova':
            dove_si_trova.append(idx(v['dove']))
    regioni = [macro(i) for i in dove_si_trova]
    assert all(regioni), f'un luogo proposto non ha macroregione: {dove_si_trova}'
    assert len(regioni) == len(set(regioni)), f'due proposte «dove si trova» nella stessa macroregione: {regioni}'
    for a, b in combinations(dove_si_trova, 2):
        assert a not in antenati(b) and b not in antenati(a), 'due luoghi proposti, uno dentro l\'altro'

    # ultimo: il programma e questo test devono dire gli stessi numeri
    assert (I.PROPOSTE_PER_TIPO, I.STRUMENTI) == (MAX_PER_TIPO, STRUMENTI), \
        'indice.py e il test non dichiarano piu\' gli stessi criteri'

def test_la_bussola_vuole_la_scala_dei_concetti():
    """La bussola risale i rami: senza la scala i criteri non si applicano, e deve dirlo.

    Fino al 4 dicembre 2026 `bussola()` si chiamava prima che la scala (`su` e `giu`)
    fosse costruita. Nessun concetto aveva un ramo, quindi il criterio che esclude gli
    strumenti per disegnare escludeva solo i due concetti ombrello, il controllo «un
    luogo dentro l'altro» era sempre falso, e «Cina» restava senza macroregione perche'
    Wikidata non le mette un paese: tre criteri scritti e non applicati, senza che niente
    lo segnalasse. Ora la bussola si ferma invece di rispondere a vuoto.
    """
    import sys
    sys.path.insert(0, str(RADICE))
    from armoni import indice as I
    import pytest

    senza_scala = {'materiale:Q1': {'k': 'materiale', 'n': 7, 'e': ['prova'], 'q': 'Q1'}}
    with pytest.raises(ValueError, match='scala'):
        I.bussola({'pezzi': []}, senza_scala)

def test_i_nomi_non_italiani_sono_segnati():
    # «clear glaze»: né Wikidata né Getty AAT hanno un nome italiano; la pagina lo scrive in corsivo
    from armoni.indice import lingua_nome
    assert lingua_nome('materiale:Q106831406') == 'en'
    assert lingua_nome('materiale:Q130693') is None          # porcellana
    assert lingua_nome('materiale:Q65787050') is None        # «veneer»: Getty AAT dà «impiallacciatura»
    assert lingua_nome('luogo:Q17') is None                  # i luoghi non si segnano
