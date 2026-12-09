"""Lo stato di allora nei file dei fili: per ogni pezzo, lo stato a cui apparteneva il luogo di produzione negli anni
del pezzo, quando era diverso dal paese di oggi.

Non si ricalcola niente: si copia dalla base (out/armoni.sqlite) l'asserzione `produzione.stato_allora`, che
armoni/luoghi.py ricava da Wikidata e dai confini storici. Così la scheda del pezzo nell'Atlante e l'elenco dei pezzi
di «Cerca un tema» dicono la stessa cosa con le stesse parole.

In opere.json il campo `stato_allora` è un elenco (di solito un elemento solo; più di uno se il pezzo ha più luoghi
di produzione), oppure null se la base non dice niente. Ogni elemento:
  nome     il nome dello stato in italiano, oppure il testo della base («uno fra Impero Khmer, Dinastia Trần e altri»)
  id       il QID Wikidata dello stato, o null quando il nome è un testo
  metodo   come la base l'ha ricavato (è un dato dedotto, non dichiarato dalla fonte)
  licenza  la licenza del dato da cui viene (GPL-3.0 per i confini storici, CC0 per Wikidata)

Si esegue dopo `python3 -m armoni.asserzioni blu lacca`, che costruisce la base. Una base che manca, o un pezzo dei
fili che nella base non c'è, fermano il programma: un campo vuoto non deve voler dire «la base non è stata letta»."""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT.parent / 'out/armoni.sqlite'
sys.path.insert(0, str(ROOT / 'src'))
from equilibrio_immagini import cartelle_dei_fili  # noqa: E402


def dalla_base(db):
    """{id del pezzo: [voci]} e l'insieme dei pezzi presenti nella base."""
    nomi = {i: n for i, n in db.execute("select id, nome from entita")}
    per = {}
    for s, o, v, m, lic in db.execute("select soggetto, oggetto, valore, metodo, licenza from asserzioni "
                                       "where relazione = 'produzione.stato_allora' order by soggetto, oggetto, valore"):
        if o and o not in nomi:
            raise SystemExit(f'{s}: lo stato {o} non è fra le entità della base')
        voce = {'nome': nomi[o] if o else v, 'id': o.split(':', 1)[1] if o else None, 'metodo': m, 'licenza': lic}
        lista = per.setdefault(s.split(':', 1)[1], [])
        gia = next((x for x in lista if (x['nome'], x['id']) == (voce['nome'], voce['id'])), None)
        if gia is None:
            lista.append(voce)
        else:  # lo stesso stato da due luoghi del pezzo, o la stessa asserzione in due fili: una voce, i metodi insieme
            for k in ('metodo', 'licenza'):
                if voce[k] not in gia[k].split('; '):
                    gia[k] += '; ' + voce[k]
    presenti = {s.split(':', 1)[1] for (s,) in db.execute("select distinct soggetto from asserzioni "
                                                           "where soggetto like 'oggetto:%'")}
    return per, presenti


def applica(cartella, per, presenti):
    f = cartella / 'opere.json'
    opere = json.load(open(f, encoding='utf-8'))
    manca = [o['id'] for o in opere if o['id'] not in presenti]
    if manca:
        raise SystemExit(f'{f}: {len(manca)} pezzi non sono nella base (per esempio {manca[0]}); '
                         'rifare la base con la procedura completa')
    for o in opere:
        o['stato_allora'] = per.get(o['id']) or None
    with open(f, 'w', encoding='utf-8') as out:  # lo stesso formato di armoni/filo.py
        out.write('[\n' + ',\n'.join(json.dumps(o, ensure_ascii=False) for o in opere) + '\n]\n')
    n = sum(1 for o in opere if o['stato_allora'])
    print(f'{cartella}: {len(opere)} pezzi, stato di allora per {n}')
    return n


if __name__ == '__main__':
    if not BASE.exists():
        raise SystemExit(f'manca {BASE}: lanciare prima python3 -m armoni.asserzioni blu lacca')
    per, presenti = dalla_base(sqlite3.connect(BASE))
    for c in cartelle_dei_fili():
        applica(c, per, presenti)
