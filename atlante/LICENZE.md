# Licenze dei componenti dell'atlante

Le licenze stanno in tre strati, come nella sezione «Licenze» del `README.md` alla radice, che è il testo di riferimento: **il codice** è Apache 2.0 (vedi `LICENSE`); **ciò che ArMoni ricava** è CC0, tranne dove viene da dati con un'altra licenza (lo stato di allora ricavato dai confini storici è GPL-3.0); **i dati delle fonti** conservano la licenza della fonte, scritta su ogni asserzione nel campo `licenza`. Un file può contenere più strati: la licenza vale per il singolo dato, non per il file. La pagina pubblica è `web/fonti.html`; un test controlla che ogni fonte presente nei dati vi compaia con la sua licenza.

| componente | file | licenza | attribuzione richiesta |
| --- | --- | --- | --- |
| codice dell'atlante | `src/`, `tests/`, `web/index.html`, `web/atlante.js` | Apache 2.0 | — |
| schede dei pezzi | `web/opere.json`, `web/fili/lacca/opere.json` | tre strati: i dati delle fonti con la licenza della fonte (campo `licenza`: CC0 per Met, Cleveland, Art Institute e Wikidata; CC BY per ColBase; KOGL tipo 1 per eMuseum, righe sotto); le aggiunte di ArMoni CC0, o GPL-3.0 dove vengono dai confini | quella della fonte, in ogni scheda |
| tabelle derivate | `web/luoghi.json`, `web/qualita.json`, `web/copertura.json`, `data/letteratura.csv`, `data/luoghi.csv`, `data/siti_consumo.csv` | CC0; lo stato di allora GPL-3.0 | — (ogni riga cita comunque la propria fonte) |
| metadati Met, Cleveland, Wikidata, PeriodO | ricavati in `web/opere.json`, `web/periodo.json` | CC0 / pubblico dominio | — |
| metadati ColBase | ricavati in `web/opere.json` | CC BY (政府標準利用規約 2.0) | «出典: ColBase», presente in ogni scheda |
| metadati eMuseum (musei pubblici coreani) | ricavati in `web/opere.json`, solo schede con licenza KOGL tipo 1 | KOGL tipo 1 (공공누리 제1유형: attribuzione) | nome del museo che conserva il pezzo ed eMuseum, presenti in ogni scheda; le schede di tipo 2, 3 e 4 non sono usate |
| metadati Art Institute of Chicago (filo lacca) | ricavati in `web/fili/lacca/opere.json` | CC0 (api.artic.edu) | link alla scheda del museo in ogni pezzo |
| epoche di Japan Search | `data/jps_epoche.csv`, in `web/periodo.json` | CC0 per principio, con richiesta di citare la fonte | citata nella pagina e nel README |
| conteggi V&A | `web/densita_vam.json` | condizioni V&A §9 (uso non commerciale); solo conteggi aggregati, nessuna scheda | Victoria and Albert Museum |
| **confini storici** | `web/confini/*.json`, `web/confini/fini/*.json` (dettaglio) | **GPL-3.0**, da `aourednik/historical-basemaps` | André Ourednik, *historical-basemaps* |
| superfici per gli aloni | `web/aree.json` | CC0 (Wikidata); dove manca, area calcolata dai confini 2010 (GPL-3.0) | — |
| stili e movimenti, guerre e rivoluzioni | `web/contesti.json` | CC0 (Wikidata); il nome dello Stato di allora viene dai confini, GPL-3.0 | — |
| librerie di disegno | `web/lib/d3.min.js`, `web/lib/topojson-client.min.js` | ISC (d3, topojson-client) | testi in `web/lib/LICENSE-*.txt` |
| caratteri | `web/lib/font/` (Newsreader, Instrument Sans) | SIL Open Font License 1.1 | testi in `web/lib/font/OFL-*.txt` |
| terre emerse | `web/terre.json`, `web/terre50.json`, `web/terre10.json` (dettaglio, caricati solo ingrandendo) | Natural Earth, pubblico dominio (via npm `world-atlas`, ISC) | — |

I confini sono file di dati separati, distribuiti accanto al codice e non incorporati in esso: restano sotto GPL-3.0, con l'attribuzione qui sopra. Sostituibili con OpenHistoricalMap (CC0) dove la copertura basta. Questa nota descrive una scelta di progetto, non un parere legale.

La pagina non chiede nulla a server di terzi: caratteri e librerie sono serviti insieme al sito, così nessun indirizzo IP dei visitatori viene trasmesso altrove.
