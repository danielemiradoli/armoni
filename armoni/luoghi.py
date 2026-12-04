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
import gzip, json, math, re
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
    if q not in V.vocabolario('luogo')[0]:  # uno stato di allora: il nome viene dal file degli stati di allora
        return _allora().get('stati', {}).get(q, q)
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
def _siti():
    f = V.DATI / 'luoghi_precisione.json'
    return frozenset(json.load(open(f, encoding='utf-8')).get('siti_archeologici', ())) if f.exists() else frozenset()


def sito_archeologico(luogo):
    """Vero se Wikidata dice che il luogo è un sito archeologico (P31/P279* Q839954). Le viste lo mostrano come
    un'area, mai come un punto esatto (decisione di Daniele, 4 dicembre 2026); la base tiene la precisione della fonte."""
    return (luogo.split(':', 1)[1] if luogo.startswith('territorio:') else luogo) in _siti()


@lru_cache(None)
def _sedi():
    f = V.DATI / 'sedi.json'
    return json.load(open(f, encoding='utf-8'))['sedi'] if f.exists() else {}


def luoghi_di_ritrovamento(testo):
    """[(frammento, luogo | None, motivo)]: i luoghi nominati in un testo di ritrovamento. Questi testi sono indirizzi
    di scavo, dal particolare al generale («Tomb 4, Sheikh Abd el-Qurna, Upper Egypt, Thebes, Egypt»), pieni di nomi
    locali che il vocabolario non ha. Una parola che riconosce un luogo dentro un nome più lungo vale solo se quel luogo
    sta nel paese nominato nel testo: «Lisht» in «Lisht North, Egypt» sì; «Abd» (sigla turca degli Stati Uniti) in
    «Sheikh Abd el-Qurna, Egypt» e «Kings» (contea di New York) in «Valley of the Kings, Egypt» no."""
    voci = V.vocabolario('luogo')[0]
    segmenti = [V.norma(s) for s in re.split(r'[,|;]', testo or '') if s.strip()]
    trovati = luoghi_di_produzione(testo)
    paesi = {q for f, q, _ in trovati if q and f in segmenti and (precisione(q) == 'paese' or q.startswith('territorio:'))}
    paesi |= {p.split(':', 1)[-1] for p in paesi}
    out = []
    for f, q, m in trovati:
        if q and f not in segmenti:
            dentro = (voci.get(q.split(':', 1)[-1], {}).get('paese') or '') in paesi
            if not dentro or q.split(':', 1)[-1] in paesi:
                out.append((f, None, f'parola dentro un nome più lungo, fuori dal paese nominato nel testo ({m})'))
                continue
        out.append((f, q, m))
    return out


def precisione(luogo):
    """Uno dei cinque livelli (città, zona, paese, regione, istituzione), letto da Wikidata (P31/P279*); None se il luogo
    non ha nessuna delle classi radice: si dichiara, non si indovina. Il territorio attuale di uno stato è un paese."""
    q = luogo.split(':', 1)[1] if luogo.startswith('territorio:') else luogo
    return _precisioni().get(q)


def luogo_principale(testo, inizio=None, fine=None, ritrovamento=False):
    """(luogo | None, motivo): fra i luoghi nominati nel testo, il più preciso (una città prima del suo paese);
    a parità, il primo nominato. Con `ritrovamento`, il testo è un luogo di ritrovamento (luoghi_di_ritrovamento)."""
    trovati = [(q, m) for _, q, m in (luoghi_di_ritrovamento(testo) if ritrovamento else luoghi_di_produzione(testo, inizio, fine)) if q]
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
            'precisione': prec, 'metodo': metodo or r.get('metodo', ''), 'sito_archeologico': sito_archeologico(luogo)}


# ---- lo stato di allora (armoni/scarica_vocabolari.py, allora) ----

@lru_cache(None)
def _allora():
    f = V.DATI / 'luoghi_allora.json.gz'
    if not f.exists():
        return {'p17': {}, 'nomi': [], 'confini': {}}
    d = json.load(gzip.open(f, 'rt', encoding='utf-8'))
    d['anni'] = sorted(int(a) for a in d['confini'])
    return d


def _stato_in(q, anno):
    """(stato | None, metodo, licenza) per il punto q in un anno: prima Wikidata (P17 con date), poi i confini storici."""
    d = _allora()
    dich = d['p17'].get(q)
    if dich:
        validi = {s for s, a, b in dich if (a is None or a <= anno) and (b is None or anno <= b) and (a is not None or b is not None)}
        if len(validi) == 1:
            return validi.pop(), 'Wikidata: paese del luogo (P17) con le sue date', 'CC0'
    prima = [a for a in d['anni'] if a <= anno]
    if not prima:
        return None, '', ''
    a = prima[-1]
    v = d['confini'][str(a)].get(q)
    if not v:
        return None, '', ''
    n = d['nomi'][v[0]]
    # il nome del confine vale solo per un'entità di Wikidata che esisteva nell'anno dell'istantanea (_entita_nome)
    q = _entita_nome(v[0], a)
    if not q:
        return None, '', ''
    return q, (f'confini storici approssimati di historical-basemaps (istantanea del {a}, precisione '
                          f'dichiarata {v[1]} su 3), nome «{n["nome"]}» collegato a Wikidata'), 'GPL-3.0'


QUASI_TUTTO = .9  # quota del territorio di oggi che uno stato di allora deve coprire per essere detto il suo


def _entita_nome(i, anno):
    """L'entità di Wikidata per il nome di un confine in un anno. Vale, nell'ordine:
    1. un'entità con data d'inizio e di fine (P571, P576) che comprendono l'anno, con 25 anni di margine: lo stato
       storico («Venice» su una carta del 1715 è la Repubblica di Venezia, 697–1797, non la città);
    2. un paese di oggi (precisione «paese»), se l'anno è dopo la sua nascita, quando Wikidata la dà.
    Altrimenti niente: un nome uguale a quello di una città o di una contea non basta («Naples» non diventa Napoli)."""
    n = _allora()['nomi'][i]
    dentro = lambda e: (e[3] is None or e[3] <= anno + 25) and (e[4] is None or anno <= e[4] + 25)
    storici = [e for e in n.get('entita', []) if e[2] >= 5 and e[3] is not None and e[4] is not None and dentro(e)]
    if storici:
        return storici[0][0]
    paesi = [e for e in n.get('entita', []) if e[2] >= 5 and precisione(e[0]) == 'paese' and dentro(e)]
    return paesi[0][0] if paesi else None


def _stati_del_territorio(q, anno):
    """Per un paese di oggi: [(stato | None, quota)] degli stati che ne coprivano il territorio nell'istantanea
    precedente l'anno, dai confini storici; e l'anno dell'istantanea."""
    d = _allora()
    per = d.get('territori', {}).get(q, {})
    prima = [a for a in sorted(int(a) for a in per) if a <= anno]
    if not prima:
        return [], None
    a = prima[-1]
    return [(_entita_nome(i, a), s) for i, s in per[str(a)]], a


def stato_allora(luogo, inizio, fine):
    """(stato | None, metodo, licenza, valore): lo stato a cui il luogo apparteneva negli anni del pezzo.
    - Un luogo preciso (città, zona): Wikidata, poi i confini storici (_stato_in).
    - Un paese o un territorio intero, di cui la fonte non dice il punto: dai confini storici, lo stato che ne copriva
      almeno il 90%; se allora il territorio era diviso, nessuno stato ma il testo «uno fra: …» con quelli che ne
      coprivano almeno il 10% («uno fra Stato Pontificio, Repubblica di Venezia e altri»), nel campo valore; e se gli
      stati che si riconoscono coprono meno di metà del territorio, niente.
    Non si dice niente se il pezzo non ha date, se la risposta cambia fra l'inizio e la fine della datazione, o se lo
    stato di allora è lo stesso paese di oggi."""
    vuoto = (None, '', '', None)
    if inizio is None or fine is None:
        return vuoto
    anni = (inizio, (inizio + fine) // 2, fine)
    q0 = luogo.split(':', 1)[1] if luogo.startswith('territorio:') else luogo
    if luogo.startswith('territorio:') or precisione(luogo) == 'paese' or q0 in _allora().get('territori', {}):
        risposte = []
        for y in anni:
            stati, a = _stati_del_territorio(q0, y)
            if not stati:
                return vuoto
            noti = [(s, x) for s, x in stati if s]
            if noti and noti[0][1] >= QUASI_TUTTO:
                risposte.append(((noti[0][0],), a, noti[0][1]))
            elif sum(x for s, x in noti) < .5:  # gli stati riconosciuti coprono meno di metà del territorio: si tace
                return vuoto
            else:  # «e altri»: una parte del territorio sta sotto nomi che non si collegano a Wikidata
                altri = sum(x for s, x in stati if not s) >= .1
                risposte.append((tuple(sorted(s for s, x in noti if x >= .1)) + (('…',) if altri else ()), a, None))
        if len({r[0] for r in risposte}) != 1 or risposte[1][0] in ((), ('…',)):
            return vuoto
        stati, a, quota = risposte[1]
        fonte = f'confini storici approssimati di historical-basemaps (istantanea del {a}), confrontati con il paese di oggi'
        if len(stati) == 1 and stati[0] != '…' and quota is None:  # il più grande, ma sotto il 90%: altri pezzi minori
            stati = stati + ('…',)
        if len(stati) == 1 and stati[0] != '…':
            if stati[0] == q0:
                return vuoto
            return stati[0], f'{fonte}: copriva il {round(100 * quota)}% del territorio', 'GPL-3.0', None
        return None, f'{fonte}: allora il territorio era diviso, e la fonte non dice dove fu fatto il pezzo', 'GPL-3.0', \
            'uno fra ' + ', '.join(etichetta(s) for s in stati if s != '…') + (' e altri' if '…' in stati else '')
    if precisione(luogo) in ('regione', None):
        return vuoto
    risposte = [_stato_in(luogo, a) for a in anni]
    if len({r[0] for r in risposte}) != 1:
        return vuoto
    q, metodo, licenza = risposte[1]  # il metodo dell'anno di mezzo
    if not q or q == V.vocabolario('luogo')[0].get(luogo, {}).get('paese'):
        return vuoto
    return q, metodo, licenza, None


def contenitori(luogo):
    """I paesi e i territori di oggi che contengono il luogo, dal più grande: quelli della carta del 2010 il cui confine
    contiene il punto, con un'area maggiore di quella del luogo stesso (un luogo non sta dentro un luogo più piccolo:
    l'Olanda sta nei Paesi Bassi, non il contrario; la Corea del Sud sta nella Corea). Serve alla scala dei temi."""
    d = _allora()
    q = luogo.split(':', 1)[1] if luogo.startswith('territorio:') else luogo
    ultimo = str(max(d.get('anni') or [0]))
    v = d['confini'].get(ultimo, {}).get(q)
    if not v:
        return []
    n = d['nomi'][v[0]]
    cand = [e[0] for e in n.get('entita', [])[:1]] + n.get('anche', [])
    aree = d.get('aree', {})
    mia = aree.get(q, 0)
    return sorted((c for c in cand if c != q and aree.get(c, 0) > mia), key=lambda c: -aree.get(c, 0))
