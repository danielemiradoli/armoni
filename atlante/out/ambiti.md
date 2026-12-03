# Livelli degli ambiti

Generato da `src/ambiti.py` dalla configurazione `data/ambiti.json` e dai file che la
base pubblica per «Cerca un tema». I pezzi sono distinti: ognuno compare una volta.

| ambito | larghezza | forme | conta | pezzi | con data | con luogo | luoghi | radici |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Ceramica | materia | A | pezzi | 7941 | 7005 (88%) | 7695 (97%) | 89 | 1 |
| Lacca | materia | A | pezzi | 3198 | 3160 (99%) | 3186 (100%) | 91 | 3 |
| Metallo | materia | A | pezzi | 1108 | 1094 (99%) | 1107 (100%) | 58 | 1 |
| Legno | materia | A | pezzi | 2011 | 1909 (95%) | 1988 (99%) | 66 | 1 |
| Tessili e fibre | materia | A | pezzi | 276 | 275 (100%) | 276 (100%) | 22 | 3 |
| Vetro | materia | A | pezzi | 54 | 54 (100%) | 53 (98%) | 25 | 1 |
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

- **Ceramica**: ceramica (7941)
- **Lacca**: lacca (3198), lacca (rivestimento) (3195), lacca (resina) (1)
- **Metallo**: metallo (1108)
- **Legno**: legno (2011)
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

