# Licenze dei file di `armoni/dati/`

Sono i vocabolari e le tabelle con cui la base riconosce luoghi, concetti e periodi. Ogni file dice anche, al suo
interno, da dove viene (campo `fonte`). Questa nota descrive una scelta di progetto, non un parere legale.

| file | da dove viene | licenza |
| --- | --- | --- |
| `concetti_aat.json.gz`, `concetti_genitori.json`, `concetti_ambigui.json` | Wikidata, con i loro identificativi Getty AAT | CC0 (Wikidata); gli identificativi AAT sono ODC-By, da citare: Getty Art & Architecture Thesaurus |
| `luoghi_wikidata.json.gz`, `luoghi_riconciliati.json.gz`, `luoghi_precisione.json`, `stati_date.json`, `sedi.json` | Wikidata, con i loro identificativi Getty TGN | CC0 (Wikidata); gli identificativi TGN sono ODC-By, da citare: Getty Thesaurus of Geographic Names |
| `concetti_aat_it.json` | Getty AAT, schede Linked Art di data.getty.edu: il nome italiano dove Wikidata non l'ha | ODC-By, da citare: Getty Art & Architecture Thesaurus |
| `periodi_wikidata.json` | Wikidata e PeriodO | CC0 |
| `luoghi_allora.json.gz` | Wikidata (P17 con date, CC0) e i confini storici di André Ourednik, *historical-basemaps* | **GPL-3.0** per la parte ricavata dai confini; testo in `LICENSE-GPL-3.0.txt` |
| `etichette_it.csv`, `etichette_aggiunte.csv`, `confini_nomi_aggiunti.csv` | scritti da ArMoni, ciascuna riga con il motivo | CC0 |
| `linkedart_schema/` | Linked Art | CC BY 4.0 |

Per Getty AAT e TGN la citazione chiesta dal Getty (verificata il 4 dicembre 2026 su getty.edu, «Data & Services»):
«Contains information from the J. Paul Getty Trust, Getty Research Institute, Art & Architecture Thesaurus, which is
made available under the ODC Attribution License», e lo stesso per il Getty Thesaurus of Geographic Names. La base usa
gli identificativi AAT e TGN, non i loro testi: i nomi vengono da Wikidata.
