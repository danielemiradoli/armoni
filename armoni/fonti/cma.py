"""Cleveland Museum of Art, Open Access CSV (CC0). File: atlante/data/raw/cma_data.csv"""
from .. import immagini as I
from .inglese import materia as materia_inglese, cultura as cultura_inglese, tipo as tipo_inglese, metodo_datazione
from .. import GREZZI
FILE = ('cma_data.csv',)  # i file grezzi, dentro atlante/data/raw: la loro data è la data del prelievo
from ..testo import anno

SEDE = 'Q657415'  # Cleveland Museum of Art
_CACHE = {}


def tabella():
    if 'df' not in _CACHE:
        import pandas as pd
        _CACHE['df'] = pd.read_csv(GREZZI / 'cma_data.csv', dtype=str, low_memory=False).fillna('')
    return _CACHE['df']


def schede(ctx):
    df = ctx.prefiltra(tabella())
    cols = list(df.columns)
    for row in df.itertuples(index=False, name=None):
        d = dict(zip(cols, row))
        cult = d['culture']
        yield dict(campi=d, id='cma:' + d['id'], fonte='cma', titolo=d['title'], cultura=cultura_inglese(cult), lingua='en', tipo_dichiarato=tipo_inglese(d['type']),
                   data_testo=d['creation_date'], inizio=anno(d['creation_date_earliest']),
                   fine=anno(d['creation_date_latest']), tecnica=d['technique'], materia=materia_inglese(d['technique']), tipo_in_materia=tipo_inglese(d['technique']), classe=d['type'],
                   centro=' | '.join([cult, d['title']]), paese=cult.split(',')[0],
                   url=d['url'], sede=SEDE, wikidata='', ritrovamento_testo=cultura_inglese(d.get('find_spot') or ''),
                   metodo_datazione=metodo_datazione(d['creation_date']),
                   # i metadati sono CC0 per tutto il dataset, anche per le opere protette (README di
                   # ClevelandMuseumArt/openaccess, verificato il 4 dicembre 2026); share_license_status è l'immagine
                   licenza='CC0' if d['share_license_status'] == 'CC0' else
                   'metadati CC0; immagine: ' + (d['share_license_status'] or 'diritti non dichiarati'),
                   artefice=d.get('creators', ''),
                   immagine=d['image_web'] if d['share_license_status'] == 'CC0' and d['image_web'] else '',
                   immagine_licenza=I.LICENZE['cma'] if d['share_license_status'] == 'CC0' and d['image_web'] else '',
                   immagine_motivo='' if d['image_web'] else 'la fonte non ha una fotografia' if d['share_license_status'] == 'CC0'
                   else 'immagine protetta (' + (d['share_license_status'] or 'diritti non dichiarati') + ')')
