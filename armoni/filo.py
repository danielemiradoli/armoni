"""Il motore dei fili: applica un filo (un file `fili/<nome>.toml`) alle fonti e produce le schede per gli strumenti.

Un filo dice soltanto che cosa entra e con quale criterio: per ogni fonte, quali record guardare (prefiltro),
in quali campi cercare la dichiarazione (il blu, la lacca…), che cosa escludere, quali famiglie o manifatture fanno
entrare un pezzo come ipotesi, e con quali gazzettieri leggere il luogo. Tutto il resto (leggere le fonti,
interpretarne le date, i luoghi strutturati, la sede) sta nei lettori, scritti una volta per tutti i fili.

Uso:  python3 -m armoni.filo blu lacca      (scrive le viste dell'Atlante)
"""
import csv, json, re, sys, tomllib
from collections import Counter
from pathlib import Path

from . import ATLANTE
from .fonti import LETTORI
from .testo import INCERTO, gazzettiere, mercato, trova
from . import periodi as PER
from . import luoghi as L

FILI = Path(__file__).resolve().parent / 'fili'


def carica(nome):
    return tomllib.load(open(FILI / f'{nome}.toml', 'rb'))


def _re(p):
    return re.compile(p, re.I) if p else None


class Contesto:
    """Ciò che un lettore riceve: il prefiltro del filo per quella fonte, i luoghi, il conteggio delle esclusioni."""

    def __init__(self, filo, regole, luoghi, esclusi):
        self.filo, self.luoghi, self._esclusi = filo, luoghi, esclusi
        self.alcuni = [(c['campo'], _re(c['regex'])) for c in regole.get('alcuni', [])]
        self.nessuno = [(c['campo'], _re(c['regex'])) for c in regole.get('nessuno', [])]

    def passa(self, campi):
        if self.alcuni and not any(r.search(campi.get(c, '') or '') for c, r in self.alcuni):
            return False
        return not any(r.search(campi.get(c, '') or '') for c, r in self.nessuno)

    def prefiltra(self, df):
        """Lo stesso prefiltro, vettoriale, per le fonti tabellari (Met, Cleveland)."""
        if self.alcuni:
            m = False
            for c, r in self.alcuni:
                m = m | df[c].str.contains(r.pattern, case=False, regex=True)
            df = df[m]
        for c, r in self.nessuno:
            df = df[~df[c].str.contains(r.pattern, case=False, regex=True)]
        return df

    def escluso(self, motivo):
        self._esclusi[motivo] += 1


def includi(s, reg):
    """(grado, criterio, imitazione) oppure None. Le regole della fonte prevalgono su quelle del filo."""
    campi = s['campi']
    if reg.get('tutto'):  # una collezione intera: entra tutto
        return 'documentato', reg['criterio'], False
    if reg.get('per_campo'):
        coppie = [(campi.get(c, '') or '', dove) for c, dove in reg['testo']]
    else:
        coppie = [(' | '.join(campi.get(c, '') or '' for c in reg['testo']), 'record')]
    testo = ' | '.join(t for t, _ in coppie)
    if reg.get('escludi') and re.search(reg['escludi'], testo, re.I) and not (reg.get('salvo') and re.search(reg['salvo'], testo)):
        return None
    for t, dove in coppie:
        m = re.search(reg['dichiarato'], t, re.I)
        if m:
            return 'documentato', reg['criterio'].format(m=m.group(0), dove=dove) + s.get('nota_data', ''), False
    if reg.get('imitazione'):
        m = re.search(reg['imitazione'], testo, re.I)
        if m:
            return 'documentato', reg['criterio_imitazione'].format(m=m.group(0)), True
    if reg.get('famiglie'):
        tf = ' | '.join(campi.get(c, '') or '' for c in reg.get('testo_famiglia', reg['testo']))
        f = trova(reg['famiglie'], tf)
        if f:
            return 'ipotetico', reg['criterio_famiglia'].format(f=f), False
    if reg.get('altrimenti') == 'ipotetico':
        return 'ipotetico', reg['criterio_altrimenti'].format(**campi), False
    return None


RESTI_UMANI = {'Q105525662', 'Q25513701'}  # Getty AAT: human remains (300379896), human bone (300451454)


def resti_umani(rec):
    """Vero se il pezzo è un resto umano: il tipo dichiarato o un materiale dichiarato è «resti umani» o uno dei
    concetti sotto di esso nella gerarchia (osso umano, femore, mummia). Un oggetto che contiene resti umani (un
    reliquiario, un amuleto con capelli) non è escluso per questo: lo è solo se il catalogo lo chiama così."""
    from .asserzioni import tipo_dichiarato, antenati
    from . import vocabolari as V
    dentro = lambda q: q in RESTI_UMANI or bool(RESTI_UMANI & antenati(q))
    _, q, _ = tipo_dichiarato(rec.get('_tipo_dichiarato') or [], rec.get('_lingua'))
    if q and dentro(q):
        return True
    materia = (rec.get('_materia') or ('', None))[0]
    return any(q and dentro(q) for _, q, _ in V.trova(materia, 'concetto'))


def origine(s, ini, fin, centri, paesi):
    """(luogo | None, metodo): il luogo d'origine di un pezzo, con le regole della base. Prima ciò che la fonte dichiara
    in forma strutturata (un QID), poi i campi in cui la scrive (armoni/luoghi.py); i vecchi gazzettieri del filo
    restano solo come ripiego, finché la copertura nuova non è misurata pari o migliore."""
    if s.get('origine'):
        q, m = L.come_luogo(s['origine'], ini, fin)
        if q:
            return q, 'luogo strutturato della fonte' + (f': {m}' if m else '')
    q, m = L.luogo_principale(s.get('luogo_testo', s['cultura']) or '', ini, fin)
    if q:
        return q, 'luogo scritto nel catalogo: ' + m
    # senza un luogo di produzione, quello di ritrovamento: è un'altra cosa, e lo si dice (ricavato, non dichiarato)
    q, m = L.luogo_principale(s.get('ritrovamento_testo') or '', ini, fin, ritrovamento=True)
    if q:
        return q, 'ricavato dal luogo di ritrovamento scritto nel catalogo (dove è stato trovato, non dove è stato fatto): ' + m
    g = trova(centri, s.get('centro', '')) or trova(paesi, s.get('paese', ''))
    if g:
        q, m = L.luogo_principale(g, ini, fin)
        if q:
            return q, f'gazzettiere del filo (ripiego): «{g}», ' + m
    return None, None


def costruisci(nome):
    cfg = carica(nome)
    # i luoghi vengono dalla base (armoni/luoghi.py): un QID, o «territorio:Q…». `registro` raccoglie le schede dei luoghi
    # che una fonte porta con sé (Wikidata: QID fuori vocabolario, con nome e coordinate); `metodi` il primo motivo con
    # cui la base ha riconosciuto ciascun luogo
    registro, metodi = {}, {}
    opere, esclusi, scarti, senza_coord, come = [], Counter(), Counter(), Counter(), Counter()
    for fonte, fr in cfg['fonti'].items():
        reg = {**cfg['inclusione'], **fr}
        ctx = Contesto(nome, fr, registro, esclusi)
        centri = gazzettiere(*fr.get('centri_extra', []), *cfg['centri'])
        paesi = gazzettiere(*fr.get('paesi_extra', []), *cfg['paesi'])
        for s in LETTORI[fonte].schede(ctx):
            inc = includi(s, reg)
            if not inc:
                continue
            grado, criterio, imit = inc
            ini, fin = s['inizio'], s['fine']
            if ini is None or fin is None or ini > fin:
                scarti['date assenti o invertite'] += 1
                ini = fin = None
            o, metodo = origine(s, ini, fin, centri, paesi)
            come[metodo.split(':')[0] if o else 'nessun luogo'] += 1
            if o:
                metodi.setdefault(o, metodo)
            if 'mercato' in s:
                mk, export = s['mercato'], s['export_senza_meta']
            else:
                mk, export = mercato(s['cultura'])
                mk = mk and L.luogo_principale(mk, ini, fin)[0]
            rec = dict(id=s['id'], fonte=s['fonte'], titolo=s['titolo'], cultura=s['cultura'], data_testo=s['data_testo'],
                       inizio=ini, fine=fin, tecnica=s['tecnica'], classe=s.get('classe', ''), grado=grado, criterio=criterio,
                       imitazione=imit, url=s['url'], licenza=s['licenza'], wikidata=s.get('wikidata', ''),
                       origine=o, origine_metodo=metodo if o else None, origine_incerta=s['incerto'] if s.get('incerto') is not None else bool(INCERTO.search(s['cultura'])),
                       sede=s.get('sede') or fr.get('sede'), mercato=mk, export_senza_meta=export,
                       **s.get('extra', {}))
            if 'deduci' in s:
                rec.update(s['deduci'](o))
                if rec.get('origine_dedotta'):  # il lettore nomina il luogo dedotto; la base lo riconosce
                    rec['origine_dedotta'] = L.luogo_principale(rec['origine_dedotta'], ini, fin)[0]
            # dichiarati dal catalogo, conservati per le asserzioni (periodo, artefice); non vanno nelle viste
            rec['_dichiarati'] = {k: s[k] for k in ('periodo', 'dinastia', 'artefice') if s.get(k)}
            # il custode come lo dichiara la fonte (un'istituzione, in qualunque lingua): distinto dalla «sede»,
            # che è il punto sulla mappa scelto per la vista
            # la materia come la dichiara la fonte; i concetti, se il lettore ha una tabella di corrispondenza
            rec['_luogo_testo'] = s.get('luogo_testo', s['cultura']) or ''
            rec['_ritrovamento'] = (s.get('ritrovamento_testo') or '', s.get('ritrovamento_contesto') or '')
            rec['_metodo_datazione'] = s.get('metodo_datazione') or ''
            # l'immagine nella fonte e la sua licenza, distinta da quella dei metadati (armoni/immagini.py)
            rec['_immagine'] = (s.get('immagine') or '', s.get('immagine_licenza') or '',
                                s.get('immagine_motivo') or ('' if s.get('immagine') else 'la fonte non dà immagini'))
            # per le viste: la licenza della fotografia, o perché non c'è (la miniatura sta in immagini/indice.json)
            rec['immagine_licenza'] = rec['_immagine'][1] if rec['_immagine'][0] else None
            rec['immagine_motivo'] = None if rec['_immagine'][0] else rec['_immagine'][2]
            rec['_tipo_dichiarato'] = s.get('tipo_dichiarato') or ''
            rec['_nazionalita'] = s.get('nazionalita') or ''
            rec['_lingua'] = s.get('lingua')
            rec['_tipo_in_materia'] = s.get('tipo_in_materia') or []
            rec['_materia'] = (s.get('materia') or s.get('tecnica') or '', s.get('materiali'))
            if 'custode' in s:
                rec['_custode'] = (s['custode'], s.get('custode_qid'))
            elif s.get('sede'):  # il museo della fonte (un QID): il nome viene da Wikidata (armoni/dati/sedi.json)
                rec['_custode'] = (L.scheda(s['sede'])['nome'], s['sede'])
            else:
                rec['_custode'] = (None, None)
            # periodi dichiarati dal catalogo e riconosciuti nel vocabolario comune (armoni/periodi.py): solo i QID
            rec['periodi'] = list(dict.fromkeys(q for k in ('periodo', 'dinastia') for _, q, _ in PER.riconosci(s.get(k, ''), ini, fin) if q))
            # i resti umani non entrano nelle schede: si contano soltanto (decisione di Daniele, 4 dicembre 2026)
            if resti_umani(rec):
                esclusi['resti umani (solo contati)'] += 1
                continue
            opere.append(rec)
    from tipi import tipo  # atlante/src/tipi.py: lettura del tipo di oggetto dal nome
    for rec in opere:
        rec['tipo'], rec['tipo_parola'] = tipo(rec['titolo'], rec.get('classe'))
    luoghi = {}
    for k in {x for o in opere for x in (o['origine'], o['sede'], o['mercato'], o.get('origine_dedotta')) if x}:
        luoghi[k] = L.scheda(k, metodi.get(k, ''), registro)
        if luoghi[k]['lat'] is None:
            senza_coord[k] += 1
    return dict(cfg=cfg, opere=opere, luoghi=luoghi, esclusi=esclusi, scarti=scarti, senza_coord=senza_coord, come=come)


def scrivi(nome):
    r = costruisci(nome)
    out = ATLANTE / r['cfg']['uscita']
    out.mkdir(parents=True, exist_ok=True)
    viste = [{k: v for k, v in o.items() if not k.startswith('_')} for o in r['opere']]
    with open(out / 'opere.json', 'w', encoding='utf-8') as f:
        f.write('[\n' + ',\n'.join(json.dumps(o, ensure_ascii=False) for o in viste) + '\n]\n')
    json.dump([r['luoghi'][k] for k in sorted(r['luoghi']) if r['luoghi'][k]['lat'] is not None],
              open(out / 'luoghi.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    import copertura
    copertura.scrivi(out, viste, r['esclusi'])
    # i concetti di periodo citati, per le schede (nome, date); condivisi da tutti i fili
    voc, _ = PER.vocabolario()
    cartella = ATLANTE / 'web'
    f = cartella / 'periodi_base.json'
    tutti = json.load(open(f, encoding='utf-8')) if f.exists() else {}
    for q in {q for o in viste for q in o['periodi']}:
        tutti[q] = {'n': PER.etichetta(q), 'a': voc[q]['inizio'], 'b': voc[q]['fine']}
    json.dump(dict(sorted(tutti.items())), open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f"{nome}: {len(viste)} pezzi; luogo d'origine {dict(r['come'])}; esclusi {dict(r['esclusi'])}; "
          f"senza coordinate {dict(r['senza_coord'])}")
    return r


if __name__ == '__main__':
    sys.path.insert(0, str(ATLANTE / 'src'))
    for n in sys.argv[1:] or ['blu', 'lacca']:
        scrivi(n)
