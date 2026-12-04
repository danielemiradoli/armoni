"""I livelli degli ambiti: quanta materia ha ogni ambito dell'arte, e dove.

Legge la configurazione `data/ambiti.json` e i file che la base pubblica per la
pagina «Cerca un tema» (`web/domanda/catalogo.json`, `elenchi/`, `pezzi/`). Scrive
`web/ambiti.json` per la pagina dell'Atlante e `out/ambiti.md` con le misure.

Non rigenera nulla di quello che gia' esiste: aggiunge un file nuovo, ricavato
da file che un'altra catena ha prodotto. La procedura completa dell'Atlante
(regola 7) resta quella del README, e questo script le si aggiunge in coda.

Tre cose che vale la pena sapere prima di leggere il codice.

Il tema di un concetto contiene gia' i pezzi dei suoi discendenti: la base
scende l'albero delle sottoclassi quando costruisce l'indice. Per una radice,
quindi, le righe del suo tema sono gia' l'insieme completo, e qui non si
riscende nulla.

I pezzi si contano distinti per posizione nei file dei pezzi (ognuno vi compare una volta). Un oggetto
che dichiara sia «ceramica» sia «porcellana» sta in un tema solo, ma uno che
dichiara «ceramica» e «legno» sta in due, e sommando le radici di un ambito
comparirebbe due volte. Fra ceramica e lacca i pezzi in comune sono 110.

Un ambito senza pezzi non e' un errore: e' un silenzio delle fonti, e si scrive
come tale. Oggi la base contiene ceramica e lacca, quindi pittura, fotografia e
architettura risultano quasi vuote. L'alternativa, cioe' tenerle fuori dal file
finche' non hanno dati, nasconderebbe proprio la cosa che l'Atlante esiste per
mostrare.
"""
import json
import os
import pathlib
import sys
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent))
import comune  # noqa: E402
# In pubblicazione «Cerca un tema» si costruisce con le collezioni intere in una cartella temporanea
# (armoni/pubblica.py, variabile ARMONI_DOMANDA): gli Ambiti vanno ricalcolati su quegli stessi file, altrimenti
# sul sito la ceramica degli Ambiti conta i soli fili mentre la porcellana dei Temi conta tutte le collezioni.
DOM = pathlib.Path(os.environ['ARMONI_DOMANDA']) if os.environ.get('ARMONI_DOMANDA') else ROOT / 'web' / 'domanda'
USCITA = pathlib.Path(os.environ['ARMONI_AMBITI']) if os.environ.get('ARMONI_AMBITI') else ROOT / 'web' / 'ambiti.json'


def leggi():
    cfg = json.load(open(ROOT / 'data/ambiti.json', encoding='utf-8'))
    cat = json.load(open(DOM / 'catalogo.json', encoding='utf-8'))
    return cfg, cat


def _pacchetto(cartella, f, cache={}):
    k = (cartella, f)
    if k not in cache:
        cache[k] = json.load(open(DOM / cartella / f'{f}.json', encoding='utf-8'))
    return cache[k]


def tema(cat, i):
    """I pezzi di un tema: {posizione: riga}. Dal 3 dicembre 2026 la base scrive ogni pezzo una volta sola
    (`pezzi/`, per posizione) e per ogni tema l'elenco delle posizioni (`elenchi/`, come intervalli [inizio,
    lunghezza]): la posizione identifica il pezzo, quindi i pezzi si contano distinti senza passare dagli indirizzi.
    La riga ha le colonne di prima: fonte, inizio, fine, data scritta, luoghi, ..."""
    f, ppf = cat['concetti'][i]['f'], cat['parametri']['pezzi_per_file']
    pos = [a + k for a, n in _pacchetto('elenchi', f)[str(i)] for k in range(n)]
    return {p: _pacchetto('pezzi', p // ppf)[p % ppf][2:] for p in pos}


def indice_radici(cat):
    """Dove sta ogni concetto, per QID e per identificativo AAT.

    Serve perche' alcune radici hanno il QID e altre no: «fibra naturale» e
    «pittura» esistono in AAT e non hanno un elemento Wikidata nel catalogo.
    Senza il doppio indice quelle radici non si troverebbero.
    """
    per_q, per_aat = {}, {}
    for i, c in enumerate(cat['concetti']):
        if c.get('q'):
            per_q.setdefault(c['q'], i)
        if c.get('aat'):
            per_aat.setdefault(c['aat'], i)
    return per_q, per_aat


def livello(cat, per_q, per_aat, amb):
    """Un livello: i pezzi distinti dell'ambito, i luoghi, il tempo, le radici."""
    trovate, mancanti = [], []
    for r in amb['radici']:
        i = per_q.get(r.get('q')) if r.get('q') else None
        if i is None:
            i = per_aat.get(r.get('aat'))
        (trovate if i is not None else mancanti).append(r | {'i': i})

    pezzi = {}
    for r in trovate:
        pezzi.update(tema(cat, r['i']))   # la posizione identifica il pezzo

    # Le regole del tempo sono quelle della base, lette dai suoi parametri e non
    # riscritte qui: «precisa» e' l'ampiezza oltre la quale una datazione non entra
    # nel grafico per quarto di secolo (dal 4/12/2026 cresce con l'eta' del pezzo:
    # la regola e' comune.data_precisa), e il quarto si prende dal mezzo fra le due
    # date. Cosi' la radice di un livello e un concetto dentro l'albero dicono la
    # stessa cosa: la pagina legge il sommario della base quando si scende, e qui
    # i numeri si calcolano allo stesso modo. «vaghi» sono i pezzi che non si
    # collocano nel tempo: senza data, oppure con una datazione piu' larga di
    # «precisa» anni. Un test confronta questi conti con il sommario della base.
    par = cat['parametri']
    quarto = par['quarto']
    # Colonna 5 della riga: la fonte il luogo lo ha scritto, oppure ArMoni lo ha
    # ricavato (quasi sempre dalla nazionalita' di chi ha fatto il pezzo). Si contano
    # separati, come fa il sommario della base: dichiarato e dedotto restano distinti.
    luoghi, scritti, quarti, con_data, con_luogo, vaghi = Counter(), Counter(), Counter(), 0, 0, 0
    for riga in pezzi.values():
        d0, d1 = riga[1], riga[2]
        if d0 is not None and comune.data_precisa(d0, d1):
            quarti[(d0 + d1) // 2 // quarto * quarto] += 1
        else:
            vaghi += 1          # come la base: senza data, oppure con una datazione troppo larga
        if d0 is not None:
            con_data += 1
        if riga[4]:
            con_luogo += 1
        for li in riga[4]:
            luoghi[li] += 1
            if riga[5]:
                scritti[li] += 1

    con = cat['concetti']
    return {
        'id': amb['id'], 'nome': amb['nome'], 'larghezza': amb['larghezza'],
        'forme': amb['forme'], 'conta': amb['conta'], 'attesa': amb.get('attesa'),
        'pezzi': len(pezzi),
        'con_data': con_data, 'con_luogo': con_luogo, 'vaghi': vaghi,
        # 'i' e' la posizione nel catalogo: serve alla pagina per scendere l'albero
        # (i figli di un concetto) e per aprire il suo tema in «Cerca un tema».
        'radici': [{'nome': r['nome'], 'aat': r['aat'], 'q': r.get('q'),
                    'i': r['i'], 'pezzi': con[r['i']]['n']} for r in trovate],
        'radici_mancanti': [{'nome': r['nome'], 'aat': r['aat']} for r in mancanti],
        'luoghi': [{'nome': con[i]['e'][0], 'q': con[i].get('q'),
                    'lat': con[i].get('lat'), 'lon': con[i].get('lon'), 'pezzi': n,
                    'scritto': scritti.get(i, 0)}
                   for i, n in luoghi.most_common() if con[i].get('lat') is not None],
        'quarti': [[a, n] for a, n in sorted(quarti.items())],
    }


def main():
    cfg, cat = leggi()
    per_q, per_aat = indice_radici(cat)
    liv = [livello(cat, per_q, per_aat, a) for a in cfg['ambiti']]

    out = {'versione': cfg['versione'], 'fonte': cfg['fonte'], 'nota': cfg['nota'],
           'quarto': cat['parametri']['quarto'],   # il passo del tempo e' quello della base
           'conteggio': cfg['conteggio'], 'due_larghezze': cfg['due_larghezze'],
           'livelli': liv}
    json.dump(out, open(USCITA, 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    if not os.environ.get('ARMONI_AMBITI'):  # le misure nel repository restano quelle del ramo main
        scrivi_misure(cfg, liv)
    print(len(liv), 'livelli;', sum(l['pezzi'] for l in liv), 'pezzi contati per ambito (con sovrapposizioni fra ambiti)')


def scrivi_misure(cfg, liv):
    r = ['# Livelli degli ambiti', '',
         'Generato da `src/ambiti.py` dalla configurazione `data/ambiti.json` e dai file che la',
         'base pubblica per «Cerca un tema». I pezzi sono distinti: ognuno compare una volta.', '',
         '| ambito | larghezza | forme | conta | pezzi | con data | con luogo | luoghi | radici |',
         '| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for l in liv:
        pct = lambda k: f'{k} ({100 * k / l["pezzi"]:.0f}%)' if l['pezzi'] else '—'
        r.append(f'| {l["nome"]} | {l["larghezza"]} | {" ".join(l["forme"])} | {l["conta"]} | '
                 f'{l["pezzi"]} | {pct(l["con_data"])} | {pct(l["con_luogo"])} | '
                 f'{len(l["luoghi"])} | {len(l["radici"])} |')

    vuoti = [l for l in liv if not l['pezzi']]
    if vuoti:
        r += ['', '## Livelli vuoti, e perche' + "'", '',
              'Un livello vuoto non e' + "'" + ' un errore: dice che le fonti mancano, o che manca al',
              'modello il dato che servirebbe. Si mostra come tale.', '']
        for l in vuoti:
            r.append(f'- **{l["nome"]}** ({l["larghezza"]}): {l.get("attesa") or "nessuna radice dichiarata."}')

    r += ['', '## Radici di ogni ambito', '']
    for l in liv:
        if not l['radici'] and not l['radici_mancanti']:
            r.append(f'- **{l["nome"]}**: nessuna radice dichiarata (ambito previsto, non ancora definito).')
            continue
        d = ', '.join(f'{x["nome"]} ({x["pezzi"]})' for x in l['radici']) or '—'
        r.append(f'- **{l["nome"]}**: {d}')
        if l['radici_mancanti']:
            r.append(f'  - assenti dal catalogo: ' + ', '.join(x['nome'] for x in l['radici_mancanti']))

    r += ['', '## Le due larghezze', '', cfg['due_larghezze'], '',
          '## Perche' + "'" + ' la disciplina non si ricava dalla materia', '',
          cfg['perche_la_disciplina_non_si_ricava_dalla_materia'], '']
    (ROOT / 'out').mkdir(exist_ok=True)
    open(ROOT / 'out/ambiti.md', 'w', encoding='utf-8').write('\n'.join(r) + '\n')


if __name__ == '__main__':
    main()
