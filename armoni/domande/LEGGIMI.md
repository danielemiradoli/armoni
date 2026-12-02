# Tipi di domanda

Ogni file `.toml` è un tipo di domanda del costruttore: non si tocca il codice per aggiungerne uno.

- `frase`: la domanda come la legge l'utente; `{id}` è una casella; fra `[ ]` le parti facoltative, che spariscono se
  la casella resta vuota.
- `caselle`: che cosa si chiede all'utente. `concetti` dice quali concetti della base la casella accetta (`materiale`,
  `tecnica`, `luogo`, `periodo`); `relazione` a quale relazione del modello (`armoni/modello.py`) corrisponde;
  `tipo = "anno"` per gli anni.
- `risposta`: la forma della risposta, una di quelle che la pagina sa disegnare (`serie_temporale`, `custodi`,
  `per_fonte`, `silenzi`).
- `orienta`: un testo breve che dice all'utente che cosa ottiene. Non propone tesi: aiuta a capire.
