"""Su quali pezzi lavora ogni strumento: scrive web/lib/universi.json, che la barra di ArMoni mostra in ogni pagina.

Lo stesso materiale può avere numeri diversi da uno strumento all'altro perché gli strumenti leggono insiemi diversi:
l'Atlante i pezzi dei fili, scelti con una regola; Temi e Ambiti tutti i pezzi che la base ha letto. Questo file
li misura dai dati pubblicati, così la pagina non scrive mai un numero a mano.

Uso:  python3 atlante/src/universi.py
      ARMONI_DOMANDA=<cartella> ARMONI_UNIVERSI=<file> python3 atlante/src/universi.py
      (in pubblicazione, dove «Cerca un tema» è costruito con le collezioni intere in una cartella temporanea)
"""
import json, os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / 'web'
DOM = Path(os.environ['ARMONI_DOMANDA']) if os.environ.get('ARMONI_DOMANDA') else WEB / 'domanda'
USCITA = Path(os.environ['ARMONI_UNIVERSI']) if os.environ.get('ARMONI_UNIVERSI') else WEB / 'lib/universi.json'
NOMI_FONTI = {'met': 'Metropolitan Museum', 'cma': 'Cleveland Museum of Art', 'aic': 'Art Institute of Chicago',
              'colbase': 'ColBase (musei nazionali giapponesi)', 'emuseum': 'eMuseum (musei pubblici coreani)', 'wd': 'Wikidata'}
# i fili dell'Atlante: file dei pezzi e nome come lo scrive il selettore della pagina
FILI = [('La porcellana blu e bianca', WEB / 'opere.json'), ('La lacca', WEB / 'fili/lacca/opere.json')]


def leggi(p):
    return json.load(open(p, encoding='utf-8'))


def misura():
    fili, ids, fonti = [], set(), set()
    for nome, f in FILI:
        op = leggi(f)
        fili.append({'nome': nome, 'pezzi': len(op)})
        ids |= {o['id'] for o in op}
        fonti |= {o['fonte'] for o in op}
    per_fonte = {}
    for _, f in FILI:
        for o in leggi(f):
            per_fonte.setdefault(o['fonte'], set()).add(o['id'])
    cat = leggi(DOM / 'catalogo.json')
    righe = [r for f in sorted((DOM / 'pezzi').glob('*.json')) for r in leggi(f)]
    pezzi_temi = len(righe)
    temi_fonte = {}
    for r in righe:  # colonna 2: l'indice della fonte nel catalogo
        k = cat['fonti'][r[2]]; temi_fonte[k] = temi_fonte.get(k, 0) + 1
    contesti = leggi(WEB / 'contesti.json')['elementi']
    legami = set()
    for e in contesti:
        for r in e['relazioni']:
            s, t = (e['id'], r['id']) if r['verso'] == '>' else (r['id'], e['id'])
            legami.add((s, r['rel'], t))
    return {
        'nota': 'Generato da atlante/src/universi.py; non si scrive a mano.',
        # pezzi per fonte: la pagina «Fonti e licenze» li mostra accanto a ogni fonte
        'per_fonte': {'atlante': {k: len(v) for k, v in sorted(per_fonte.items())}, 'temi': dict(sorted(temi_fonte.items()))},
        'atlante': {'pezzi': len(ids), 'fili': fili, 'fonti': sorted(NOMI_FONTI.get(f, f) for f in fonti),
                    'regola': 'ogni pezzo entra in un filo con una regola dichiarata (per il blu e bianco: il catalogo nomina il blu, o la manifattura è nota per il blu)'},
        'temi': {'pezzi': pezzi_temi, 'fonti': len(cat['fonti']), 'istituzioni': len(cat['custodi']),
                 'regola': 'tutti i pezzi letti dalla base, con il materiale, il luogo, il periodo e il tipo che la fonte dichiara'},
        'ambiti': {'pezzi': pezzi_temi,
                   'regola': 'gli stessi pezzi dei Temi, raccolti nelle grandi famiglie di materia che la fonte dichiara'},
        'relazioni': {'contesti': len(contesti), 'legami': len(legami),
                      'regola': 'i legami fra contesti dichiarati da Wikidata; non contiene pezzi'},
    }


def main():
    u = misura()
    USCITA.parent.mkdir(parents=True, exist_ok=True)
    json.dump(u, open(USCITA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"Atlante {u['atlante']['pezzi']} pezzi · Temi e Ambiti {u['temi']['pezzi']} · "
          f"Relazioni {u['relazioni']['legami']} legami fra {u['relazioni']['contesti']} contesti → {USCITA}")


if __name__ == '__main__':
    main()
