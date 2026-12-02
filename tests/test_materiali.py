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
