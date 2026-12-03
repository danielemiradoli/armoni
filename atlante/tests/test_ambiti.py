"""Guardie sui livelli degli ambiti.

Eseguire dopo src/ambiti.py, in uno dei due modi:
    python3 -m pytest atlante/tests
    python3 atlante/tests/test_ambiti.py
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))
import ambiti as A  # noqa: E402

CFG = json.load(open(ROOT / 'data/ambiti.json', encoding='utf-8'))
LARGHEZZE = ('materia', 'disciplina')


def test_la_configurazione_e_completa():
    visti = set()
    for a in CFG['ambiti']:
        assert a['id'] not in visti, f"ambito ripetuto: {a['id']}"
        visti.add(a['id'])
        assert a['larghezza'] in LARGHEZZE, f"{a['id']}: larghezza {a['larghezza']!r}"
        assert a['nome'] and a['forme'] and a['conta'], f"{a['id']}: manca un campo"
        for r in a['radici']:
            assert r.get('aat'), f"{a['id']}: una radice senza identificativo AAT"


def test_nessuna_disciplina_si_definisce_con_le_materie():
    """L'errore trovato il 3 dicembre 2026, perche' non torni.

    Definire un ambito-disciplina con le sue materie e tecniche produce livelli
    falsi, e un livello falso e' peggio di uno vuoto perche' il vuoto si vede e
    l'errore no. Misurato: sotto «scultura» finivano 151 inrō di lacca, dove la
    scultura e' la tecnica del decoro; sotto «vernice» pugnali, elmi e un'arma
    da fuoco; sotto «carta» cofanetti coreani in madreperla.

    Una disciplina si potra' definire quando la base classifichera' i pezzi per
    tipo di oggetto con AAT (priorita' 1 dello studio sugli ambiti). Allora
    questo test andra' riscritto per verificare che le radici siano tipi di
    oggetto, non materiali: non va cancellato.
    """
    for a in CFG['ambiti']:
        if a['larghezza'] == 'disciplina':
            assert not a['radici'], (
                f"{a['id']}: una disciplina non si definisce con materie o tecniche. "
                f"Radici dichiarate: {[r['nome'] for r in a['radici']]}")


def test_ogni_livello_vuoto_dice_perche():
    """Un livello vuoto e' un silenzio delle fonti e si mostra come tale: deve
    portare il motivo, altrimenti sembra un guasto."""
    for a in CFG['ambiti']:
        if not a['radici']:
            assert a.get('attesa'), f"{a['id']}: nessuna radice e nessun motivo scritto"


def test_i_pezzi_si_contano_distinti():
    """Un pezzo che dichiara due materiali dello stesso ambito non va contato
    due volte. Fra ceramica e lacca i pezzi in comune non sono zero, quindi la
    somma delle radici e' maggiore dell'unione: se un giorno diventassero
    uguali, la deduplicazione si e' rotta oppure le prove non danno piu' un
    indirizzo per pezzo."""
    cat = A.leggi()[1]
    pq, pa = A.indice_radici(cat)
    i_cer, i_lac = pq['Q45621'], pq['Q81683']
    url_cer = set(A.tema(cat, i_cer))   # le posizioni dei pezzi: ognuno compare una volta nei file della base
    url_lac = set(A.tema(cat, i_lac))
    assert url_cer and url_lac, 'temi vuoti: i file della base non sono stati letti'
    comuni = url_cer & url_lac
    assert comuni, 'nessun pezzo in comune fra ceramica e lacca: deduplicazione sospetta'
    assert len(url_cer | url_lac) < len(url_cer) + len(url_lac)


def test_il_livello_calcolato_non_supera_la_somma_delle_radici():
    """Controllo aritmetico su ogni livello con dati: i pezzi distinti non
    possono essere piu' della somma dei pezzi delle sue radici."""
    cfg, cat = A.leggi()
    pq, pa = A.indice_radici(cat)
    for a in cfg['ambiti']:
        liv = A.livello(cat, pq, pa, a)
        somma = sum(r['pezzi'] for r in liv['radici'])
        assert liv['pezzi'] <= somma, f"{a['id']}: {liv['pezzi']} pezzi su {somma} dichiarati dalle radici"
        if liv['pezzi']:
            assert liv['con_luogo'] <= liv['pezzi'] and liv['con_data'] <= liv['pezzi']


if __name__ == '__main__':
    rossi = []
    for nome, f in list(globals().items()):
        if not nome.startswith('test_'):
            continue
        try:
            f()
        except AssertionError as e:
            rossi.append(nome)
            print(f'FALLITO  {nome}\n         {e}')
        else:
            print('ok', nome)
    print(f'\n{len(rossi)} falliti')
    raise SystemExit(1 if rossi else 0)
