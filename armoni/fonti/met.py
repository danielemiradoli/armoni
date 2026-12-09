"""Metropolitan Museum of Art, Open Access CSV (CC0). File: atlante/data/raw/MetObjects.csv"""
from .. import immagini as I
from .inglese import materia as materia_inglese, cultura as cultura_inglese, tipo as tipo_inglese, metodo_datazione
from .. import GREZZI
FILE = ('MetObjects.csv',)  # i file grezzi, dentro atlante/data/raw: la loro data è la data del prelievo
import re

from ..testo import anno

SEDE = 'Q160236'  # Metropolitan Museum of Art
_CACHE = {}


def tabella():
    """Il CSV si legge una volta per esecuzione, anche se lo usano più fili."""
    if 'df' not in _CACHE:
        import pandas as pd
        _CACHE['df'] = pd.read_csv(GREZZI / 'MetObjects.csv', dtype=str, low_memory=False).fillna('')
    return _CACHE['df']


# I campi geografici del Met sono liste parallele, separate da «|», e «Geography Type» dice che cosa sono
# (https://metmuseum.github.io/, campo geographyType). Si dividono in due: dove il pezzo è stato fatto e dove è stato
# trovato. «From» (quasi solo nell'arte egizia) e «Excavated in», «Found» sono il luogo di ritrovamento o di
# provenienza, non di produzione.
GEO = ('Locale', 'City', 'Subregion', 'Region', 'State', 'County', 'Country')
TROVATO = re.compile(r'excavat|found|\bfrom\b', re.I)


def geografia(d):
    """(testo del luogo di produzione, testo del luogo di ritrovamento) dai campi geografici del Met."""
    tipi = d['Geography Type'].split('|')
    colonne = {c: d[c].split('|') for c in GEO}
    fatto, trovato = [], []
    for i, tipo in enumerate(tipi):
        parti = [colonne[c][i].strip() for c in GEO if i < len(colonne[c]) and colonne[c][i].strip()]
        if parti:
            (trovato if TROVATO.search(tipo) else fatto).append(', '.join(parti))
    if not tipi or tipi == ['']:  # nessun tipo: i campi valgono come prima, per la produzione
        fatto = [', '.join(x for x in (d['City'], d['State'], d['Region'], d['Country']) if x)]
    return ' | '.join(x for x in fatto if x), ' | '.join(trovato)


def schede(ctx):
    df = ctx.prefiltra(tabella())
    cols = list(df.columns)
    for row in df.itertuples(index=False, name=None):
        d = dict(zip(cols, row))
        cult = cultura_inglese(d['Culture'])
        fatto, trovato = geografia(d)
        # 0–0 senza una data scritta vuol dire «data non indicata», non l'anno zero
        senza_data = d['Object Begin Date'] in ('0', '') and d['Object End Date'] in ('0', '') and not d['Object Date'].strip()
        yield dict(campi=d, id='met:' + d['Object ID'], fonte='met', titolo=d['Title'] or d['Object Name'],
                   cultura=cult, data_testo=d['Object Date'], inizio=None if senza_data else anno(d['Object Begin Date']),
                   fine=None if senza_data else anno(d['Object End Date']), tecnica=d['Medium'], materia=materia_inglese(d['Medium']), tipo_in_materia=tipo_inglese(d['Medium']), classe=d['Classification'],
                   centro=' | '.join([d['City'], d['State'], d['Region'], cult, d['Title'], d['Period']]),
                   paese=' | '.join([d['Country'], cult.split(',')[0], d['Period'], d['Dynasty']]),
                   luogo_testo=' | '.join(x for x in (cultura_inglese(fatto), cult) if x),
                   ritrovamento_testo=cultura_inglese(trovato), ritrovamento_contesto=d['Excavation'],
                   metodo_datazione=metodo_datazione(d['Object Date']),
                   url=d['Link Resource'], sede=SEDE,
                   # l'immagine: l'indirizzo lo dà solo l'API (armoni/immagini.py, passo 1); CC0 solo se pubblico dominio
                   **I.da_api('met', d['Object ID'], d['Is Public Domain'] == 'True'),
                   licenza='CC0' if d['Is Public Domain'] == 'True' else 'metadati CC0; immagine non di pubblico dominio',
                   wikidata=d['Object Wikidata URL'].rsplit('/', 1)[-1] if d['Object Wikidata URL'] else '',
                   # dichiarati dal catalogo, per le asserzioni: periodo e artefice
                   periodo=d['Period'], dinastia=d['Dynasty'], artefice=d['Artist Display Name'],
                   lingua='en', tipo_dichiarato=tipo_inglese(d['Object Name'] or d['Classification']),
                   nazionalita=cultura_inglese(next((x.strip() for x in d['Artist Nationality'].split('|') if x.strip()), '')))
