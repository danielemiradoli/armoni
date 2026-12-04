# Livelli degli ambiti

Generato da `src/ambiti.py` dalla configurazione `data/ambiti.json` e dai file che la
base pubblica per «Cerca un tema». I pezzi sono distinti: ognuno compare una volta.

| ambito | larghezza | forme | conta | pezzi | con data | con luogo | luoghi | radici |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Ceramica | materia | A | pezzi | 8010 | 7047 (88%) | 7762 (97%) | 91 | 1 |
| Lacca | materia | A | pezzi | 3207 | 3163 (99%) | 3195 (100%) | 91 | 3 |
| Metallo | materia | A | pezzi | 1109 | 1093 (99%) | 1108 (100%) | 58 | 1 |
| Legno | materia | A | pezzi | 2013 | 1908 (95%) | 1990 (99%) | 66 | 1 |
| Tessili e fibre | materia | A | pezzi | 276 | 275 (100%) | 276 (100%) | 22 | 3 |
| Vetro | materia | A | pezzi | 54 | 54 (100%) | 53 (98%) | 26 | 1 |
| Pittura | disciplina | A | pezzi | 0 | — | — | 0 | 0 |
| Scultura | disciplina | A | pezzi | 0 | — | — | 0 | 0 |
| Disegno e stampa | disciplina | A B | pezzi | 0 | — | — | 0 | 0 |
| Fotografia | disciplina | B | pezzi | 0 | — | — | 0 | 0 |
| Architettura | disciplina | D | edifici o fasi | 0 | — | — | 0 | 0 |
| Patrimonio immateriale | disciplina | E | pratiche o occorrenze | 0 | — | — | 0 | 0 |

## Livelli vuoti, e perche'

Un livello vuoto non e' un errore: dice che le fonti mancano, o che manca al
modello il dato che servirebbe. Si mostra come tale.

- **Pittura** (disciplina): Serve il tipo di oggetto come concetto AAT. Non si definisce con le materie: «vernice» raccoglie oggetti laccati, non dipinti.
- **Scultura** (disciplina): Serve il tipo di oggetto come concetto AAT. Non si definisce con le tecniche: «scultura» e' anche la tecnica con cui si decora un inrō di lacca.
- **Disegno e stampa** (disciplina): Serve il tipo di oggetto come concetto AAT. Non si definisce con le materie: «carta» raccoglie anche componenti e fodere di oggetti laccati.
- **Fotografia** (disciplina): Nessun pezzo nelle fonti aperte lette finora; serve anche una fonte, non solo il tipo di oggetto.
- **Architettura** (disciplina): Nessuna fonte di architettura letta finora. Candidate nello studio: Wikidata e ArCo.
- **Patrimonio immateriale** (disciplina): Il modello della forma E va costruito su casi veri e la licenza del dataset UNESCO DIVE va chiarita.

## Radici di ogni ambito

- **Ceramica**: ceramica (8010)
- **Lacca**: lacca (3207), lacca (rivestimento) (3204), lacca (resina) (1)
- **Metallo**: metallo (1109)
- **Legno**: legno (2013)
- **Tessili e fibre**: fibra naturale (276), seta (269), cotone (19)
- **Vetro**: vetro (54)
- **Pittura**: nessuna radice dichiarata (ambito previsto, non ancora definito).
- **Scultura**: nessuna radice dichiarata (ambito previsto, non ancora definito).
- **Disegno e stampa**: nessuna radice dichiarata (ambito previsto, non ancora definito).
- **Fotografia**: nessuna radice dichiarata (ambito previsto, non ancora definito).
- **Architettura**: nessuna radice dichiarata (ambito previsto, non ancora definito).
- **Patrimonio immateriale**: nessuna radice dichiarata (ambito previsto, non ancora definito).

## Le due larghezze

Gli ambiti si possono affiancare in due modi diversi, e oggi solo uno dei due ha dati. Per MATERIA (ceramica, lacca, metallo, legno, tessili) le radici sono nodi AAT che i pezzi dichiarano, e la profondita' e' la catena vera dell'albero: materiale -> ceramica -> porcellana. Per DISCIPLINA (pittura, scultura, fotografia, architettura) servirebbe il tipo di oggetto, che la base non classifica ancora con AAT: e' la priorita' 1 dello studio sugli ambiti. Le discipline restano quindi dichiarate e senza radici, e i loro livelli si mostrano vuoti con il motivo.

## Perche' la disciplina non si ricava dalla materia

Lo studio sugli ambiti (claude/studio_ambiti.md, §9) dava come esempio di profondita' «arti applicate -> ceramica -> porcellana». In AAT quella catena non esiste: risalendo P279 da «ceramica» si arriva a «materiale», non a «arti applicate», perche' un materiale non e' un caso particolare di una disciplina. Provato il 3 dicembre 2026 a definire comunque le discipline con le loro materie e tecniche, il risultato era falso: sotto «scultura» finivano 151 inrō di lacca, perche' la scultura vi e' la tecnica del decoro; sotto «vernice» pugnali, elmi e un'arma da fuoco; sotto «carta» cofanetti coreani in madreperla. Un livello falso e' peggio di un livello vuoto, perche' il vuoto si vede e l'errore no. La materia di un oggetto non dice la sua disciplina.

