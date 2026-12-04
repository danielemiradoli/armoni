"""Il nucleo comune di ArMoni: fili come configurazione, un lettore per fonte, gazzettieri come dati."""
import re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from armoni import filo  # noqa: E402
from armoni.fonti import LETTORI  # noqa: E402
from armoni.testo import gazzettiere, trova  # noqa: E402

FILI = [p.stem for p in filo.FILI.glob('*.toml')]


def test_ogni_filo_si_carica_e_ogni_fonte_ha_un_lettore():
    assert {'blu', 'lacca'} <= set(FILI)
    for n in FILI:
        cfg = filo.carica(n)
        if cfg.get('collezione'):  # una collezione intera: nessun criterio, nessuna vista dell'Atlante
            assert cfg['inclusione'].get('tutto') and all(f in LETTORI for f in cfg['fonti']), n
            continue
        for chiave in ('nome', 'titolo', 'uscita', 'centri', 'paesi', 'inclusione', 'fonti'):
            assert chiave in cfg, (n, chiave)
        for fonte, fr in cfg['fonti'].items():
            assert fonte in LETTORI, (n, fonte)
            reg = {**cfg['inclusione'], **fr}
            assert reg.get('dichiarato') and reg.get('criterio') and reg.get('testo'), (n, fonte)
            for k in ('dichiarato', 'escludi', 'imitazione', 'salvo'):
                if reg.get(k):
                    re.compile(reg[k])


def test_gazzettieri_validi():
    for g in filo.ATLANTE.parent.joinpath('armoni/gazzettiere').glob('*.csv'):
        for luogo, pat in gazzettiere(g.stem):
            assert luogo and re.compile(pat)


def _includi(n, fonte, **campi):
    cfg = filo.carica(n)
    r = filo.includi({'campi': campi}, {**cfg['inclusione'], **cfg['fonti'][fonte]})
    return r[:2] if r else None


def test_regole_blu():
    assert _includi('blu', 'met', Medium='Porcelain painted in underglaze cobalt blue')[0] == 'documentato'
    assert _includi('blu', 'met', Medium='Tin-glazed earthenware', Title='Plate', **{'Object Name': 'Plate', 'Culture': 'Dutch, Delft'})[0] == 'ipotetico'
    assert _includi('blu', 'met', Medium='Earthenware', Culture='Mexico, Puebla') is None   # Puebla da sola non basta
    assert _includi('blu', 'wd', testo='sky blue glaze bowl') is None                     # monocromo
    assert _includi('blu', 'wd', testo='underglaze blue, sky blue glaze') [0] == 'documentato'
    assert _includi('blu', 'colbase', titolo='色絵皿', parole='染付', categoria='陶磁')[0] == 'ipotetico'
    assert _includi('blu', 'emuseum', **{'명칭': '백자 청화 매화문 항아리'})[1].startswith('blu dichiarato nel nome')


def test_regole_lacca():
    assert _includi('lacca', 'met', Medium='Lacquer on wood, gold maki-e')[0] == 'documentato'
    assert _includi('lacca', 'met', Medium='Nitrocellulose lacquer on canvas') is None
    assert 'imitazione' in _includi('lacca', 'met', Medium='Japanned tinplate')[1]
    assert _includi('lacca', 'emuseum', **{'재질': '나무 - 옻칠', '명칭': '소반'})[1] == 'lacca dichiarata nel materiale: «칠»'


def test_gazzettieri_diversi_per_filo():
    cfg = filo.carica('lacca')
    centri = gazzettiere(*cfg['centri'])
    assert trova(centri, 'Edo period (1615–1868)') is None           # Edo è un'epoca
    assert trova(centri, 'Ryūkyū Islands') == 'Okinawa'


def test_periodi_in_ogni_lingua():
    from armoni import periodi as P
    edo = 'Q184963'
    for t in ['Edo period (1615–1868)', '江戸時代後半 / 18世紀', 'middle Edo period', 'periodo Edo']:
        assert any(q == edo for _, q, _ in P.riconosci(t, 1700, 1750)), t
    assert [q for _, q, _ in P.riconosci('조선', 1600, 1700)] == ['Q28179']
    assert [q for _, q, _ in P.riconosci('明時代・17世紀', 1600, 1640)] == ['Q9903']
    assert [q for _, q, _ in P.riconosci('Qing dynasty (1644–1911), Kangxi period (1662–1722)', 1662, 1722)][0] == 'Q8733'
    assert P.riconosci('18th century', 1700, 1799) == []                        # un secolo non è un periodo
    assert [m for _, q, m in P.riconosci('Meiji period', 1600, 1650)] == ['date incompatibili']


def test_la_precisione_delle_date_e_relativa_all_epoca():
    import comune
    assert comune.data_precisa(1700, 1760) and not comune.data_precisa(1700, 1800)
    assert comune.data_precisa(-3000, -2600)       # 400 anni nel 3000 a.C.: entro un decimo dell'età
    assert not comune.data_precisa(-3000, -2000)
    assert not comune.data_precisa(None, None)


def test_il_met_separa_produzione_e_ritrovamento():
    from armoni.fonti.met import geografia
    d = {'Geography Type': 'From', 'Locale': 'Lisht North', 'City': '', 'Subregion': '', 'Region': 'Memphite Region',
         'State': '', 'County': '', 'Country': 'Egypt'}
    assert geografia(d) == ('', 'Lisht North, Memphite Region, Egypt')
    d = dict(d, **{'Geography Type': 'Made in|Excavated in', 'Locale': '|Nishapur', 'Region': '|', 'Country': 'Iran|Iran'})
    assert geografia(d) == ('Iran', 'Nishapur, Iran')


def test_i_resti_umani_non_entrano_nelle_schede():
    from armoni.filo import resti_umani
    assert resti_umani({'_tipo_dichiarato': ['mummy'], '_lingua': 'en', '_materia': ('', None)})
    assert resti_umani({'_tipo_dichiarato': ['object'], '_lingua': 'en', '_materia': ('human bone', None)})
    assert not resti_umani({'_tipo_dichiarato': ['bowl'], '_lingua': 'en', '_materia': ('bone, wood', None)})


def test_il_metodo_di_datazione_si_legge_nel_testo_della_data():
    from armoni.fonti.inglese import metodo_datazione
    assert metodo_datazione('660–880 (radiocarbon date, 95% probability)') == 'radiocarbon dating'
    assert metodo_datazione('ca. 1750') == ''


def test_un_sito_archeologico_si_pubblica_come_cella_della_griglia():
    import comune
    (la, lo), (s, o, n, e) = comune.cella_sito(41.7556, 12.2917)          # Ostia
    assert (la, lo) == (41.75, 12.25) and (s, o, n, e) == (41.7, 12.2, 41.8, 12.3)
    assert comune.cella_sito(41.71, 12.21)[0] == (la, lo)                  # due punti della stessa cella: stesso centro
    assert comune.cella_sito(-13.1631, -72.5450)[0] == (-13.15, -72.55)    # sud e ovest: la cella contiene il punto
    assert s <= 41.7556 < n and o <= 12.2917 < e


def test_l_immagine_ha_la_sua_licenza_distinta_dai_metadati(monkeypatch):
    from armoni import immagini as I
    assert I.da_api('met', '1', False)['immagine'] == ''                       # non di pubblico dominio: niente immagine
    monkeypatch.setitem(I._CACHE, 'met', {'2': {'id': '2', 'immagine': 'https://images.metmuseum.org/x.jpg', 'pubblico_dominio': True},
                                          '3': {'id': '3', 'immagine': 'https://images.metmuseum.org/y.jpg', 'pubblico_dominio': False}})
    d = I.da_api('met', '2', True)
    assert d['immagine'].endswith('x.jpg') and d['immagine_licenza'].startswith('CC0')
    assert I.da_api('met', '3', True)['immagine'] == ''                       # l'API dice che non è più di pubblico dominio
    assert I.da_api('met', '4', True)['immagine_motivo'].startswith('indirizzo')  # non ancora chiesto: lo si dice


def test_la_fotografia_in_linked_art_e_valida():
    from armoni import linkedart as LA
    e = {'oggetto:x': dict(nome='Coppa', qid=None, dati={})}
    a = dict(grado='dichiarato', oggetto=None, fonte='met', metodo='m', licenza='CC0', prova='')
    r = LA.oggetto('oggetto:x', [dict(a, relazione='immagine', valore='https://images.metmuseum.org/x.jpg'),
                                 dict(a, relazione='immagine.licenza', valore='CC0')], e)
    assert not LA.errori(r)
    assert r['representation'][0]['digitally_shown_by'][0]['access_point'][0]['id'].endswith('x.jpg')
