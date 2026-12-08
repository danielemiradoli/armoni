"""Il luogo di produzione è un territorio, compatibile con le date (armoni/luoghi.py). Decisione del 1° dicembre 2026."""
import pytest

from armoni import luoghi as L


def luogo(testo, inizio, fine):
    r = [(q, m) for _, q, m in L.luoghi_di_produzione(testo, inizio, fine) if q]
    return (L.etichetta(r[0][0]), r[0][1]) if r else (None, None)


@pytest.mark.parametrize('testo,inizio,fine,atteso', [
    ('Korea', 1600, 1650, 'Corea'),                       # territorio, non la Corea del Sud
    ('Korean', 1600, 1650, 'Corea'),                      # anche dal gentilizio
    ('Korea', 1990, 2000, 'Corea del Sud'),               # lo stato vale se esisteva
    ('China', 1650, 1680, 'Cina'), ('中国', 1650, 1680, 'Cina'), ('Chinese', 1650, 1680, 'Cina'),
    ('Japan', 1650, 1700, 'Giappone (territorio attuale)'),   # nessun territorio omonimo: i confini di oggi, detti così
    ('France', 1750, 1760, 'Francia (territorio attuale)'),   # non il Quartiere Francese di New Orleans
    ('Iran', 1600, 1650, 'Iran (territorio attuale)'),
    ('한국 - 조선', 1392, 1897, 'Corea'),                      # 한국 non è un'epoca per un pezzo Joseon
])
def test_territorio_secondo_le_date(testo, inizio, fine, atteso):
    assert luogo(testo, inizio, fine)[0] == atteso


def test_senza_date_vale_il_territorio():
    assert luogo('Korea', None, None)[0] == 'Corea'


def test_le_epoche_non_sono_luoghi():
    # «Edo» e «Meiji» sono anche nomi di luoghi (Tokyo, un comune): per un pezzo di quell'epoca sono l'epoca
    assert luogo('Japan, Edo period (1615–1868)', 1615, 1868)[0] == 'Giappone (territorio attuale)'
    assert all(L.etichetta(q) not in ('Tokyo', 'Heguri') for _, q, _ in
               L.luoghi_di_produzione('Japan, Meiji period (1868–1912)', 1868, 1912) if q)


def test_gli_stati_storici_non_sono_luoghi():
    assert L.luoghi_di_produzione('Joseon', 1500, 1600) == [('joseon', None, 'entità politica (la tratta il vocabolario dei periodi), non luogo')]


def test_vince_chi_vince_non_gli_sconfitti():
    # scartata la Francia anacronistica, «French» non deve diventare un territorio d'oltremare
    assert 'Australi' not in (luogo('French', 1700, 1750)[0] or '')


def test_luoghi_accanto_ai_periodi():
    assert [L.etichetta(q) for _, q, _ in L.luoghi_di_produzione('Japan (Arita), Edo period', 1660, 1680) if q] == \
        ['Giappone (territorio attuale)', 'Arita']
    assert [L.etichetta(q) for _, q, _ in L.luoghi_di_produzione('조선 시대 한국', 1600, 1700) if q] == ['Corea']


def test_uno_stato_storico_non_e_un_luogo_neppure_dalla_riserva():
    assert L.come_luogo('Q9903', 1500, 1600)[0] is None   # la dinastia Ming


def test_un_nome_di_una_parola_poco_documentato_vuole_il_suo_paese():
    assert [q for _, q, _ in L.luoghi_di_produzione('Early Christian', 400, 500) if q] == []   # Early, Texas
    assert 'Arita' in [L.etichetta(q) for _, q, _ in L.luoghi_di_produzione('Japan (Arita)', 1660, 1680) if q]


def test_american_nelle_fonti_statunitensi():
    from armoni.fonti.inglese import cultura
    assert cultura('American') == 'United States' and cultura('Native American, Lakota') == 'Native American, Lakota'


def test_la_precisione_sta_fra_i_cinque_livelli():
    import json, comune
    p = json.load(open(L.V.DATI / 'luoghi_precisione.json', encoding='utf-8'))['precisione']
    fuori = {v for v in p.values()} - set(comune.PRECISIONE_LUOGO)
    assert not fuori, fuori
    assert L.precisione('Q668427') == 'citta' and L.precisione('territorio:Q17') == 'paese'
    assert L.scheda('Q160236')['precisione'] == 'istituzione'


def test_la_base_non_legge_i_file_della_vista():
    from pathlib import Path
    radice = Path(L.__file__).parent
    usano = [f.name for f in radice.rglob('*.py') if 'data/luoghi.csv' in f.read_text(encoding='utf-8')]
    assert not usano, usano


def test_un_pezzo_in_due_fili_e_un_solo_oggetto():
    # 14.135 righe nei file dell'Atlante, 14.117 oggetti nella base: 18 pezzi stanno sia nel blu sia nella lacca
    assert L.luogo_principale('Japan, Arita', 1660, 1680)[0] == 'Q668427'   # la città prima del suo paese


def test_lo_stato_di_allora():
    # Venezia nel 1750 stava nella Repubblica di Venezia (Wikidata); l'Italia di oggi era divisa fra più stati e lo si
    # dice senza sceglierne uno; nel 1900 Venezia è già in Italia, lo stesso paese di oggi: niente da aggiungere
    q, metodo, licenza, valore = L.stato_allora('Q641', 1750, 1760)
    assert L.etichetta(q) == 'Repubblica di Venezia' and licenza == 'CC0'
    q, metodo, licenza, valore = L.stato_allora('territorio:Q38', 1750, 1760)
    assert q is None and valore.startswith('uno fra') and 'Stato Pontificio' in valore and licenza == 'GPL-3.0'
    assert L.stato_allora('Q641', 1900, 1910)[0] is None
    # un nome di confine uguale a quello di uno stato nato dopo non vale («Illinois» su una carta del 1783)
    assert all(L.etichetta(L.stato_allora(q, 1760, 1780)[0] or 'Q1') != 'Illinois' for q in ('Q577511',))


def test_luoghi_di_ritrovamento_parole_dentro_nomi_lunghi():
    from armoni import luoghi as L
    trovati = lambda t: {q for _, q, _ in L.luoghi_di_ritrovamento(t) if q}
    assert trovati('Tomb 4, Sheikh Abd el-Qurna, Upper Egypt, Thebes, Egypt') == {'territorio:Q79'}  # non «Abd» → USA
    assert 'Q156358' not in trovati('Valley of the Kings, Thebes, Egypt')                          # non Kings County
    assert 'Q287779' in trovati('Lisht North, Memphite Region, Egypt')                             # El-Lisht sì


def test_le_citta_abitate_non_sono_siti_archeologici():
    """Una città abitata che contiene resti antichi non si pubblica come uno scavo (registro, 7 dicembre 2026).
    Atene, Il Cairo, Damasco e Colonia hanno una popolazione contata dal 1900 in poi; Cahokia, Eridu e Babilonia
    hanno solo una popolazione antica o senza data, e restano siti."""
    import json
    from pathlib import Path
    d = json.load(open(Path(L.__file__).parent / 'dati/luoghi_precisione.json', encoding='utf-8'))
    siti = set(d['siti_archeologici'])
    for q, nome in [('Q1524', 'Atene'), ('Q85', 'Il Cairo'), ('Q3766', 'Damasco'), ('Q365', 'Colonia')]:
        assert q not in siti and q in d['abitati'], f'{nome} è ancora un sito archeologico'
    for q, nome in [('Q333661', 'Cahokia'), ('Q210065', 'Eridu'), ('Q5684', 'Babilonia')]:
        assert q in siti, f'{nome} non è più un sito archeologico'
    assert not siti & set(d['abitati'])
