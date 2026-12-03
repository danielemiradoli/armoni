"""Il luogo di produzione: un territorio, non uno stato (decisione del 1° dicembre 2026, claude/principio_universalita.md).

Regole, uguali per ogni fonte:
1. gli stati storici (Joseon, lo shogunato Tokugawa, l'impero ottomano) sono entità politiche, non luoghi: nella base
   li trattano i periodi;
2. uno stato vale come luogo solo se le date sono compatibili: un oggetto fatto prima della sua nascita (o dopo la sua
   fine) non può esservi attribuito. Le date sono quelle di Wikidata (stati_date.json); per i comuni non si applica,
   perché Wikidata registra spesso la data dell'ultima fusione amministrativa;
3. al posto di uno stato anacronistico vale il territorio che porta lo stesso nome (la regione culturale «China» per la
   Repubblica Popolare, la «Korea» peninsulare per la Corea del Sud): il legame viene dai nomi su Wikidata, non da una
   tabella nostra; il territorio deve anche stare dove sta lo stato (entro 1.500 km dal suo centro);
4. se un territorio omonimo non c'è, il luogo è il territorio dello stato di oggi, detto così («Giappone (territorio
   attuale)»), come scrivono molti musei: un'area geografica con i confini di oggi, non un'attribuzione a uno stato;
5. se le date mancano, uno stato non si può verificare: vale il territorio;
6. un nome seguito da una parola di periodo («Edo period», «江戸時代») è l'epoca, non il luogo; altrimenti resta un
   luogo («China», «Japan (Arita)», anche se su Wikidata sono alias della dinastia Ming o dello shogunato);
7. un nome di una sola parola e poco documentato (meno di 60 edizioni di Wikipedia) vale come luogo solo se nello
   stesso testo compare anche il suo paese («Early» da «Early Christian» no; «Japan (Arita)» sì);
8. per tutto il resto valgono le regole di vocabolari.scegli; la sostituzione riguarda il concetto che ha vinto,
   non gli sconfitti («French» non diventa un territorio d'oltremare perché la Francia è anacronistica).
"""
import json, math, re
from functools import lru_cache

from . import vocabolari as V
from . import periodi as PER

STATI = {'stato', 'stato storico'}
QUALIF_O_SPAZIO = r'\s*'
VICINO = 1500  # km
POCO_DOCUMENTATO = 60  # edizioni di Wikipedia: molti piccoli centri ne hanno decine create in automatico


@lru_cache(None)
def date_stati():
    return {q: tuple(d) for q, d in json.load(open(V.DATI / 'stati_date.json', encoding='utf-8'))['date'].items()}


def classi(q):
    return set(V.vocabolario('luogo')[0].get(q, {}).get('classi', []))


def anacronistico(q, inizio, fine):
    a, b = date_stati().get(q, (None, None))
    return bool((fine is not None and a is not None and fine < a) or (inizio is not None and b is not None and inizio > b))


def distanza(a, b):
    """Chilometri fra due voci con coordinate (None se ne manca una)."""
    if None in (a.get('lat'), b.get('lat')):
        return None
    p1, p2, l1, l2 = map(math.radians, (a['lat'], b['lat'], a['lon'], b['lon']))
    return 6371 * 2 * math.asin(math.sqrt(math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2))


def territorio_omonimo(stato):
    """Il luogo non statale più documentato il cui nome principale è uno dei nomi dello stato, e che sta dove sta lo
    stato (entro VICINO km dal suo centro): il nome da solo porterebbe al Quartiere Francese di New Orleans per la Francia."""
    voci, _, principali, _ = V.vocabolario('luogo')
    cand = set()
    for ts in voci[stato]['etichette'].values():
        for t in ts:
            cand |= {q for q in principali.get(V.norma(t), ()) if not classi(q) & STATI}
    cand = {q for q in cand if (d := distanza(voci[q], voci[stato])) is not None and d <= VICINO}
    return max(cand, key=lambda q: voci[q].get('sitelinks', 0), default=None)


def territorio_attuale(stato):
    return 'territorio:' + stato


def etichetta(q, lingue=('it', 'en')):
    if q.startswith('territorio:'):
        return V.etichetta('luogo', q.split(':', 1)[1], lingue) + ' (territorio attuale)'
    return V.etichetta('luogo', q, lingue)


def luoghi_di_produzione(testo, inizio=None, fine=None):
    """[(frammento, luogo | None, motivo)]: i luoghi di produzione nominati in un testo, compatibili con le date."""
    _, idx, _, _ = V.vocabolario('luogo')
    out = []
    n = V.norma(testo)
    for f, _, _ in V.trova(testo, 'luogo'):
        # un nome seguito da una parola di periodo («Edo period», «江戸時代», «조선 시대», «Ming dynasty») è l'epoca, non il
        # luogo; altrimenti resta un luogo («Japan (Arita)», anche se per il 1660 «Japan» è un alias dello shogunato)
        if re.search(rf'(?<!\w){re.escape(f)}\s*(?:{QUALIF_O_SPAZIO})?(?:{PER.GENERICHE_PERIODO})', n):
            continue
        cand = set(idx.get(f, ()))
        storici = {q for q in cand if 'stato storico' in classi(q)}
        cand -= storici
        if not cand:
            out.append((f, None, 'entità politica (la tratta il vocabolario dei periodi), non luogo', None))
            continue
        q, m = V.scegli('luogo', cand, chiave=f)
        # la sostituzione riguarda chi ha vinto, non gli sconfitti
        if q:
            q0 = q
            q, m2 = come_luogo(q, inizio, fine)
            m = m2 or m
            out.append((f, q, m, q0))
        else:
            out.append((f, q, m, None))
    # un nome di una sola parola, poco documentato, vale come luogo solo se nel testo compare anche il suo paese:
    # «Early» (da «Early Christian») e «Mat» sono piccoli centri omonimi di parole comuni; «Japan (Arita)» resta
    voci = V.vocabolario('luogo')[0]
    nominati = {x[3] for x in out if x[3]} | {x[1] for x in out if x[1]}
    finale = []
    for f, q, m, q0 in out:
        v = voci.get(q0 or '', {})
        if q0 and ' ' not in f and not V.CJK.search(f) and v.get('sitelinks', 0) < POCO_DOCUMENTATO \
                and not classi(q0) & STATI and v.get('paese'):
            paese = v['paese']
            if paese not in nominati and come_luogo(paese, None, None)[0] not in nominati:
                finale.append((f, None, 'nome di una parola poco documentato, senza il suo paese nel testo'))
                continue
        finale.append((f, q, m))
    return finale


def come_luogo(q, inizio=None, fine=None):
    """(luogo, motivo | None): se q è uno stato che al tempo dell'oggetto non esisteva, o se le date mancano e non si
    può verificare, vale il territorio (omonimo, o quello attuale dello stato)."""
    # un'entità politica (uno stato storico, o ciò che la base conosce come periodo e non come luogo: la dinastia
    # Ming), non un luogo
    if 'stato storico' in classi(q) or (q not in V.vocabolario('luogo')[0] and q in PER.vocabolario()[0]):
        return None, 'entità politica (la tratta il vocabolario dei periodi), non luogo'
    if 'stato' not in classi(q) or not (fine is None or anacronistico(q, inizio, fine)):
        return q, None
    perche = 'date assenti' if fine is None else 'lo stato è posteriore o anteriore all\'oggetto'
    t = territorio_omonimo(q)
    if t:
        return t, f'territorio omonimo di {V.etichetta("luogo", q, ("it", "en"))} ({perche})'
    return territorio_attuale(q), f'territorio attuale ({perche})'


# ---- la scheda di un luogo, per chi lo mostra (l'Atlante, la pagina dei temi) ----

ORDINE_PRECISIONE = ('istituzione', 'citta', 'zona', 'paese', 'regione')  # dal più preciso al più vago


@lru_cache(None)
def _precisioni():
    f = V.DATI / 'luoghi_precisione.json'
    return json.load(open(f, encoding='utf-8'))['precisione'] if f.exists() else {}


@lru_cache(None)
def _sedi():
    f = V.DATI / 'sedi.json'
    return json.load(open(f, encoding='utf-8'))['sedi'] if f.exists() else {}


def precisione(luogo):
    """Uno dei cinque livelli (città, zona, paese, regione, istituzione), letto da Wikidata (P31/P279*); None se il luogo
    non ha nessuna delle classi radice: si dichiara, non si indovina. Il territorio attuale di uno stato è un paese."""
    q = luogo.split(':', 1)[1] if luogo.startswith('territorio:') else luogo
    return _precisioni().get(q)


def luogo_principale(testo, inizio=None, fine=None):
    """(luogo | None, motivo): fra i luoghi nominati nel testo, il più preciso (una città prima del suo paese);
    a parità, il primo nominato."""
    trovati = [(q, m) for _, q, m in luoghi_di_produzione(testo, inizio, fine) if q]
    if not trovati:
        return None, None
    rango = lambda qm: ORDINE_PRECISIONE.index(precisione(qm[0])) if precisione(qm[0]) else len(ORDINE_PRECISIONE)
    return min(trovati, key=rango)


def scheda(luogo, metodo='', registro=None):
    """Il luogo come lo usano le viste: id (il QID, o «territorio:Q…»), nome italiano, coordinate, paese, precisione,
    metodo. `registro` contiene i luoghi che una fonte porta con sé (QID fuori vocabolario, con nome e coordinate)."""
    q = luogo.split(':', 1)[1] if luogo.startswith('territorio:') else luogo
    v = V.vocabolario('luogo')[0].get(q, {})
    s = _sedi().get(q)
    r = (registro or {}).get(luogo, {})
    lat = v.get('lat', s and s['lat'] if s else r.get('lat'))
    lon = v.get('lon', s and s['lon'] if s else r.get('lon'))
    if v:
        nome = etichetta(luogo)
    elif s:
        nome = s['nomi'].get('it') or s['nomi'].get('en') or q
    else:
        nome = r.get('nome', q)
    prec = precisione(luogo) or r.get('precisione') or ('istituzione' if s else None)
    return {'id': luogo, 'qid': luogo, 'nome': nome, 'lat': lat, 'lon': lon, 'paese': v.get('paese'),
            'precisione': prec, 'metodo': metodo or r.get('metodo', '')}
