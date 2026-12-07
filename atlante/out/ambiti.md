# Livelli degli ambiti

Generato da `src/ambiti.py` dalla configurazione `data/ambiti.json` e dai file che la
base pubblica per «Cerca un tema». I pezzi sono distinti: ognuno compare una volta.

| ambito | larghezza | forme | conta | pezzi | con data | con luogo | luoghi | radici |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Ceramica | materia | A | pezzi | 7982 | 7029 (88%) | 7739 (97%) | 90 | 1 |
| Lacca | materia | A | pezzi | 3208 | 3164 (99%) | 3196 (100%) | 91 | 3 |
| Metallo | materia | A | pezzi | 1109 | 1093 (99%) | 1108 (100%) | 58 | 1 |
| Legno | materia | A | pezzi | 2014 | 1909 (95%) | 1991 (99%) | 66 | 1 |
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

- **Pittura** (disciplina): Per riconoscere un dipinto serve il tipo d'oggetto, che la base non classifica ancora. Il materiale non basta: «vernice» indica anche oggetti laccati, non dipinti.
- **Scultura** (disciplina): Serve il tipo d'oggetto. La tecnica non basta: «scultura» è anche il modo in cui si decora un inrō di lacca.
- **Disegno e stampa** (disciplina): Serve il tipo d'oggetto. Il materiale non basta: «carta» indica anche parti e fodere di oggetti laccati.
- **Fotografia** (disciplina): Le fonti aperte lette finora non hanno fotografie come opere: serve una fonte, oltre al tipo d'oggetto.
- **Architettura** (disciplina): Nessuna fonte di architettura letta finora. Le candidate sono Wikidata e il catalogo italiano ArCo.
- **Patrimonio immateriale** (disciplina): Le pratiche viventi (feste, saperi, mestieri) hanno bisogno di un modello diverso da quello degli oggetti, da costruire su casi veri; e la licenza dei dati UNESCO va chiarita.

## Radici di ogni ambito

- **Ceramica**: ceramica (7982)
- **Lacca**: lacca (3208), lacca (rivestimento) (3205), lacca (resina) (1)
- **Metallo**: metallo (1109)
- **Legno**: legno (2014)
- **Tessili e fibre**: fibra naturale (276), seta (269), cotone (19)
- **Vetro**: vetro (54)
- **Pittura**: nessuna radice dichiarata (ambito previsto, non ancora definito).
- **Scultura**: nessuna radice dichiarata (ambito previsto, non ancora definito).
- **Disegno e stampa**: nessuna radice dichiarata (ambito previsto, non ancora definito).
- **Fotografia**: nessuna radice dichiarata (ambito previsto, non ancora definito).
- **Architettura**: nessuna radice dichiarata (ambito previsto, non ancora definito).
- **Patrimonio immateriale**: nessuna radice dichiarata (ambito previsto, non ancora definito).

## Le due larghezze

Gli ambiti si possono affiancare in due modi diversi, e oggi solo uno dei due ha dati. Per MATERIA (ceramica, lacca, metallo, legno, tessili) le radici sono nodi AAT che i pezzi dichiarano, e la profondità è la catena vera dell'albero: materiale -> ceramica -> porcellana. Per DISCIPLINA (pittura, scultura, fotografia, architettura) servirebbe il tipo di oggetto, che la base non classifica ancora con AAT: è la priorità 1 dello studio sugli ambiti. Le discipline restano quindi dichiarate e senza radici, e i loro livelli si mostrano vuoti con il motivo.

## Perche' la disciplina non si ricava dalla materia

Lo studio sugli ambiti (claude/studio_ambiti.md, §9) dava come esempio di profondità «arti applicate -> ceramica -> porcellana». In AAT quella catena non esiste: risalendo P279 da «ceramica» si arriva a «materiale», non a «arti applicate», perché un materiale non è un caso particolare di una disciplina. Provato il 3 dicembre 2026 a definire comunque le discipline con le loro materie e tecniche, il risultato era falso: sotto «scultura» finivano 151 inrō di lacca, perché la scultura vi è la tecnica del decoro; sotto «vernice» pugnali, elmi e un'arma da fuoco; sotto «carta» cofanetti coreani in madreperla. Un livello falso è peggio di un livello vuoto, perché il vuoto si vede e l'errore no. La materia di un oggetto non dice la sua disciplina.

