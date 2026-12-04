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
