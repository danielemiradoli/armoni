"""Guardie sui livelli degli ambiti.

Eseguire dopo src/ambiti.py, in uno dei due modi:
    python3 -m pytest atlante/tests
    python3 atlante/tests/test_ambiti.py
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))
import ambiti as A  # noqa: E402

CFG = json.load(open(ROOT / 'data/ambiti.json', encoding='utf-8'))


def senza_commenti(t: str) -> str:
    """Il testo del codice senza i commenti: un esempio scritto in un commento
    («un pezzo di lacca…») non e' un nome scritto a mano nel codice."""
    t = re.sub(r'/\*.*?\*/', ' ', t, flags=re.S)        # /* ... */ di JS e CSS
    t = re.sub(r'<!--.*?-->', ' ', t, flags=re.S)        # commenti HTML
    t = re.sub(r'(?m)^\s*//.*$', ' ', t)                 # righe // di JS
    return re.sub(r'--[a-z0-9]+', ' ', t)                # i nomi dei colori: --vetro non e' l'ambito «vetro»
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


def test_il_file_pubblicato_e_aggiornato():
    """web/ambiti.json deve dire gli stessi numeri di un calcolo fatto adesso.

    L'ERRORE TROVATO IL 3 DICEMBRE 2026. Il file pubblicato con il primo commit
    dei livelli era stato calcolato prima che la base ripubblicasse i suoi file
    per «Cerca un tema». I numeri non erano sbagliati per colpa del calcolo:
    erano le misure di un catalogo precedente, e nessuno se ne accorgeva perche'
    un file vecchio ha la stessa forma di un file giusto. Il «vetro» diceva 64
    pezzi dove il catalogo di oggi ne dichiara 54.

    Questo test confronta il file con un calcolo rifatto sugli stessi file che la
    pagina legge: se qualcuno rigenera la base e non rilancia src/ambiti.py,
    fallisce qui invece di essere letto da uno studente.
    """
    pubblicato = json.load(open(ROOT / 'web/ambiti.json', encoding='utf-8'))
    cfg, cat = A.leggi()
    pq, pa = A.indice_radici(cat)
    for a, pub in zip(cfg['ambiti'], pubblicato['livelli']):
        assert a['id'] == pub['id'], 'ordine diverso fra configurazione e file pubblicato'
        ora = A.livello(cat, pq, pa, a)
        for k in ('pezzi', 'con_data', 'con_luogo'):
            assert ora[k] == pub[k], (
                f"{a['id']}: nel file {k}={pub[k]}, ricalcolato {ora[k]}. "
                f"Rilancia `python3 atlante/src/ambiti.py`.")
        assert len(ora['luoghi']) == len(pub['luoghi']), f"{a['id']}: luoghi diversi"


def test_la_pagina_legge_la_configurazione_e_non_nomina_gli_ambiti():
    """La pagina e' una vista: l'elenco degli ambiti, le larghezze e i motivi dei
    livelli vuoti stanno in data/ambiti.json. Se un nome di ambito finisse scritto
    a mano nel codice della pagina, aggiungerne uno vorrebbe dire modificare il
    codice, e i due elenchi comincerebbero a divergere in silenzio."""
    for f in ('web/ambiti.js', 'web/ambiti.html'):
        t = senza_commenti((ROOT / f).read_text(encoding='utf-8')).lower()
        for a in CFG['ambiti']:
            for parola in (a['id'], a['nome']):
                assert parola.lower() not in t, f"{f} nomina l'ambito {parola!r}"
        assert 'attesa' in t or f.endswith('.html'), f'{f}: il motivo di un livello vuoto non si mostra'


def test_le_tinte_dei_livelli_esistono_nel_foglio_di_stile():
    """Le tinte dei livelli accesi sono dichiarate una volta sola, nel CSS della
    pagina; ambiti.js le nomina. Se una mancasse, il livello si disegnerebbe con
    un colore vuoto e il cerchio sparirebbe senza errori."""
    js = (ROOT / 'web/ambiti.js').read_text(encoding='utf-8')
    html = (ROOT / 'web/ambiti.html').read_text(encoding='utf-8')
    tinte = re.search(r'const TINTE = \[(.*?)\];', js).group(1)
    tinte = re.findall(r"'(--[a-z0-9]+)'", tinte)
    assert tinte, 'ambiti.js non dichiara nessuna tinta'
    for v in tinte:
        assert f'{v}:' in html, f'{v} non e\' definita nel CSS di ambiti.html'
    assert 'MAX_ACCESI = TINTE.length' in js, 'i livelli accesi non sono limitati alle tinte dichiarate'


def test_la_radice_dice_quello_che_dice_il_sommario_della_base():
    """Il livello calcolato qui e il sommario che la base pubblica per lo stesso
    concetto devono contare allo stesso modo.

    Serve perche' la pagina legge due fonti diverse senza dirlo all'utente: la
    radice di un livello viene da web/ambiti.json (calcolato qui, che toglie i
    doppioni fra piu' radici), un concetto dentro l'albero viene dal sommario della
    base. Se le due regole divergessero — per esempio sul tempo, dove la base tiene
    solo le datazioni abbastanza strette — scendendo di un passo i numeri
    cambierebbero senza che nessuna riga sia sbagliata. E' la forma piu' tipica di
    due scatole che sembrano parlarsi."""
    cfg, cat = A.leggi()
    pq, pa = A.indice_radici(cat)
    provati = 0
    for a in cfg['ambiti']:
        if len(a['radici']) != 1:
            continue                      # con piu' radici i doppioni li toglie solo src/ambiti.py
        liv = A.livello(cat, pq, pa, a)
        if not liv['pezzi']:
            continue
        i = liv['radici'][0]['i']
        s = A._pacchetto('temi', cat['concetti'][i]['f'])[str(i)]
        senza_luogo = sum(f[8] for f in s['fonti'])
        assert liv['pezzi'] == s['n'], f"{a['id']}: pezzi {liv['pezzi']} contro {s['n']}"
        assert liv['con_data'] == s['nd'], f"{a['id']}: con una data {liv['con_data']} contro {s['nd']}"
        assert liv['con_luogo'] == s['n'] - senza_luogo, f"{a['id']}: con un luogo"
        assert liv['vaghi'] == s['vaghi'], f"{a['id']}: datazioni larghe {liv['vaghi']} contro {s['vaghi']}"
        assert dict(liv['quarti']) == {int(k): v for k, v in s['q'].items()}, f"{a['id']}: il tempo non coincide"
        scritti_qui = {l['nome']: l['scritto'] for l in liv['luoghi']}
        scritti_la = {cat['concetti'][j]['e'][0]: w for j, _, w in s['lu']
                      if cat['concetti'][j].get('lat') is not None}
        assert scritti_qui == scritti_la, f"{a['id']}: i luoghi scritti dalla fonte non coincidono"
        provati += 1
    assert provati >= 3, 'troppo pochi livelli con una radice sola: il confronto non prova niente'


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
