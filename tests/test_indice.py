"""Il costruttore della domanda: tipi di domanda come configurazione e indice statico (armoni/indice.py)."""
import json, re, tomllib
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
