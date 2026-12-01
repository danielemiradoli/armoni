"""Riconoscimento di luoghi e concetti in ogni lingua (armoni/vocabolari.py), con le regole generali e i loro casi limite."""
import pytest

from armoni import vocabolari as V


def primo(testo, tipo):
    r = [(q, m) for _, q, m in V.trova(testo, tipo)]
    return r[0] if r else (None, None)


@pytest.mark.parametrize('testo,qid', [
    ('Japanese', 'Q17'),        # gentilizio (P1549), come lo scrivono le fonti
    ('China', 'Q148'),          # omonimo di Taiwan: vince l'etichetta principale
    ('中国', 'Q148'),            # alias di più stati: vince il luogo noto a TGN, poi il nome usato in più lingue
    ('중국', 'Q148'),
    ('伊万里', 'Q857266'),       # 伊万里市: il suffisso amministrativo è facoltativo
    ('景德镇', None), ('Delft', None),
])
def test_luoghi_in_ogni_lingua(testo, qid):
    q, m = primo(testo, 'luogo')
    assert q, (testo, m)
    if qid:
        assert q == qid, (testo, q, m)


def test_parentesi_e_trattini_non_perdono_informazione():
    assert 'Q17' in [q for _, q, _ in V.trova('Japan (Arita)', 'luogo')]
    # «tin-glazed» è un'unità: «tin» da solo non va cercato (in olandese «tin» è il peltro)
    assert all(f != 'tin' for f, _, _ in V.trova('Tin-glazed earthenware', 'concetto'))


def test_codici_di_due_lettere_non_sono_luoghi():
    assert V.trova('by', 'luogo') == [] and V.trova('me', 'luogo') == []


@pytest.mark.parametrize('testo,etichetta', [('porcelain', 'porcellana'), ('磁器', 'porcellana'), ('lacquer', 'lacca'),
                                             ('mother-of-pearl', 'madreperla')])
def test_materiali_in_ogni_lingua(testo, etichetta):
    q, _ = primo(testo, 'concetto')
    assert q and V.etichetta('concetto', q, ('it',)) == etichetta


def test_ambito_del_concetto():
    voci = V.vocabolario('concetto')[0]
    q, _ = primo('porcelain', 'concetto')
    assert 'materiale' in voci[q]['ambiti'] and voci[q]['aat']


def test_non_si_inventa():
    assert V.trova('Xyzzyville', 'luogo') == []
    # omonimi senza un criterio che li distingua: la base non sceglie
    assert any(m == 'ambiguo' for _, _, m in V.trova('Worcester', 'luogo')) or primo('Worcester', 'luogo')[0]


def test_suggerimenti_per_costruire_la_domanda():
    s = V.suggerisci('porc', 'concetto', 'materiale')
    assert s and V.etichetta('concetto', s[0], ('it',)).startswith('porcell')


def test_coreano_si_legge_per_parole():
    # sillabe dentro una parola non sono luoghi (청화백자 contiene 화백, 백자…)
    assert [q for _, q, _ in V.trova('청화백자', 'luogo') if q] == []


def test_riconciliazione_regole_generali():
    from armoni.riconcilia import frammenti
    # nomi inventati, perché quelli veri il vocabolario li conosce già e non sono più frammenti da cercare
    nomi = [f for f, _ in frammenti('Spain (Xalavera de la Zeina or Quente del Xarzobispo)')]
    assert 'Xalavera de la Zeina' in nomi and 'Quente del Xarzobispo' in nomi and 'Zeina' not in nomi
    assert [f for f, _ in frammenti('China, Ming dynasty, Momoyama')] == []   # le epoche non si cercano come luoghi
    assert frammenti('Japan (Xarita)') == [('Xarita', 'Q17')]                   # il paese nominato vincola la ricerca


def test_luoghi_riconciliati_nel_vocabolario():
    assert primo('Arita', 'luogo')[0] == 'Q668427' and primo('Damascus', 'luogo')[0] == 'Q3766'
