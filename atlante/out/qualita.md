# Affidabilità dell'atlante per regione e secolo

Rigenerato da `src/qualita.py`. Cella: pezzi · % documentati (blu nel record) · % localizzati per città. Secolo del punto medio della datazione; regione dal paese su Wikidata (P17). Un pezzo entra in un secolo solo se la sua datazione lo colloca: l'incertezza ammessa e' il piu' grande fra 60 anni e un decimo della distanza dal 2000 (per il 1750 bastano 60 anni, per il 3000 a.C. ne servono 500). Gli altri stanno nell'ultima colonna.

| regione | 800 | 900 | 1000 | 1100 | 1200 | 1300 | 1400 | 1500 | 1600 | 1700 | 1800 | 1900 | datazione larga |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cina | — | — | — | — | — | 13 · 100% · 8% | 35 · 100% · 31% | 131 · 90% · 45% | 374 · 96% · 44% | 140 · 93% · 21% | 22 · 95% · 9% | 2 · 100% · 0% | 457 |
| Corea | — | — | — | — | — | — | — | 3 · 100% · 0% | 1 · 100% · 0% | 8 · 100% · 0% | 19 · 100% · 0% | 159 · 100% · 0% | 4116 |
| Giappone | — | — | — | — | — | — | — | — | 120 · 99% · 1% | 115 · 100% · 11% | 155 · 99% · 13% | 132 · 100% · 27% | 322 |
| Sud-est asiatico | — | — | — | — | — | — | — | 3 · 100% · 0% | — | — | — | — | 52 |
| Iran e Asia centrale | 8 · 100% · 38% | — | — | — | 8 · 100% · 75% | 13 · 100% · 85% | 4 · 50% · 50% | — | 6 · 83% · 17% | — | — | — | 49 |
| Asia meridionale | — | — | — | — | — | — | — | — | — | — | — | — | — |
| Anatolia e Mediterraneo | — | — | — | — | 5 · 100% · 0% | — | — | 51 · 6% · 100% | 17 · 0% · 100% | 2 · 50% · 0% | — | 1 · 0% · 100% | 62 |
| Africa | — | — | — | — | — | — | — | — | — | — | — | — | — |
| Europa | — | — | — | — | — | — | 3 · 100% · 33% | 4 · 100% · 100% | 77 · 17% · 52% | 162 · 22% · 81% | 13 · 92% · 54% | 2 · 0% · 100% | 93 |
| Americhe | — | — | — | — | — | — | — | — | 3 · 0% · 100% | 7 · 29% · 86% | 5 · 100% · 20% | 2 · 100% · 0% | 1 |

Collocati in un secolo: 1825 pezzi. Con una datazione che non li colloca: 5152, nell'ultima colonna. Non sono pezzi senza data: la fonte spesso da' il nome di un periodo — 4.013 pezzi coreani sono datati 1392-1897, cioe' la dinastia Joseon per intero — e un periodo non si schiaccia su un secolo.

## Le datazioni larghe, per periodo dichiarato

Dei 5152 pezzi con una datazione larga, 4903 portano il nome di un periodo che ArMoni conosce; 341 no, e di quelli la fonte da' solo un intervallo lungo.

| periodo | anni | pezzi |
| --- | ---: | ---: |
| dinastia Joseon | 1392-1897 | 4094 |
| periodo Edo | 1603-1868 | 291 |
| dinastia Qing | 1636-1912 | 274 |
| dinastia Ming | 1368-1644 | 142 |
| Kangxi dynastic style | 1661-1722 | 75 |
| Wanli | 1573-1620 | 11 |
| Yuan | 1271-1368 | 9 |
| periodo Meiji | 1868-1912 | 3 |
| Genroku | 1688-1704 | 2 |
| Genbun | 1736-1741 | 1 |
| Impero coreano | 1897-1910 | 1 |


Fuori dalla tabella: senza luogo 463, di cui con luogo dedotto 97, senza data 1491, regione non determinata 0, luogo senza coordinate 0, fuori scala (prima dell'800) 3.
Asserzioni bibliografiche (consumo): 35, in `data/letteratura.csv`.

## Fonti cercate e non raggiunte

- **Museo nazionale del Palazzo, Taipei (odapi.npm.gov.tw, dataset ceramiche)** (Cina, 2026-11-21): connessione interrotta o scaduta, sia dal server di Armoni sia dal browser in Italia. Ripiego: nessuno: non ho trovato copie del dataset altrove. Prossimo passo: richiesta scritta al referente del dataset.
