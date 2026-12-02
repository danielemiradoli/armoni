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
        righe = PAC('temi', v['f'])[str(k)]
        assert len(righe) == v['n'], v['id']
        assert len(PAC('prove', v['f'])[str(k)]) == v['n'], v['id']   # le prove sono allineate ai pezzi


def test_un_tema_contiene_i_temi_piu_specifici():
    porcellana, ceramica = per_id['materiale:Q130693'], per_id['materiale:Q45621']
    assert C.index(ceramica) in porcellana['su'] and ceramica['n'] >= porcellana['n']
    cina = per_id['luogo:Q29520']
    assert any(C[j]['e'][0] == 'Jingdezhen' for j in cina['giu'])


def test_la_bussola_non_confronta_un_luogo_con_uno_che_sta_dentro_di_lui():
    nomi = [tuple(sorted((x['nomi']['dove_a'], x['nomi']['dove_b']))) for x in CAT['partenze'] if x['tipo'] == 'confronta_nel_tempo']
    assert nomi and ('Cina', 'Jingdezhen') not in nomi and ('Delft', 'Olanda') not in nomi


def test_il_caso_di_prova_e_fra_i_punti_di_partenza():
    assert any(x['nomi'].get('che_cosa') == 'porcellana' and {x['nomi'].get('dove_a'), x['nomi'].get('dove_b')} ==
               {'Cina', 'Giappone (territorio attuale)'} for x in CAT['partenze'])


def test_si_cerca_in_ogni_lingua():
    porcellana = per_id['materiale:Q130693']['e']
    assert {'porcellana', 'porcelain'} <= set(porcellana) and any('磁器' in e for e in porcellana)


def test_i_file_di_tema_restano_piccoli():
    # la pagina scarica solo il tema scelto: nessun file deve diventare l'intera base
    assert max(f.stat().st_size for f in (CARTELLA / 'temi').glob('*.json')) < 1_000_000
    assert (CARTELLA / 'catalogo.json').stat().st_size < 1_000_000
