"""Scarica da Wikidata i CSV grezzi dell'Atlante, quelli che il README chiedeva di
eseguire a mano su query.wikidata.org.

    python3 src/scarica_wikidata.py            # tutto quello che manca
    python3 src/scarica_wikidata.py contesti   # solo un gruppo: contesti, ceramiche, aree
    python3 src/scarica_wikidata.py --rifai    # riscarica anche cio' che c'e' gia'

Le risposte si chiedono in JSON e non in CSV: una risposta troncata — succede, e
puo' finire esattamente alla fine di una riga — non e' un JSON valido, quindi si
riconosce sempre e si riprova. In CSV sarebbe arrivata una tabella piu' corta,
dall'aria sana. E' l'errore che il progetto ha gia' incontrato una volta.

Il CSV si scrive solo dopo che la risposta e' arrivata intera: un file a meta' non
resta sul disco a farsi leggere dal passo dopo.
"""
import csv
import json
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
Q = ROOT / 'data/query'
UA = 'ArMoni/1.0 (atlante della storia dell\'arte; https://github.com/danielemiradoli)'

# Alcune query non si possono eseguire da sole: chiedono una lista di voci
# (#LUOGHI#, #PAESI#, #EVENTI#, #VOCI#) che si ricava dalle risposte precedenti.
# Qui sta scritto da dove viene ogni lista, cosi' l'ordine non si tiene a mente.
DIPENDE = {
    'contesti_luoghi':       ('#LUOGHI#', 'contesti/dove.csv', 'x'),
    'contesti_nomi':         ('#LUOGHI#', 'contesti/dove.csv', 'x'),
    'contesti_capitali':     ('#PAESI#', 'contesti/luoghi.csv', 'paese'),
    'contesti_eventi_paesi': ('#EVENTI#', 'contesti/ev.csv', 'e'),
    'contesti_altre_lingue': ('#VOCI#', 'contesti/lab.csv', 'm senza it e en'),
    'contesti_natura_luogo': ('#LUOGHI#', 'contesti/dove.csv', 'x'),
}

# Quante voci per blocco. Il valore normale e' 2.000; una query che risale le
# sottoclassi (P279*) per ogni voce costa molto di piu', e oltre un certo numero
# il servizio chiude la connessione senza rispondere.
PASSO = {'contesti_natura_luogo': 150}

# query -> dove va il CSV. I nomi dei file sono quelli che gli script leggono.
GRUPPI = {
    'ceramiche': {'wikidata_ceramiche': 'data/raw/wikidata_ceramiche.csv'},
    'aree': {'aree': 'data/raw/aree.csv'},
    'paesi': {'paesi_luoghi': 'data/paesi_luoghi.csv'},
    # l'ordine conta: prima le query che stanno in piedi da sole, poi quelle che
    # chiedono una lista ricavata dalle risposte precedenti (vedi DIPENDE)
    'contesti': {f'contesti_{a}': f'data/raw/contesti/{b}.csv' for a, b in (
        ('art', 'art'), ('lab', 'lab'), ('tempo', 'tempo'), ('per', 'per'),
        ('dove', 'dove'), ('eventi', 'ev'), ('relazioni', 'relazioni'),
        ('natura_luogo', 'natura_luogo'), ('luoghi', 'luoghi'), ('nomi', 'nomi'), ('capitali', 'capitali'),
        ('eventi_paesi', 'evp'), ('altre_lingue', 'altre_lingue'))},
}


def sparql(testo, tentativi=5):
    """Una query. Restituisce (colonne, righe); solleva se la risposta non arriva intera."""
    for t in range(tentativi):
        # POST e non GET: una query con migliaia di voci diventa un indirizzo lungo
        # decine di migliaia di caratteri, e la cache davanti a Wikidata lo rifiuta
        # con un 503 che somiglia a un guasto del servizio.
        r = subprocess.run(['curl', '-sS', '-m', '300', '-X', 'POST', 'https://query.wikidata.org/sparql',
                            '--data-urlencode', f'query={testo}',
                            '-H', 'Accept: application/sparql-results+json',
                            '-H', f'User-Agent: {UA}'], capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
            return d['head']['vars'], [{k: v['value'] for k, v in b.items()} for b in d['results']['bindings']]
        except (ValueError, KeyError):
            print(f'    risposta non valida ({len(r.stdout)} caratteri), riprovo fra {10 * (t + 1)}s')
            time.sleep(10 * (t + 1))
    raise RuntimeError(f'{testo[:60]}…: ' + (r.stdout or r.stderr)[:300])


def voci(da, colonna):
    """Gli identificativi che riempiono il segnaposto di una query, presi da un CSV
    gia' scaricato. «m senza it e en» sono le voci che non hanno un nome in italiano
    ne' in inglese: sono quelle per cui si va a cercare un nome in altre lingue."""
    f = ROOT / 'data/raw' / da
    if not f.exists():
        raise SystemExit(f'manca {da}: scaricalo prima (serve per riempire la query)')
    righe = list(csv.DictReader(open(f, encoding='utf-8')))
    if colonna == 'm senza it e en':
        v = {r['m'] for r in righe if not r.get('it') and not r.get('en')}
    else:
        v = {r[colonna] for r in righe if r.get(colonna)}
    return sorted(x.rsplit('/', 1)[-1] for x in v if x.startswith('http'))


def luoghi_dell_atlante():
    """Gli identificativi Wikidata dei luoghi che l'Atlante disegna: quelli dei fili
    (web/luoghi.json) e quelli dei fenomeni artistici (web/contesti.json). Servono
    alla query delle aree, che chiede la superficie di ognuno. Un «territorio:Q…»
    vale per il suo Q…: e' lo stesso posto, visto come territorio e non come Stato."""
    ids = set()
    f = ROOT / 'web/luoghi.json'
    if f.exists():
        for l in json.load(open(f, encoding='utf-8')):
            ids |= {str(l.get('qid') or ''), str(l.get('id') or ''), str(l.get('paese') or '')}
    f = ROOT / 'web/densita_vam.json'
    if f.exists():
        for l in json.load(open(f, encoding='utf-8'))['luoghi']:
            ids.add(str(l.get('qid') or ''))
    for d in sorted((ROOT / 'web/fili').glob('*/luoghi.json')):
        for l in json.load(open(d, encoding='utf-8')):
            ids |= {str(l.get('qid') or ''), str(l.get('id') or ''), str(l.get('paese') or '')}
    f = ROOT / 'web/contesti.json'
    if f.exists():
        for e in json.load(open(f, encoding='utf-8'))['elementi']:
            for l in e['luoghi']:
                ids |= {str(l.get('id') or ''), str(l.get('paese_oggi') or '')}
    if not ids:
        raise SystemExit('web/luoghi.json e web/contesti.json mancano: le aree si '
                         'scaricano dopo build.py e contesti.py')
    ids = {i.split(':', 1)[-1] for i in ids}
    return sorted(i for i in ids if i.startswith('Q') and i[1:].isdigit())


def riempi(nome, testo):
    """Il testo della query con il segnaposto riempito, a blocchi: una lista di
    decine di migliaia di voci in una query sola fa scadere il tempo del servizio."""
    if nome in ('aree', 'paesi_luoghi'):
        ids, segno, da = luoghi_dell_atlante(), '#LUOGHI#', 'i file dell\'Atlante'
    elif nome in DIPENDE:
        segno, da, colonna = DIPENDE[nome]
        ids = voci(da, colonna)
    else:
        return [testo]
    print(f'    {len(ids)} voci da {da}')
    passo = PASSO.get(nome, 2000)
    return [testo.replace(segno, ' '.join('wd:' + i for i in ids[k:k + passo]))
            for k in range(0, len(ids), passo)] or [testo.replace(segno, '')]


def main(argv):
    rifai = '--rifai' in argv
    scelti = [a for a in argv[1:] if not a.startswith('-')] or list(GRUPPI)
    for g in scelti:
        if g not in GRUPPI:
            raise SystemExit(f'gruppo sconosciuto: {g}. Ci sono: {", ".join(GRUPPI)}')
        for nome, dove in GRUPPI[g].items():
            f = ROOT / dove
            if f.exists() and f.stat().st_size and not rifai:
                print(f'{nome}: c\'e\' gia\' ({f.stat().st_size // 1024} kB)')
                continue
            print(f'{nome} → {dove}')
            col, righe = [], []
            parti = riempi(nome, (Q / f'{nome}.rq').read_text(encoding='utf-8'))
            for k, parte in enumerate(parti):
                c, r = sparql(parte)
                col = col or c
                righe += r
                if len(parti) > 1:
                    print(f'    blocco {k + 1} di {len(parti)}: {len(r)} righe')
            f.parent.mkdir(parents=True, exist_ok=True)
            with open(f, 'w', newline='', encoding='utf-8') as out:
                w = csv.DictWriter(out, fieldnames=col)
                w.writeheader()
                w.writerows(righe)
            print(f'    {len(righe)} righe, {len(col)} colonne')


if __name__ == '__main__':
    main(sys.argv)
