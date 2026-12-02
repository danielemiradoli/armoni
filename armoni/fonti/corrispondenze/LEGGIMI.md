# Corrispondenze dei lettori

Alcune fonti usano un vocabolario controllato proprio (per esempio i materiali del museo coreano e di ColBase).
Il lettore lo traduce nei concetti del modello con queste tabelle: è la fonte ad adattarsi al modello (regola 1).

- `termine`: la voce come la scrive la fonte; per le voci gerarchiche vale la più specifica presente, altrimenti la
  più generale («나무 - 소나무» → «나무»).
- `concetti`: identificativi Wikidata dei concetti Getty AAT (vocabolario `armoni/dati/concetti_aat.json.gz`),
  separati da `;`. Ogni corrispondenza è stata verificata sul vocabolario: per la parola sola Wikidata sbaglia
  (도자기 è l'etichetta coreana di «porcelain», ma significa ceramica in generale).
- Le voci senza un concetto adeguato non compaiono: restano testo (골각패갑, 피모, 합성재질).
