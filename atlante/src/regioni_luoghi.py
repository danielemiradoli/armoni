"""Aggiunge la macro-regione a ogni luogo dei fili (web/luoghi.json, web/fili/*/luoghi.json).

Stessa regola dei contesti (contesti.macroregioni): il paese di oggi, confini 2010, che contiene il punto;
così una ricerca «per provenienza» usa le stesse undici regioni per oggetti e fenomeni.
Si esegue dopo build.py e filo_lacca.py."""
import json
from collections import Counter
from pathlib import Path

from shapely.geometry import shape
from shapely.strtree import STRtree

import contesti

ROOT = Path(__file__).resolve().parent.parent
# Punti che la regola non assegna: il centro del paese cade in mare, oppure il nome
# del 2010 manca dalla tabella. La chiave e' l'identificativo Wikidata del luogo; i
# nomi restano scritti accanto perche' un QID da solo non si legge.
#
# Prima le chiavi erano i nomi che l'Atlante dava ai luoghi («Switzerland»). Da quando
# i luoghi vengono dalla base, un luogo si chiama Q39 e si legge «Svizzera»: le tre
# righe sarebbero rimaste li' senza applicarsi mai, e i luoghi sarebbero finiti senza
# macro-regione in silenzio. Il controllo in fondo stampa quelli rimasti senza.
# La chiave e' l'identificativo del luogo oppure quello del suo paese: per un paese
# vale per tutti i suoi luoghi, e una riga sola basta finche' non si aggiunge altro.
A_MANO = {
    'Q252': 'Sud-Est asiatico',   # Indonesia
    'Q39': 'Europa',              # Svizzera: oggi c'e' solo Lyss, e il suo punto non
                                  # cade dentro nessun poligono del 2010
}


def main():
    fs = json.load(open(ROOT / 'data/raw/confini/world_2010.geojson', encoding='utf-8'))['features']
    geo = [(shape(f['geometry']), (f['properties'] or {}).get('NAME')) for f in fs if f.get('geometry')]
    reg = contesti.macroregioni({2010: (STRtree([g for g, _ in geo]), geo)})
    file = [ROOT / 'web/luoghi.json', *sorted((ROOT / 'web/fili').glob('*/luoghi.json'))]
    tutti = {f: json.load(open(f, encoding='utf-8')) for f in file}

    # Primo passaggio: il paese di oggi che contiene il punto.
    for luoghi in tutti.values():
        for l in luoghi:
            l['macroregione'] = reg(float(l['lon']), float(l['lat']))

    # Secondo passaggio: dove il punto non cade dentro nessun poligono — succede per
    # un'isola piccola come Okinawa o per un centro che cade in mare — si prende la
    # macro-regione degli altri luoghi dello stesso paese, che la base dichiara per
    # ogni luogo. E' una regola, non un elenco scritto a mano, e cresce con i dati.
    per_paese = Counter()
    for luoghi in tutti.values():
        for l in luoghi:
            if l['macroregione'] and l.get('paese'):
                per_paese[(str(l['paese']).split(':')[-1], l['macroregione'])] += 1
    scelta = {}
    for (paese, r), n in per_paese.most_common():
        scelta.setdefault(paese, r)

    for f, luoghi in tutti.items():
        for l in luoghi:
            if not l['macroregione'] and l.get('paese'):
                l['macroregione'] = scelta.get(str(l['paese']).split(':')[-1])
            if not l['macroregione']:
                # ultimo ripiego: il luogo stesso, oppure il paese che la base gli da'
                l['macroregione'] = (A_MANO.get(str(l.get('qid') or l['id']).split(':')[-1])
                                     or A_MANO.get(str(l.get('paese') or '').split(':')[-1]))
        json.dump(luoghi, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        senza = [l['id'] for l in luoghi if not l['macroregione']]
        print(f.relative_to(ROOT), len(luoghi), 'luoghi; senza regione:', senza)


if __name__ == '__main__':
    main()
