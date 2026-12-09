"""Il registro dei prelievi (armoni/prelievi.py) su una base finta, costruita qui."""
import json
import sqlite3
import tempfile
from pathlib import Path

from armoni import prelievi as P
from armoni.asserzioni import SCHEMA


def base(righe):
    """righe: [(pezzo, relazione, valore, grado, fonte)]; ogni pezzo sta nel filo blu."""
    db = sqlite3.connect(':memory:')
    db.executescript(SCHEMA)
    pezzi = {r[0] for r in righe}
    for p, rel, v, g, f in righe + [(p, 'membro_di', None, 'dichiarato', 'met') for p in sorted(pezzi)]:
        db.execute('insert into asserzioni (soggetto, relazione, oggetto, valore, fonte, metodo, grado, dominio, licenza) '
                   'values (?,?,?,?,?,?,?,?,?)',
                   ('oggetto:' + p, rel, 'filo:blu' if rel == 'membro_di' else None, v, f, 'm', g, 'd', 'CC0'))
    return db


PRIMA = [('met:1', 'produzione.data', '1700', 'dichiarato', 'met'),
         ('met:1', 'produzione.stato_allora', 'Repubblica', 'dedotto', 'met'),
         ('met:2', 'materiale', 'porcellana', 'dichiarato', 'met'),
         ('cma:9', 'materiale', 'lacca', 'dichiarato', 'cma')]


def giro(cartella, righe, oggi, date=None):
    date = date or {'met': '2026-12-06', 'cma': '2026-12-06'}
    return P.registra(base(righe), oggi, cartella / 'indice.json', cartella / 'registro.md', date.__getitem__)


def test_il_registro_dice_che_cosa_e_cambiato():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        assert giro(d, PRIMA, '2026-12-09') is None  # prima registrazione
        registro = (d / 'registro.md').read_text()
        assert giro(d, PRIMA, '2026-12-10') == {} and (d / 'registro.md').read_text() == registro
        # una data della fonte cambia, un dato ricavato cambia (non conta), met:2 esce, met:3 entra
        dopo = [('met:1', 'produzione.data', '1710', 'dichiarato', 'met'),
                ('met:1', 'produzione.stato_allora', 'Impero', 'dedotto', 'met'),
                ('met:3', 'materiale', 'gres', 'dichiarato', 'met'),
                ('cma:9', 'materiale', 'lacca', 'dichiarato', 'cma')]
        diff = giro(d, dopo, '2026-12-11', {'met': '2026-12-11', 'cma': '2026-12-06'})
        assert diff['met']['cambiati'] == ['met:1'] and dict(diff['met']['relazioni']) == {'produzione.data': 1}
        assert diff['met']['usciti'] == ['met:2'] and diff['met']['nuovi'] == ['met:3'] and 'cma' not in diff
        indice = json.load(open(d / 'indice.json'))
        assert indice['usciti'] == {'met:2': {'fonte': 'met', 'dal': '2026-12-11'}}
        testo = (d / 'registro.md').read_text()
        assert testo.index('Giro del 2026-12-11') < testo.index('Prima registrazione'), 'il giro nuovo va in alto'
        assert '2026-12-11 (prima: 2026-12-06)' in testo and '`met:2`' in testo
        # un pezzo che torna non è più uscito
        giro(d, dopo + [('met:2', 'materiale', 'porcellana', 'dichiarato', 'met')], '2026-12-12')
        assert json.load(open(d / 'indice.json'))['usciti'] == {}


def test_il_registro_non_confronta_fili_diversi():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        giro(d, PRIMA, '2026-12-09')
        db = base(PRIMA)
        db.execute("update asserzioni set oggetto = 'filo:lacca' where relazione = 'membro_di'")
        try:
            P.registra(db, '2026-12-10', d / 'indice.json', d / 'registro.md', lambda f: '2026-12-06')
            assert False, 'confronto fra fili diversi accettato'
        except SystemExit:
            pass


def test_il_registro_del_repository_e_leggibile():
    from armoni import RADICE
    indice = json.load(open(RADICE / 'data/prelievi/indice.json', encoding='utf-8'))
    assert indice['fili'] == ['blu', 'lacca'] and len(indice['pezzi']) > 10000
    assert set(indice['prelievi']) >= {'met', 'cma', 'colbase', 'emuseum', 'aic'}
