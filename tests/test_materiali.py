"""Materiali e tecniche: tabelle di corrispondenza dei lettori e riconoscimento fra i concetti Getty AAT."""
from armoni import vocabolari as V
from armoni.fonti.corrispondenze import concetti


def test_corrispondenze_verificate_sul_vocabolario():
    voci = V.vocabolario('concetto')[0]
    for nome in ('emuseum_materiali', 'colbase_materiali'):
        from armoni.fonti.corrispondenze import tabella
        for termine, qs in tabella(nome).items():
            assert all(q in voci for q in qs), (nome, termine)


def test_la_tabella_corregge_wikidata():
    # su Wikidata 도자기 è l'etichetta coreana di «porcelain», ma significa ceramica in generale
    assert concetti('emuseum_materiali', '도자기') == ['Q45621']
    assert concetti('emuseum_materiali', '도자기 - 청자') == ['Q830894', 'Q141645708']   # celadon: gres + invetriatura
    assert concetti('emuseum_materiali', '나무 - 소나무') == ['Q287']                    # la voce più specifica presente
    assert concetti('emuseum_materiali', '합성재질') == []                               # senza corrispondenza: resta testo


def materiali(testo):
    voci = V.vocabolario('concetto')[0]
    return {V.etichetta('concetto', q, ('en',)) for _, q, _ in V.trova(testo, 'concetto')
            if q and set(voci[q]['ambiti']) & {'materiale', 'tecnica'}}


def test_parole_sole_solo_come_nome_principale():
    assert 'porcelain' in materiali('Porcelain with reserve on cobalt blue ground')
    assert not materiali('there are modern ones at the end')        # alias di meditazione, Didone, prove non distruttive
    assert 'pewter' in materiali('Pewter')
    assert 'nacre' in materiali('lacquer with mother-of-pearl inlay')  # tre parole unite da trattino: non è una parola sola


def test_ogni_asserzione_porta_la_fonte_del_pezzo():
    # errore visto il 2 dicembre: un ciclo sui luoghi riusava il nome della variabile della fonte, e le asserzioni
    # risultavano «dette» da «dutch» o «korea»
    from armoni.asserzioni import asserzioni_pezzo
    o = dict(id='prova:1', fonte='prova', licenza='CC0', criterio='regola di prova', grado='documentato',
             cultura='Japan (Arita), Edo period', inizio=1660, fine=1680, origine=None, origine_dedotta=None,
             data_testo='1660–80', _custode=('Museo di prova', None), mercato=None, _dichiarati={},
             _materia=('Porcelain painted in cobalt blue with gold', None), tipo=None, periodi=[])
    a = asserzioni_pezzo(o, 'blu')
    assert {x['relazione'] for x in a} >= {'produzione.luogo', 'materiale'}
    assert {x['fonte'] for x in a} == {'prova'}


def test_il_motivo_decorativo_non_e_un_materiale():
    from armoni.fonti.inglese import materia
    assert materia('Porcelain with underglaze cobalt-blue decoration of banana leaves') == 'Porcelain with underglaze cobalt-blue'
    assert 'banana' not in materiali(materia('Porcelain with underglaze cobalt-blue decoration of banana leaves'))


def test_etichette_italiane_corrette():
    assert V.etichetta('concetto', 'Q1570182', ('it',)) == 'rivestimento'   # su Wikidata «film»


def test_il_tipo_dichiarato_dalla_fonte():
    from armoni.asserzioni import tipo_dichiarato
    from armoni.fonti.inglese import tipo
    from armoni import vocabolari as V
    nome = lambda testo: V.etichetta('concetto', tipo_dichiarato(tipo(testo), 'en')[1] or 'nessuno', ('en',))
    assert nome('Vessel') == 'vessel'                    # il recipiente, non la nave
    assert nome('Box') == 'box'                          # la scatola, non il box per bambini (in italiano)
    assert nome('Cabinet with drawers') == 'cabinetry'   # «drawers» non sono le mutande
    assert tipo_dichiarato(tipo('Blade and mounting for Dagger (Tantō)'), 'en')[0] == 'Blade'


def test_il_luogo_dalla_nazionalita_e_dedotto():
    from armoni.asserzioni import asserzioni_pezzo
    o = {'id': 'met:1', 'fonte': 'met', 'licenza': 'CC0', 'titolo': 'Side chair', 'cultura': '', 'inizio': 1760,
         'fine': 1770, 'data_testo': '1760-70', 'criterio': '', 'grado': 'dichiarato', 'origine': '',
         'origine_dedotta': '', 'tipo': '', 'url': '', 'mercato': '',
         '_nazionalita': 'United States', '_tipo_dichiarato': ['Side chair', 'chair'], '_lingua': 'en'}
    a = [x for x in asserzioni_pezzo(o, 'prova') if x['relazione'] == 'produzione.luogo']
    assert a and all(x['grado'] == 'dedotto' and 'nazionalità' in x['metodo'] for x in a)


def test_il_genere_d_immagine_nel_campo_della_tecnica():
    from armoni.asserzioni import asserzioni_pezzo
    from armoni.fonti.inglese import tipo
    base = {'id': 'met:2', 'fonte': 'met', 'licenza': 'CC0', 'titolo': 'Poster', 'cultura': 'French', 'inizio': 1890,
            'fine': 1895, 'data_testo': '1890-95', 'criterio': '', 'grado': 'dichiarato', 'origine': '',
            'origine_dedotta': '', 'tipo': '', 'url': '', 'mercato': '', '_lingua': 'en', '_tipo_dichiarato': ['Print']}
    tipi = lambda medium: {a['oggetto'] for a in asserzioni_pezzo(dict(base, _tipo_in_materia=tipo(medium),
                           _materia=(medium, None)), 'prova') if a['relazione'] == 'classificato_come'}
    assert len(tipi('Commercial color lithograph')) == 2   # stampa, e litografia a colori
    assert len(tipi('Silk')) == 1                           # la seta è un materiale, non un tipo


def test_acquaforte_e_una_tecnica_la_tela_un_materiale():
    # Wikidata mette l'acquaforte sotto «materiale» e sotto «tecnica»: la regola dichiarata la fa tecnica
    from armoni.asserzioni import asserzioni_pezzo
    base = {'id': 'met:3', 'fonte': 'met', 'licenza': 'CC0', 'titolo': 'Veduta', 'cultura': '', 'inizio': 1750,
            'fine': 1760, 'data_testo': '1750-60', 'criterio': '', 'grado': 'dichiarato', 'origine': '',
            'origine_dedotta': '', 'tipo': '', 'url': '', 'mercato': '', '_lingua': 'en'}
    rel = lambda medium: {(a['relazione'], a['oggetto']) for a in asserzioni_pezzo(dict(base, _materia=(medium, None)), 'prova')
                          if a['relazione'] in ('materiale', 'produzione.tecnica')}
    assert ('produzione.tecnica', 'tipo:Q186986') in rel('Etching') and not any(r == 'materiale' for r, _ in rel('Etching'))
    assert ('materiale', 'materiale:Q12321255') in rel('Oil on canvas')
