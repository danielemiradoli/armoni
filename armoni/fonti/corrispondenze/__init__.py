"""Tabelle di corrispondenza dei lettori: il vocabolario controllato di una fonte → concetti del modello (vedi LEGGIMI.md)."""
import csv
from functools import lru_cache
from pathlib import Path

CARTELLA = Path(__file__).parent


@lru_cache(None)
def tabella(nome):
    return {r['termine']: r['concetti'].split(';') for r in csv.DictReader(open(CARTELLA / f'{nome}.csv', encoding='utf-8'))}


def concetti(nome, termine):
    """Concetti per una voce; per le voci gerarchiche («나무 - 소나무») vale la più specifica presente nella tabella.
    [] se la voce non ha corrispondenza: resta testo."""
    t = tabella(nome)
    parti = [p.strip() for p in (termine or '').split(' - ')]
    for n in range(len(parti), 0, -1):
        if ' - '.join(parti[:n]) in t:
            return t[' - '.join(parti[:n])]
    return []
