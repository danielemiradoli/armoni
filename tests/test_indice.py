"""Il costruttore della domanda: tipi di domanda come configurazione e indice statico (armoni/indice.py)."""
import json, re, tomllib
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
FORME = {'serie_temporale', 'custodi', 'per_fonte', 'silenzi'}   # le forme che domanda.js sa disegnare
IND = json.load(open(RADICE / 'atlante/web/domanda/indice.json', encoding='utf-8'))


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


def test_indice_coerente():
    con = IND['concetti']
    for p in IND['pezzi']:
        for col in (4, 6, 7, 8, 11):
            assert all(c in con for c in p[col]), p[0]
    assert {t['id'] for t in IND['tipi']} >= {x['tipo'] for x in IND['bussola']['partenze']}
    assert all(v in con for x in IND['bussola']['partenze'] for v in x['valori'].values() if isinstance(v, str))


def test_la_bussola_non_confronta_un_luogo_con_uno_che_sta_dentro_di_lui():
    nomi = [tuple(sorted((x['nomi']['dove_a'], x['nomi']['dove_b']))) for x in IND['bussola']['partenze'] if x['tipo'] == 'confronta_nel_tempo']
    assert nomi and ('Cina', 'Jingdezhen') not in nomi and ('Delft', 'Olanda') not in nomi


def test_il_caso_di_prova_e_fra_i_punti_di_partenza():
    # la porcellana di Cina e Giappone dopo i Ming: i dati la propongono da soli
    assert any(x['nomi'].get('che_cosa') == 'porcellana' and {x['nomi'].get('dove_a'), x['nomi'].get('dove_b')} ==
               {'Cina', 'Giappone (territorio attuale)'} for x in IND['bussola']['partenze'])


def test_si_cerca_in_ogni_lingua():
    porcellana = IND['concetti']['materiale:Q130693']['e']
    assert {'porcellana', 'porcelain'} <= set(porcellana) and any('磁器' in e for e in porcellana)
