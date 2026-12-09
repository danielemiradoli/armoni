"""Il registro dei prelievi: che cosa è cambiato nelle fonti da un prelievo all'altro.

Ogni volta che la base viene ricostruita (`python3 -m armoni.asserzioni blu lacca`), questo programma confronta i
pezzi della base con quelli del giro precedente e scrive, per ogni fonte:
- la data del prelievo (armoni/fonti, data_prelievo);
- i pezzi nuovi, i pezzi usciti, i pezzi cambiati, e quali relazioni sono cambiate.

Un pezzo uscito non sparisce: resta nell'indice con la fonte e la data da cui manca. Può essere uscito perché la
fonte non lo pubblica più, oppure perché una regola dei fili ora lo esclude: il registro non lo sa e lo dice; il
motivo si legge nei commit del repository fra le due date.

Si confronta solo ciò che viene dalle fonti: le asserzioni con grado diverso da «dedotto», senza l'appartenenza ai
fili. Ciò che ArMoni ricava cambia con le regole, e quelle hanno già la loro storia nei commit. Anche una lettura
diversa della stessa fonte (un lettore corretto) appare come pezzo cambiato: va letta insieme ai commit.

File (nel repository, perché non contengono i dati delle fonti ma solo identificativi e impronte):
- data/prelievi/indice.json: lo stato dell'ultimo giro, un'impronta breve (CRC32) per ogni relazione di ogni pezzo;
- data/prelievi/registro.md: il registro leggibile, un capitolo per ogni giro in cui qualcosa è cambiato.

Uso: python3 -m armoni.prelievi        (dopo la base)
"""
import datetime
import json
import sqlite3
import zlib
from collections import Counter, defaultdict

from . import RADICE
from . import fonti as Fonti

DB = RADICE / 'out/armoni.sqlite'
CARTELLA = RADICE / 'data/prelievi'
INDICE = CARTELLA / 'indice.json'
REGISTRO = CARTELLA / 'registro.md'
ELENCO_MASSIMO = 40  # nel registro leggibile; l'elenco intero dei pezzi usciti sta nell'indice


def impronte(db):
    """({id del pezzo: {'f': fonte, 'r': {relazione: impronta}}}, fili): lo stato dei pezzi secondo le fonti."""
    valori = defaultdict(lambda: defaultdict(list))
    fonte = defaultdict(Counter)
    for s, rel, o, v, p, f in db.execute(
            "select soggetto, relazione, oggetto, valore, prova, fonte from asserzioni "
            "where soggetto like 'oggetto:%' and grado != 'dedotto' and relazione != 'membro_di'"):
        pid = s.split(':', 1)[1]
        valori[pid][rel].append('\x1f'.join(x or '' for x in (o, v, p)))
        if f in Fonti.LETTORI:
            fonte[pid][f] += 1
    fili = sorted({o.split(':', 1)[1] for (o,) in db.execute(
        "select distinct oggetto from asserzioni where relazione = 'membro_di'")})
    senza = [p for p in valori if not fonte[p]]
    if senza:
        raise SystemExit(f'{len(senza)} pezzi senza una fonte fra i lettori (per esempio {senza[0]})')
    pezzi = {p: {'f': fonte[p].most_common(1)[0][0],
                 'r': {r: format(zlib.crc32('\x1e'.join(sorted(vs)).encode()), '08x') for r, vs in sorted(rs.items())}}
             for p, rs in sorted(valori.items())}
    return pezzi, fili


def confronta(prima, ora):
    """{fonte: {'nuovi': [...], 'usciti': [...], 'cambiati': [...], 'relazioni': Counter}} fra due stati."""
    out = defaultdict(lambda: {'nuovi': [], 'usciti': [], 'cambiati': [], 'relazioni': Counter()})
    for p in sorted(set(prima) | set(ora)):
        a, b = prima.get(p), ora.get(p)
        if a is None:
            out[b['f']]['nuovi'].append(p)
        elif b is None:
            out[a['f']]['usciti'].append(p)
        elif a['r'] != b['r']:
            out[b['f']]['cambiati'].append(p)
            for r in set(a['r']) | set(b['r']):
                if a['r'].get(r) != b['r'].get(r):
                    out[b['f']]['relazioni'][r] += 1
    return dict(out)


def elenco(ids):
    testo = ', '.join(f'`{i}`' for i in ids[:ELENCO_MASSIMO])
    return testo + (f' e altri {len(ids) - ELENCO_MASSIMO} (elenco intero in indice.json)' if len(ids) > ELENCO_MASSIMO else '')


def capitolo(oggi, date_prima, date_ora, diff, conteggi):
    righe = [f'## Giro del {oggi}', '']
    for f in sorted(set(date_ora) | set(diff)):
        d = diff.get(f, {'nuovi': [], 'usciti': [], 'cambiati': [], 'relazioni': Counter()})
        quando = date_ora.get(f, '—')
        if date_prima.get(f) and date_prima[f] != quando:
            quando += f' (prima: {date_prima[f]})'
        righe.append(f'### {f}: prelievo del {quando}, {conteggi.get(f, 0)} pezzi nei fili')
        if not (d['nuovi'] or d['usciti'] or d['cambiati']):
            righe += ['', 'Nessun pezzo nuovo, uscito o cambiato.', '']
            continue
        righe.append('')
        if d['nuovi']:
            righe.append(f'- **nuovi**: {len(d["nuovi"])}: {elenco(d["nuovi"])}')
        if d['usciti']:
            righe.append(f'- **usciti**: {len(d["usciti"])}: {elenco(d["usciti"])}. La fonte non li pubblica più, '
                         'oppure una regola dei fili ora li esclude: il registro non distingue i due casi.')
        if d['cambiati']:
            rel = ', '.join(f'{r} {n}' for r, n in d['relazioni'].most_common(8))
            righe.append(f'- **cambiati**: {len(d["cambiati"])} pezzi. Relazioni cambiate: {rel}.')
        righe.append('')
    return '\n'.join(righe)


def registra(db=None, oggi=None, indice=INDICE, registro=REGISTRO, data_prelievo=Fonti.data_prelievo):
    """Confronta, scrive il registro e l'indice. Restituisce il confronto, oppure None se è la prima registrazione."""
    db = db or sqlite3.connect(DB)
    oggi = oggi or datetime.date.today().isoformat()
    ora, fili = impronte(db)
    date_ora = {f: data_prelievo(f) for f in sorted({p['f'] for p in ora.values()})}
    conteggi = Counter(p['f'] for p in ora.values())
    vecchio = json.load(open(indice, encoding='utf-8')) if indice.exists() else None
    if vecchio and vecchio['fili'] != fili:
        raise SystemExit(f'la base ha i fili {fili}, il giro precedente {vecchio["fili"]}: il confronto non ha senso. '
                         'Ricostruire la base con i fili della procedura (blu lacca)')
    usciti = dict(vecchio['usciti']) if vecchio else {}
    if vecchio is None:
        diff = None
        testo = (f'## Prima registrazione, {oggi}\n\nFili: {", ".join(fili)}. Da qui in avanti ogni giro si confronta '
                 'con il precedente.\n\n' + '\n'.join(f'- {f}: prelievo del {d}, {conteggi[f]} pezzi'
                                                     for f, d in date_ora.items()) + '\n')
    else:
        diff = confronta(vecchio['pezzi'], ora)
        for d in diff.values():
            for p in d['usciti']:
                usciti[p] = {'fonte': vecchio['pezzi'][p]['f'], 'dal': oggi}
        for p in [p for p in usciti if p in ora]:  # un pezzo che torna non è più uscito
            del usciti[p]
        if not diff and date_ora == vecchio['prelievi']:
            print('prelievi: nessun cambiamento dal giro precedente')
            return diff
        testo = capitolo(oggi, vecchio['prelievi'], date_ora, diff, conteggi)
    indice.parent.mkdir(parents=True, exist_ok=True)
    with open(indice, 'w', encoding='utf-8') as f:  # un pezzo per riga: fra due giri git conserva solo le righe cambiate
        testa = {'giro': oggi, 'fili': fili, 'prelievi': date_ora, 'usciti': dict(sorted(usciti.items()))}
        f.write('{\n' + ',\n'.join(f'{json.dumps(k)}:{json.dumps(v, ensure_ascii=False, sort_keys=True)}'
                                     for k, v in testa.items()) + ',\n"pezzi":{\n')
        f.write(',\n'.join(f'{json.dumps(p)}:{json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"))}'
                            for p, v in sorted(ora.items())) + '\n}}\n')
    intestazione = ('# Registro dei prelievi\n\nChe cosa è cambiato nelle fonti da un giro della base all\'altro. Lo '
                    'scrive `python3 -m armoni.prelievi` (vedi il programma per il metodo).\n\n')
    corpo = open(registro, encoding='utf-8').read()[len(intestazione):] if registro.exists() else ''
    with open(registro, 'w', encoding='utf-8') as f:  # il giro più recente in alto
        f.write(intestazione + testo.rstrip() + '\n\n' + corpo)
    print(f'prelievi: registrato il giro del {oggi}')
    return diff


if __name__ == '__main__':
    registra()
