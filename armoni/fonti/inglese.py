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
