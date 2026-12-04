"""Correzioni comuni ai lettori delle fonti che scrivono materia e tecnica in inglese (regola 1: una regola che vale
per una sola lingua sta nei lettori, non nella base).

Nel campo «medium» le fonti inglesi descrivono spesso anche il motivo raffigurato: «Porcelain with underglaze
cobalt-blue decoration of banana leaves». Ciò che segue «decoration of», «design of», «depicting» è il soggetto della
decorazione, non la materia: si toglie prima di riconoscere i materiali.
"""
import re

MOTIVO = re.compile(r'\b(?:decorations?|designs?|motifs?|scenes?|patterns?)\s+(?:of|with)\b.*$|\b(?:depicting|showing)\b.*$', re.I)


def materia(medium):
    """Il testo del campo «medium» senza la descrizione del motivo."""
    testo = MOTIVO.sub('', medium or '').strip(' ,;')
    return re.sub(r'\s+(?:with|and|in)$', '', testo, flags=re.I) or None


# «American», «America» da soli, nelle fonti statunitensi, sono gli Stati Uniti (decisione di Daniele, 3 dicembre 2026);
# non quando fanno parte di un nome più largo: Native American, Latin America, South America, Pre-Columbian…
AMERICANO = re.compile(r'(?<!Native )(?<!Latin )(?<!South )(?<!North )(?<!Central )(?<!Meso)(?<!Pre-Columbian )'
                       r'(?<!Spanish )(?<!African )(?<!Anglo-)\bAmeric(?:an|a)\b(?!\s+(?:Indian|Samoa|Virgin))')


def cultura(testo):
    """Il campo della cultura, con «American»/«America» da soli letti come Stati Uniti."""
    return AMERICANO.sub('United States', testo or '')


def tipo(testo):
    """Il nome dell'oggetto, ridotto al suo nome principale: «Covered incense box» resta intero (lo cerca la base) e
    porta come riserva «incense box» e «box»; «Cabinet with drawers» → «Cabinet»; «Blade and mounting for Dagger
    (Tantō)» → «Blade». Restituisce i candidati, dal più lungo al più corto."""
    s = re.sub(r'\([^)]*\)', ' ', testo or '')
    s = re.split(r'\s+(?:with|for|of|and|in|on|from|depicting|showing)\s+|[,;:]', s, maxsplit=1)[0].strip()
    parole = s.split()
    return [' '.join(parole[i:]) for i in range(len(parole))] if parole else []


# il metodo di datazione, quando il testo della data lo scrive: si riporta al nome del concetto Getty AAT
METODI_DATAZIONE = [(re.compile(r'radiocarbon|carbon[- ]?14|\bC[- ]?14\b', re.I), 'radiocarbon dating'),
                    (re.compile(r'dendrochronolog', re.I), 'dendrochronology'),
                    (re.compile(r'thermolumines', re.I), 'thermoluminescence dating')]


def metodo_datazione(testo):
    return next((m for r, m in METODI_DATAZIONE if r.search(testo or '')), '')
