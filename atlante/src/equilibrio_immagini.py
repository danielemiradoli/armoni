"""La guardia dell'equilibrio delle immagini: le fotografie di un filo si pubblicano solo se le regioni si somigliano.

Regola di Daniele (4 dicembre 2026): immagini da tutte le fonti libere o da nessuna. Un filo in cui l'Europa ha la
fotografia per 9 pezzi su 10 e l'Asia orientale per 3 su 10 mostrerebbe un mondo che le collezioni non descrivono.

La misura: per ogni regione d'origine con almeno 100 pezzi, la quota di pezzi con immagine non deve scendere sotto i
tre quarti della quota di tutto il filo. La regione d'origine è la macro-regione del luogo di produzione
(`macroregione` in luoghi.json, scritta da regioni_luoghi.py). I pezzi senza luogo d'origine, o con un luogo senza
coordinate, contano nella quota di tutto il filo, ma non formano una regione.

Se un filo non è in equilibrio, in opere.json nessun pezzo ha più la licenza dell'immagine, e il motivo lo dice.
armoni.immagini.pubblica_miniature fa le miniature solo dei pezzi che qui conservano la licenza.

Si esegue dopo regioni_luoghi.py, che scrive le regioni. Un dato mancante ferma il programma: un luogo senza regione,
o un opere.json senza i campi delle immagini, non devono diventare un «in equilibrio» detto in silenzio."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MINIMO_PEZZI = 100
RAPPORTO = 0.75
MOTIVO_SOSPESO = ('immagini del filo sospese: in almeno una regione le fonti libere danno una fotografia per troppo '
                  'pochi pezzi rispetto alle altre')


def cartelle_dei_fili():
    """Le cartelle di uscita dei fili: web/ per il filo blu, web/fili/<nome>/ per gli altri."""
    return [ROOT / 'web', *sorted(p.parent for p in (ROOT / 'web/fili').glob('*/opere.json'))]


def squilibri(pezzi):
    """pezzi: [(regione o None, ha immagine)]. Restituisce [(regione, pezzi, quota)] delle regioni con almeno
    MINIMO_PEZZI pezzi la cui quota con immagine scende sotto RAPPORTO volte la quota di tutto il filo."""
    pezzi = list(pezzi)
    if not pezzi:
        return []
    totale = sum(1 for _, i in pezzi if i) / len(pezzi)
    n, con = Counter(r for r, _ in pezzi if r), Counter(r for r, i in pezzi if r and i)
    return sorted((r, n[r], con[r] / n[r]) for r in n
                  if n[r] >= MINIMO_PEZZI and con[r] / n[r] < RAPPORTO * totale)


def pezzi_del_filo(cartella):
    """(opere, [(regione d'origine, ha immagine)]) di un filo, dai suoi file pubblicati."""
    opere = json.load(open(cartella / 'opere.json', encoding='utf-8'))
    senza = [o['id'] for o in opere if 'immagine_licenza' not in o or 'immagine_motivo' not in o]
    if senza:
        raise SystemExit(f'{cartella / "opere.json"}: {len(senza)} pezzi senza i campi delle immagini '
                         f'(per esempio {senza[0]}); serve la rigenerazione completa')
    # luoghi.json contiene solo i luoghi con coordinate: un luogo d'origine che non c'è non ha un punto, e quindi
    # nemmeno una regione, e i suoi pezzi contano come quelli senza luogo (il 6/12/2026: 2 pezzi del filo blu).
    # Un luogo che c'è e non ha la regione invece è un passo saltato, e ferma tutto.
    regione = {l['id']: l.get('macroregione') for l in json.load(open(cartella / 'luoghi.json', encoding='utf-8'))}
    manca = sorted({o['origine'] for o in opere if o.get('origine') in regione and not regione[o['origine']]})
    if manca:
        raise SystemExit(f'{cartella / "luoghi.json"}: luoghi d\'origine senza macro-regione: {manca[:5]}; '
                         'lanciare prima regioni_luoghi.py')
    return opere, [(regione.get(o.get('origine')), bool(o['immagine_licenza'])) for o in opere]


def applica(cartella):
    """Misura il filo e, se non è in equilibrio, toglie le licenze delle immagini da opere.json. Restituisce gli
    squilibri trovati."""
    opere, pezzi = pezzi_del_filo(cartella)
    sq = squilibri(pezzi)
    con = sum(1 for _, i in pezzi if i)
    print(f'{cartella}: {len(pezzi)} pezzi, con immagine {con}', end='')
    if not sq:
        print(': in equilibrio')
        return sq
    print(f'; sotto la soglia: ' + ', '.join(f'{r} {round(100 * q)}% su {n}' for r, n, q in sq)
          + f' (soglia {round(100 * RAPPORTO * con / len(pezzi))}%). Immagini sospese.')
    for o in opere:
        if o['immagine_licenza']:
            o['immagine_licenza'], o['immagine_motivo'] = None, MOTIVO_SOSPESO
    with open(cartella / 'opere.json', 'w', encoding='utf-8') as f:  # lo stesso formato di armoni/filo.py
        f.write('[\n' + ',\n'.join(json.dumps(o, ensure_ascii=False) for o in opere) + '\n]\n')
    return sq


def ids_con_immagine():
    """Gli identificativi dei pezzi che conservano la licenza dell'immagine in qualche filo, dopo la guardia, e quelli
    che la perdono in qualche filo: un pezzo che sta in due fili ha l'immagine solo se nessuno dei due la sospende."""
    si, no = set(), set()
    for c in cartelle_dei_fili():
        opere, _ = pezzi_del_filo(c)
        for o in opere:
            (si if o['immagine_licenza'] else no).add(o['id'])
    return si - no


if __name__ == '__main__':
    for c in cartelle_dei_fili():
        applica(c)
