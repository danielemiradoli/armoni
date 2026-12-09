"""Guardie sul sistema comune delle pagine: tutte caricano lo stesso foglio di stile e la stessa barra di ArMoni,
e nessuna usa grandezze di carattere fuori dalla scala dichiarata in web/lib/armoni.css.

    python3 -m pytest atlante/tests/test_pagine.py"""
import re
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / 'web'
# pagina -> strumento che la pagina dichiara su <html data-strumento>
PAGINE = {'index.html': 'atlante', 'domanda/index.html': 'temi', 'ambiti.html': 'ambiti', 'relazioni.html': 'relazioni'}
# il codice di ogni pagina, dove gli stili possono stare anche nei modelli di testo
CODICE = {'index.html': ['atlante.js'], 'domanda/index.html': ['domanda/domanda.js'], 'ambiti.html': ['ambiti.js'],
          'relazioni.html': ['relazioni.js']}
SCALA = {12, 14, 16, 18, 24, 32, 42}
GRANDEZZA = re.compile(r'(?:font-size:\s*|font:\s*(?:italic\s+)?(?:\d{3}\s+)?)(\d+(?:\.\d+)?)px')


def test_ogni_pagina_usa_il_sistema_comune():
    for pagina, strumento in PAGINE.items():
        s = (WEB / pagina).read_text(encoding='utf-8')
        radice = '../' if '/' in pagina else ''
        assert f'href="{radice}lib/armoni.css"' in s, f'{pagina} non carica il foglio di stile comune'
        assert f'src="{radice}lib/barra.js"' in s, f'{pagina} non carica la barra di ArMoni'
        assert '<nav id="am-barra"' in s, f'{pagina} non ha il posto della barra'
        assert f'<html lang="it" data-strumento="{strumento}">' in s, f'{pagina} non dichiara lo strumento {strumento}'
        # il foglio comune viene prima dello stile della pagina, che così aggiunge e non riscrive
        assert s.index('lib/armoni.css') < s.index('<style>'), f'{pagina}: il foglio comune va prima dello stile proprio'


def test_la_barra_porta_a_pagine_che_esistono():
    barra = (WEB / 'lib/barra.js').read_text(encoding='utf-8')
    voci = re.findall(r"\{s: '(\w+)', nome: '[^']+', url: '([^']+)'", barra)
    assert {s for s, _ in voci} == set(PAGINE.values()), 'la barra e le pagine non nominano gli stessi strumenti'
    for _, url in voci:
        assert (WEB / (url + 'index.html' if url.endswith('/') else url)).exists(), f'la barra porta a {url}, che non esiste'


def test_le_grandezze_dei_caratteri_stanno_nella_scala():
    fuori = []
    for pagina, js in CODICE.items():
        for f in [pagina, *js]:
            for riga in (WEB / f).read_text(encoding='utf-8').splitlines():
                if '.font =' in riga:  # il testo disegnato sul globo segue la sua misura, non la scala delle pagine
                    continue
                fuori += [f'{f}: {v}px' for v in GRANDEZZA.findall(riga) if float(v) not in SCALA]
    assert not fuori, 'grandezze fuori scala: ' + ', '.join(sorted(set(fuori)))


def test_i_numeri_della_barra_sono_quelli_dei_dati():
    # la barra dice su quanti pezzi lavora ogni strumento: se i dati cambiano e il file no, mente
    import importlib.util, json
    spec = importlib.util.spec_from_file_location('universi', WEB.parent / 'src/universi.py')
    u = importlib.util.module_from_spec(spec); spec.loader.exec_module(u)
    pubblicato = json.load(open(WEB / 'lib/universi.json', encoding='utf-8'))
    assert pubblicato == u.misura(), 'lib/universi.json non è aggiornato: python3 atlante/src/universi.py'


def test_le_tappe_del_percorso_evidenziano_luoghi_che_esistono():
    # il Percorso evidenzia i luoghi con il loro codice nei dati: un nome o un codice che non c'è spegne la tappa
    import json
    js = (WEB / 'atlante.js').read_text(encoding='utf-8')
    tappe = js[js.index('const TAPPE = ['):js.index('\n];', js.index('const TAPPE = ['))]
    codici = [c for blocco in re.findall(r"hi: \[([^\]]*)\]", tappe) for c in re.findall(r"'([^']+)'", blocco)]
    assert codici, 'nessun luogo evidenziato trovato nelle tappe'
    luoghi = {l['id'] for l in json.load(open(WEB / 'luoghi.json', encoding='utf-8'))}
    mancano = sorted(set(codici) - luoghi)
    assert not mancano, f'tappe con luoghi che il filo blu non ha: {mancano}'


def test_ogni_fonte_dei_dati_sta_nella_pagina_delle_fonti_con_la_sua_licenza():
    # la compagna della guardia «ogni file pubblicato è dichiarato»: ogni fonte che compare nei dati ha la sua riga
    # nella tabella per chi legge, con una licenza scritta (proposta della base, 4 dicembre 2026)
    import json
    pagina = (WEB / 'fonti.html').read_text(encoding='utf-8')
    tabella = pagina[pagina.index('id="fonti-lettori"'):pagina.index('</table>', pagina.index('id="fonti-lettori"'))]
    fonti = {o['fonte'] for f in ('opere.json', 'fili/lacca/opere.json') for o in json.load(open(WEB / f, encoding='utf-8'))}
    for f in sorted(fonti):
        riga = re.search(rf'<tr data-fonte="{f}">(.*?)</tr>', tabella, re.S)
        assert riga, f'la fonte {f} è nei dati ma non nella pagina delle fonti'
        celle = re.findall(r'<td[^>]*>(.*?)</td>', riga.group(1), re.S)
        assert len(celle) >= 3 and celle[2].strip(), f'la fonte {f} non ha una licenza scritta'
    assert 'href="lib/armoni.css"' in pagina and '<nav id="am-barra"' in pagina, 'fonti.html non usa il sistema comune'


# Le quattro guardie che seguono stavano in test_atlante.py, che è della Base, ma leggono file delle Pagine
# (atlante.js, fonti.html). Spostate qui il 6 dicembre 2026 senza cambiare quello che controllano: se le Pagine
# cambiano il disegno, il test che si rompe è il loro. Leggono anche dati della Base (comune.py, opere.json), senza
# modificarli.
RADICE = WEB.parent.parent  # la cartella del repository, dove sta comune.py


def _comune():
    import sys
    if str(RADICE) not in sys.path:
        sys.path.insert(0, str(RADICE))
    import comune
    return comune


def test_interfaccia_e_comune_concordano_sugli_aloni():
    """L'interfaccia non può importare comune.py, quindi la costante è ripetuta in atlante.js. Questo test la tiene
    allineata, così la ripetizione è guardata invece di essere un rischio."""
    comune = _comune()
    js = (WEB / 'atlante.js').read_text(encoding='utf-8')
    m = re.search(r"const CON_ESTENSIONE = \[([^\]]*)\]", js)
    assert m, 'CON_ESTENSIONE non dichiarata in atlante.js'
    nel_js = tuple(x.strip().strip("'\"") for x in m.group(1).split(','))
    assert nel_js == comune.PRECISIONE_CON_ESTENSIONE, \
        f'atlante.js dice {nel_js}, comune.py dice {comune.PRECISIONE_CON_ESTENSIONE}'


def test_ogni_dato_pubblicato_sta_nella_pagina_delle_fonti():
    """Ogni file di dati che il sito pubblica deve comparire nella pagina delle fonti, con la sua licenza.

    Un file nuovo si aggiunge in un momento e la pagina delle fonti si aggiorna in un altro: in mezzo il sito
    distribuisce dati senza dire da dove vengono e a quali condizioni. È successo con i livelli degli ambiti,
    pubblicati il 3 dicembre e scritti nella pagina solo dopo. I file dei confini, delle terre e di «Cerca un tema»
    sono nominati per cartella, non uno per uno."""
    pagina = (WEB / 'fonti.html').read_text(encoding='utf-8')
    mancanti = [f.name for f in sorted(WEB.glob('*.json')) if f.name not in pagina]
    assert not mancanti, f'pubblicati ma non nella pagina delle fonti: {mancanti}'


def test_la_linea_del_tempo_prende_l_arco_dai_pezzi():
    """L'arco del tempo non è più scritto a mano (era 700 per il blu, -500 per la lacca): con l'archeologia un filo
    può partire dal III millennio a.C. Si verifica che la pagina ricavi l'arco dai pezzi e che i passi dichiarati
    vadano davvero dal decennio al millennio."""
    import json
    js = (WEB / 'atlante.js').read_text(encoding='utf-8')
    assert 'function arcoDaiPezzi' in js and 'arcoDaiPezzi(O)' in js, \
        'la pagina non ricava l\'arco del tempo dai pezzi'
    m = re.search(r'const PASSI = \[([^\]]*)\]', js)
    assert m, 'i passi della scala non sono dichiarati'
    passi = [int(x) for x in m.group(1).split(',')]
    assert passi == sorted(passi) and passi[0] <= 10 and passi[-1] >= 1000, \
        f'i passi devono andare dal decennio al millennio, sono {passi}'
    # il filo della lacca ha i pezzi più antichi (scavi di Lelang, Bagan)
    pezzi = [o for f in ('opere.json', 'fili/lacca/opere.json') for o in json.load(open(WEB / f, encoding='utf-8'))]
    piu_antico = min(o['inizio'] for o in pezzi if o['inizio'] is not None)
    assert piu_antico < 0, (
        f'il pezzo più antico è del {piu_antico}: se nessun filo arriva prima di Cristo '
        'questo test non prova più niente')


def test_la_mappa_disegna_la_cella_e_non_un_cerchio():
    """La pagina deve disegnare la cella che sta nel file, non ricavarsi un'area da sé. Il cerchio di 25 km della
    prima versione aveva il centro sullo scavo, quindi lo rivelava lo stesso: non deve tornare."""
    js = (WEB / 'atlante.js').read_text(encoding='utf-8')
    assert 'RAGGIO_SITO_KM' not in js, 'il cerchio attorno al punto è tornato'
    assert "const [s, o, n, e] = l.cella;" in js, 'la mappa non disegna la cella del file'
    assert "g.l.precisione === 'citta' && !g.l.sito_archeologico" in js, \
        'un sito archeologico può ancora diventare un cerchio pieno'


def test_la_scheda_del_pezzo_mostra_lo_stato_di_allora_come_dato_dedotto():
    """Lo stato di allora (`stato_allora` in opere.json, nota della Base del 9 dicembre 2026) è un dato dedotto: la
    scheda del pezzo lo mostra accanto al luogo con il segno «ArMoni», dice che il catalogo non lo scrive e lascia
    leggere il metodo e la licenza di ogni voce. Il test controlla anche che i dati abbiano i campi che la pagina
    legge: se la Base li rinomina, la riga sparirebbe senza errori."""
    import json
    js = (WEB / 'atlante.js').read_text(encoding='utf-8')
    assert 'function statoAllora' in js, 'la pagina non sa mostrare lo stato di allora'
    corpo = js[js.index('function statoAllora'):js.index('function scheda(')]
    for campo in ('x.stato_allora', 's.nome', 's.id', 's.metodo', 's.licenza'):
        assert campo in corpo, f'la scheda non legge {campo}'
    assert "src('ArMoni'" in corpo and 'non scritto dal catalogo' in corpo, 'la scheda non dice che è un dato dedotto'
    assert '<details>' in corpo, 'il metodo non si può leggere dalla scheda'
    scheda = js[js.index('function scheda('):js.index('function', js.index('function scheda(') + 10)]
    assert '${statoAllora(x)}' in scheda, 'la scheda del pezzo non chiama statoAllora'
    assert scheda.index("Luogo d'origine") < scheda.index('${statoAllora(x)}') < scheda.index('Dove si trova oggi'), \
        'lo stato di allora deve stare accanto al luogo d\'origine'
    voci = [v for f in ('opere.json', 'fili/lacca/opere.json') for o in json.load(open(WEB / f, encoding='utf-8'))
            for v in (o.get('stato_allora') or [])]
    assert voci, 'nessun pezzo ha lo stato di allora: il test non prova niente'
    for v in voci:
        assert v.keys() >= {'nome', 'id', 'metodo', 'licenza'} and v['nome'] and v['metodo'] and v['licenza'], \
            f'una voce di stato_allora non ha i campi che la scheda legge: {v}'


if __name__ == '__main__':
    import sys
    falliti = 0
    for nome, f in list(globals().items()):
        if nome.startswith('test_'):
            try:
                f(); print('ok  ', nome)
            except AssertionError as e:
                falliti += 1; print('NO  ', nome, e)
    sys.exit(1 if falliti else 0)
