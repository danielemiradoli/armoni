# Atlante — primo taglio: il filo del blu e bianco

Atlante storico e geografico della storia dell'arte globale, costruito sul modello ad asserzioni di Armoni. Prototipo sperimentale. La domanda che mette alla prova l'idea: **come si è mosso il blu e bianco fra continenti e secoli, e quanto di questo movimento le fonti aperte permettono davvero di vedere?**

## Strati

| strato | contenuto | file |
| --- | --- | --- |
| 0 · spazio-tempo | confini storici per istantanee (700–2010, 29 anni), terre emerse | `web/confini/`, `web/terre.json` |
| 1 · periodi | **PeriodO** più le epoche di **Japan Search** (in giapponese): 1.237 definizioni di periodo per 10 regioni, ognuna con l'autorità che la definisce e la lingua del nome; in alternativa le dinastie di Wikidata | `data/p0d.json`, `web/periodo.json`, `data/periodi.csv` |
| 2 · luoghi | i luoghi vengono dalla base (`armoni/luoghi.py`): 109 nel filo blu, 104 in quello della lacca, ognuno con QID, **precisione** letta da Wikidata, metodo e macro-regione. `data/luoghi.csv` resta il gazzettiere di ripiego | `web/luoghi.json` |
| 3 · entità | 8.977 pezzi del filo blu e bianco: eMuseum 5.098, ColBase 1.747, Met 1.649, Cleveland 381, Wikidata fuori dagli Stati Uniti 102. Ognuno con origine, sede attuale, mercato dichiarato e intervallo di datazione; 7.464 hanno una data. Il filo della lacca ne ha altri 5.235 (`web/fili/lacca/`) | `web/opere.json` |
| 4 · relazioni | origine → sede (spostamento), origine → mercato (solo se il catalogo scrive «for … market») | calcolate nella pagina |
| 3b · densità V&A | 6.396 ceramiche del V&A ridotte a conteggi per luogo e decennio, senza schede (condizioni d'uso del museo) | `web/densita_vam.json` |
| 3c · consumo dalla letteratura | siti archeologici (costa swahili e oltre) con i numeri dei frammenti cinesi ricavati da articoli; ogni numero con autore e pagina; `src/letteratura.py` rifiuta righe senza provenienza | `data/siti_consumo.csv`, `data/bibliografia.csv`, `data/letteratura.csv` |
| 5 · analisi | densità per decennio, silenzio delle fonti (precisione, ipotesi, assenze) | calcolate nella pagina |
| C · contesti | **fenomeni artistici** di Wikidata in quattro dei cinque tipi previsti (movimento, scuola, stile, periodizzazione dinastica; la macro-tendenza è ancora vuota), collocati nello spazio e nel tempo, con lo Stato di allora (dai confini storici), il nome di oggi, la macro-regione (11, `data/macroregioni.csv`) e le guerre o rivoluzioni negli anni della nascita. Livello di **accostamento**: non è collegato alle opere. 1.035 voci su 4.116 hanno data e luogo. Le **relazioni** fra fenomeni (influenzato da, parte di, segue, sostituisce) entrano solo se dichiarate su Wikidata, in un livello separato; misure in `out/contesti.md` | `src/contesti.py`, `web/contesti.json` |

Ogni pezzo porta il **grado d'inclusione** (`documentato`: il record nomina il blu; `ipotetico`: manifattura nota per il blu, record muto sul colore) e il **criterio** con cui è entrato.

## Tre viste

- `#ricerca` — strati, filtri, contesto per luogo e per pezzo, Tavolo per accostare pezzi diversi (tenuto solo nel browser).
- `#percorso` — dieci tappe guidate. Ogni frase con riferimento tra parentesi rimanda a pagina o paragrafo di una fonte letta per intero; quanto non ha fonte sta in un riquadro «Da verificare». I numeri sono calcolati sui dati.
- `#qualita` — dove l'atlante regge e dove no: per regione e secolo, quota documentata, quota localizzata per città, pezzi, conteggi V&A (`src/qualita.py`, `out/qualita.md`).

## Riprodurre

```
# scaricare i due CSV in data/raw/ (URL in MANIFEST.md)
sh src/confini.sh          # richiede mapshaper
python3 src/fetch_emuseum.py elenco && python3 src/fetch_emuseum.py dettagli 3000   # musei pubblici coreani; con FILO=lacca per il secondo filo
python3 src/fetch_aic.py   # Art Institute of Chicago, filo lacca
python3 src/build.py       # filo blu e bianco (nucleo: ../armoni/fili/blu.toml): web/*.json, out/metrics.md
python3 src/filo_lacca.py  # filo lacca (nucleo: ../armoni/fili/lacca.toml): web/fili/lacca/*.json, out/filo_lacca.md
python3 -m armoni.asserzioni blu lacca   # dalla radice del repository: l'archivio delle asserzioni (out/armoni.sqlite, out/asserzioni.md)
cd .. && python3 -m armoni.prelievi && cd atlante   # registro dei prelievi: pezzi nuovi, usciti e cambiati rispetto al giro precedente (data/prelievi/)
python3 src/stato_allora.py   # lo stato di allora dalla base in opere.json dei fili, le stesse parole di «Cerca un tema»
cd src && python3 regioni_luoghi.py && cd ..   # macro-regione di ogni luogo, la stessa dei contesti
python3 src/equilibrio_immagini.py   # guardia: se in una regione con almeno 100 pezzi la quota con immagine scende sotto i 3/4 di quella del filo, le immagini del filo si sospendono
python3 src/periodo.py && python3 src/letteratura.py
python3 src/fetch_vam.py && sha256sum data/raw/vam.csv | cut -c1-16   # l'impronta si prende PRIMA di cancellare, e va in MANIFEST.md
python3 src/densita_vam.py && rm data/raw/vam.csv   # V&A: solo conteggi, il grezzo si cancella subito
python3 src/scarica_wikidata.py contesti ceramiche   # le query di Wikidata, prima a mano su query.wikidata.org
python3 src/contesti.py    # richiede shapely; scrive web/contesti.json e out/contesti.md
python3 src/scarica_wikidata.py paesi --rifai && python3 src/qualita.py   # dopo i luoghi nuovi: altrimenti finiscono in «regione non determinata»
python3 src/scarica_wikidata.py aree --rifai && python3 src/aree.py   # aloni: superficie dichiarata su Wikidata, o il poligono del paese quando il luogo è un paese
cd .. && python3 -m armoni.indice && cd atlante   # «Cerca un tema», che i livelli degli ambiti leggono
python3 src/ambiti.py      # livelli degli ambiti: web/ambiti.json, out/ambiti.md
python3 src/universi.py    # su quanti pezzi lavora ogni strumento: web/lib/universi.json, i numeri della barra
cd .. && python3 -m armoni.scarica_vocabolari aat_italiano && cd atlante   # nomi italiani di Getty AAT, per il giro successivo
python3 -m pytest tests    # 45 guardie (122 con quelle della base)
cd web && python3 -m http.server
```

## Cosa i dati dicono già (out/metrics.md)

- **Il 62% dei pezzi è localizzato solo per paese**, l'11% per città. Jingdezhen compare in 340 schede, «Cina» in 959, «Corea» in 4.666: i musei coreani di eMuseum portano 5.098 pezzi e quasi mai dicono dove sono stati fatti, oltre al paese.
- Il V&A, anche se solo in forma di conteggi, ribalta la precisione: **il 68% dei suoi pezzi collocati è localizzato per città**, contro il 25% delle altre fonti; Jingdezhen vi compare 1.339 volte. Ma è un museo inglese, e la sua densità si concentra in Inghilterra.
- Con ColBase (1.707 ceramiche dei musei nazionali giapponesi, CC BY) le schede conservate negli Stati Uniti scendono dal 95% al **53%**. Ma ColBase porta il proprio silenzio: 1.332 pezzi senza luogo d'origine nel record (quasi tutti nel dipartimento di ceramica giapponese, che non lo dichiara; non lo deduciamo dal dipartimento perché vi compaiono anche pezzi olandesi) e 760 senza data.
- In precedenza il 95% dei pezzi era conservato in **due musei degli Stati Uniti**. La terza fonte (Wikidata, collezioni fuori dagli USA) aggiunge São Paulo, Tokyo, Taipei, Macao, ma porta solo 101 pezzi, 68 dei quali azulejos del Museu Paulista senza data: entrano nei dati e non nel tempo.
- Per Iznik, Delft e Puebla il catalogo spesso non nomina il colore: il 20% del campione è ipotetico.

## Dove l'atlante regge (out/qualita.md)

- In Asia il colore è quasi sempre dichiarato (90-100%) ma il luogo raramente è una città (Giappone 1-14%); in Europa e Anatolia il contrario (città 65-100%, colore dichiarato 3-30% dal Cinquecento: Iznik e Delft). Dove i cataloghi sanno il luogo non sanno il colore, e viceversa.
- Asia meridionale e Africa sono vuote nei cataloghi museali; l'Africa compare solo nello strato bibliografico.
- Fuori dalla tabella: 470 pezzi senza luogo (98 con un luogo dedotto), 1.513 senza data, 4 prima dell'800.
- Dentro la tabella, **74% dei pezzi ha una datazione più larga di 60 anni**: il secolo di una cella è quello del punto medio, quindi un pezzo datato «dinastia Joseon» sta in una colonna sola come se fosse datato a un anno.

## Chi definisce il tempo (out/periodo.md)

- Fra 700 e 2000 PeriodO ha 140 periodi per la Cina, **tutti in inglese**; 93 per l'Iran, tutti in inglese; 85 per il Giappone, 18 in giapponese (un dizionario del 2014). Nessuno in cinese, persiano, coreano, vietnamita.
- Le autorità sono soprattutto il British Museum e la Library of Congress; per alcune regioni compaiono tavole europee del Sette-Ottocento (Priestley 1769, Willard 1835): nel 1700 le Americhe si chiamano «Spanish Mexico», «Portuguese Brasil».
- Japan Search aggiunge 33 epoche definite in giapponese, anche per Cina e Corea: un altro punto di vista, non neutro (usa «李氏朝鮮» per la Corea Joseon, elenca il Manciukuò come epoca cinese). Il suo 中世 finisce nel 1600; il «Middle Ages» di Emerton (1918) nel 1300, il «Medieval» di Historic England nel 1540.
- 93 periodi esistono ma non dicono a quale luogo si applicano (es. «Koryo Dynasty»).

## Il consumo, dalla letteratura (data/letteratura.csv)

- 11 asserzioni da Zhao Bing 2015 (*Afriques* 06, accesso aperto), letto per intero dal browser di Daniele: 7 siti fra Kenya e Tanzania. Ogni riga porta paragrafo e nota.
- Percentuali di ceramica dell'Estremo Oriente sul totale dei frammenti: 0,12% a Shanga, 0,9% a Gedi. Il blu e bianco qui è un bene raro, di élite.
- Ardabil (Medley, *Encyclopaedia Iranica* 1986, accesso aperto): il dono di Shah Abbas I contava 1.162 porcellane, circa 400 blu e bianche, installate nel 1611; 805 portate a Teheran nel 1935. La curva per secolo (37 del XIV, oltre 200 del primo XV, 25-30 del tardo XV, oltre 120 del XVI) segue il calo del commercio dopo il 1436. Il blu e bianco del Trecento di Topkapı viene dal saccheggio della collezione reale di Tabriz nel 1516.
- Topkapı (Tufan, *Millî Saraylar* 26, 2024, in turco, scritto dal responsabile della collezione): 5.373 blu e bianchi in inventario su ~12.000 porcellane cinesi; per epoca 40 Yuan, 54 primo Ming, 288 medio Ming, 2.308 tardo Ming, 2.680 primo Qing (somma 5.370: scarto di 3). Nel 1582, per la festa del principe Mehmed, 397 porcellane cinesi dal tesoro non bastarono: si comprarono 541 piatti di Iznik al bazar.
- Galeone di Manila (Von der Porten 2015, riassunto su tDAR): le porcellane di Drake (1579) e del San Agustín (1595) a Drakes Bay; il carico kraak di un galeone in Baja California datato 1575-1577, con identificazione poi rivista. I Miwok ne fecero gioielli (Zhao 2015 §30).
- Tre tipi di misura: conteggio, percentuale, presenza; unità «frammenti» (scavi) o «pezzi» (collezioni). Una presenza non porta numeri.
- Zhao 2012 (*Journal of World History*) non è ad accesso aperto: su HAL c'è solo la scheda.

## Errori trovati e corretti in costruzione (ora sono test)

- `Tile` prendeva `Textiles`: 11 tessili entrati in silenzio come ceramica.
- Il criterio «elemento Wikidata più noto con quel nome» metteva Worcester, Chelsea e Bow negli Stati Uniti e le fornaci coreane nella Gwangju sbagliata.
- «Mamluk Sultanate» restituiva il sultanato di Delhi: escluso.
- «Puebla» da solo includeva ceramiche precolombiane dell'anno 900.
- «Azulejo» contiene «azul» ma significa piastrella; «sky blue glaze» e «cobalt blue glaze» sono monocromi: esclusi dal grado documentato.
- ColBase: il museo stesso fra i contributori faceva risultare Kyoto origine di 464 pezzi; il donatore «Hirano» conteneva «iran». Ora le regole sui paesi hanno il confine di parola.
- 明治 (Meiji) contiene il carattere di 明 (Ming): l'ordine delle regole conta.
- Con precisione «secolo» Wikidata registra un anno ambiguo (1800 = XVIII o XIX): si tengono entrambe le letture.

## Limiti dichiarati

- Tre fonti, ma il peso è quasi tutto statunitense; nessuna immagine. V&A, ColBase e Japan Search raggiungibili dal 20/11. Europeana, Rijksmuseum, SMK, Te Papa non raggiungibili.
- PeriodO copre le regioni in modo diseguale e quasi solo in inglese: lo strato lo mostra, non lo corregge. Le dinastie di Wikidata servono ancora a datare le schede ColBase che indicano solo l'epoca.
- I confini di historical-basemaps sono GPL-3.0 e approssimati; le istantanee non coprono ogni anno. Restano file di dati separati sotto la loro licenza: l'elenco completo è in `LICENZE.md`.
- Luogo dedotto: 676 schede ColBase del Museo nazionale di Tokyo non dichiarano il luogo; la categoria 陶磁 le indica come ceramica giapponese. La regola, verificata sulle 49 schede della stessa categoria che il luogo lo dichiarano, è giusta 43 volte (88%), e il campione sovrarappresenta i pezzi stranieri. Strato separato, spento di default, fuori dalle metriche di localizzazione.
