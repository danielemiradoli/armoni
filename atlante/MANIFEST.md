# Atlante — fonti

Prelievo del 6 dicembre 2026 (il precedente era del 3 dicembre); eMuseum il 7 dicembre, perché il 6 il suo server era fermo per lavori del Museo nazionale di Corea. I file grezzi stanno in `data/raw/` e **non** sono nel repository (superano i 100 MB); si riscaricano dagli URL qui sotto e si confrontano con le impronte. Le sorgenti sono allineate al ramo principale, non a un commit: se un'impronta cambia, la fonte è cambiata.

Licenza registrata **per campo**, non per fonte (vedi `claude/integrazione_visione.md` §3C).

| file | fonte | sha256 | campi usati | licenza dei campi | immagini |
| --- | --- | --- | --- | --- | --- |
| `MetObjects.csv` | `media.githubusercontent.com/media/metmuseum/openaccess/master/MetObjects.csv` | `e1983a5e63065f0f…` | titolo, cultura, date, tecnica, luogo, link, Wikidata | CC0 | non usate; record con `Is Public Domain = False` marcati |
| `cma_data.csv` | `media.githubusercontent.com/media/ClevelandMuseumArt/openaccess/master/data.csv` | `ddb1e1769876d05e…` | titolo, cultura, date, tecnica, descrizione, url | CC0 (`share_license_status`) | non usate: il CDN non è raggiungibile e la pagina pubblicata non carica immagini remote |
| `data/luoghi.csv` | Wikidata, query in `data/query/luoghi*.rq`, `zone.rq` | nel repository | coordinate P625, QID | CC0 | — |
| `data/periodi.csv` | Wikidata, `data/query/periodi.rq` | nel repository | P571/P576 o P580/P582 | CC0 | — |
| `wikidata_ceramiche.csv` | Wikidata, `data/query/wikidata_ceramiche.rq` (oggetti in porcellana o ceramica con collezione fuori dagli Stati Uniti; 3.692 item, uguale al `COUNT` indipendente chiesto al servizio) | `a03618b2d13870c3…` | etichette, descrizioni, P571 con precisione, P495, P1071, P195 | CC0 | — |
| `vam.csv` | `api.vam.ac.uk/v2/objects/search`, frasi esatte «underglaze blue» e «blue and white» (`src/fetch_vam.py`; 10.037 oggetti il 3/12 e il 6/12/2026, conteggi uguali a quelli dichiarati dall'API) | `d6f74af44c124ab9…` (6/12/2026) | luogo, data, materiale, tipo, titolo (solo per riconoscere il luogo) | **condizioni V&A §9: uso non commerciale; vietato conservare i contenuti oltre 4 settimane** — il file non entra nel repository; **cancellato il 6/12/2026**, giorno stesso del prelievo, subito dopo l'impronta e il conteggio delle righe (il prelievo del 3 dicembre era stato cancellato senza impronta); nella pagina solo `web/densita_vam.json`, conteggi per luogo e decennio | non usate |
| `colbase.json` | Japan Search, `jpsearch.go.jp/api/item/search/jps-cross`, banca dati `cobas` (ColBase), parole 染付 e 青花 (`src/fetch_colbase.py`; 1.725 oggetti il 6/12/2026, 1.768 il 3/12: conteggi uguali a quelli dichiarati: 43 in meno, come saldo di 97 pezzi usciti dai fili e 54 entrati (`data/prelievi/registro.md`)) | `c566ca2bcf179445…` | titolo ja/en, contributori (forno, paese), epoca, materiale, link | **CC BY** (政府標準利用規約 2.0), attribuzione: «出典: ColBase» | non usate (la pagina non carica immagini remote) |
| `emuseum/elenco.jsonl`, `emuseum/dettagli.jsonl` | pagine pubbliche di emuseum.go.kr (ricerca «청화백자», poi una pagina di dettaglio per oggetto; `src/fetch_emuseum.py`, 5 richieste in parallelo, robots.txt rispettato; 7.980 schede il 3/12 e il 7/12/2026; l'impronta non si confronta, perché le richieste in parallelo scrivono le righe in un ordine ogni volta diverso: si confrontano i conteggi. Il limite che si passa a `dettagli` è in secondi, non in schede: il comando si rilancia finché le schede non sono tutte) | si rigenerano col comando | nome, nazione/epoca, classe, materiale, misure, museo, licenza | KOGL tipo 1 per le schede usate; le altre restano solo nel grezzo e non entrano nel sito | non usate |
| `emuseum_lacca/*.jsonl` | come sopra, con `FILO=lacca`: parole 칠기, 나전, 옻칠 (4.145 schede il 3/12 e il 7/12/2026) | si rigenerano col comando | come sopra | come sopra | non usate |
| `aic/lacca.jsonl` | api.artic.edu, ricerca per frase su tecnica e materiale: lacquer, japanned, maki-e, urushi (`src/fetch_aic.py`; 914 oggetti il 3/12 e il 6/12/2026) | si rigenera col comando | titolo, data, luogo d'origine, tecnica, dipartimento | CC0 | non usate |
| `data/p0d.json` | PeriodO, `n2t.net/ark:/99152/p0d.json`, scaricato e caricato a mano da Daniele il 20/11/2026 (commit `d09e90d`) | `c745db85d7403025…` | periodi, autorità, copertura spaziale, lingua | pubblico dominio (CC0) | — |
| `data/jps_epoche.csv` | Japan Search, `jpsearch.go.jp/rdf/sparql`, `data/query/jps_epoche.rq` (72 epoche `HistoricalEra`, 48 con intervallo) | `ff83c982bbf36c6e…` | nome, intervallo, epoca madre, equivalente Wikidata | metadati CC0 per principio secondo le linee guida di Japan Search (manuale di collegamento, 2019; possibili eccezioni per singola banca dati), con richiesta di citare la fonte: citata nel README e nella pagina | — |
| `web/confini/*.json` | `aourednik/historical-basemaps`, `geojson/world_<anno>.geojson`, semplificati al 4% con mapshaper | sotto | NAME, geometrie | **GPL-3.0** | — |
| `confini/world_2010.geojson` | `aourednik/historical-basemaps`, `geojson/world_2010.geojson` (ripiego degli aloni: il poligono del paese di oggi, solo quando il luogo è esso stesso un paese) | `d8d61fefa4a507e3…` | NAME, geometrie | **GPL-3.0** | — |
| `web/terre.json` | npm `world-atlas@2.0.2`, `land-110m.json` (Natural Earth) | — | geometrie | pacchetto ISC, dati Natural Earth di pubblico dominio | — |

Impronte dei confini grezzi del 6 dicembre 2026 (primi 16 caratteri), tutti i 39 anni che `src/confini.sh` scarica. Rispetto al 3 dicembre, quando il MANIFEST ne elencava 23 più il 2010, sono cambiati i 13 file dal 1500 al 1945; quelli fino al 1492 e il 2010 sono uguali.

| file | sha256 |
| --- | --- |
| `world_bc500.geojson` | `f72bc06ca45a9f68` |
| `world_bc323.geojson` | `3e90c33ce668d955` |
| `world_bc200.geojson` | `e192a3330a7e5135` |
| `world_bc1.geojson` | `830fac0104ebafff` |
| `world_100.geojson` | `d3dba3d4988e481d` |
| `world_200.geojson` | `ef811868efee04b5` |
| `world_300.geojson` | `86e6a21cd7a26230` |
| `world_400.geojson` | `3a3cf57e1d117e81` |
| `world_500.geojson` | `06f7512efec9151b` |
| `world_600.geojson` | `e8d285de5d4257c5` |
| `world_700.geojson` | `bb66ebee15e57f5d` |
| `world_800.geojson` | `9d046cdc4662109c` |
| `world_900.geojson` | `f483b93e799d6518` |
| `world_1000.geojson` | `2140776fd7888c1d` |
| `world_1100.geojson` | `8b038ee5ec8f032d` |
| `world_1200.geojson` | `2d6913ecedb38e26` |
| `world_1279.geojson` | `839f48f61d984dd5` |
| `world_1300.geojson` | `a27985e60d936611` |
| `world_1400.geojson` | `c6b0efcb42d9520a` |
| `world_1492.geojson` | `b0e6b0f299fc7b19` |
| `world_1500.geojson` | `140a2824df2427ef` |
| `world_1530.geojson` | `cf6cc73050a2a4f2` |
| `world_1600.geojson` | `a93f7fd80caad186` |
| `world_1650.geojson` | `95c0717f7650fe53` |
| `world_1700.geojson` | `bf9c8e2a43a1dc8e` |
| `world_1715.geojson` | `f8ec89b735618a68` |
| `world_1783.geojson` | `aff40cbd92ec3cbd` |
| `world_1800.geojson` | `eedf4d6fb07746fc` |
| `world_1815.geojson` | `9f7e5deb9bcd0f19` |
| `world_1880.geojson` | `aa3ed0aff5b15c15` |
| `world_1900.geojson` | `d0045ea5c4636746` |
| `world_1914.geojson` | `f1e5cc1d0931fe08` |
| `world_1920.geojson` | `dc9d6ea15e05c80e` |
| `world_1930.geojson` | `2d7f5a8064427c49` |
| `world_1938.geojson` | `89cb863333cada55` |
| `world_1945.geojson` | `5babc6248f81dc3f` |
| `world_1960.geojson` | `c8f5ce1a919833f4` |
| `world_1994.geojson` | `634c584371c1aac2` |
| `world_2010.geojson` | `d8d61fefa4a507e3` |
