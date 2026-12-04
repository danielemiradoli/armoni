"""La pubblicazione del sito (ramo `online`), solo quando Daniele dice «pubblica».

Il sito è la cartella `atlante/web` del ramo main, più i file di «Cerca un tema» costruiti con le collezioni
intere (Met e Cleveland). Quei file pesano decine di MB e non entrano nel ramo main: si costruiscono qui, in una
cartella temporanea, e vanno solo sul ramo `online`.

Passi:
1. il ramo main è pulito e aggiornato, e i test delle due parti passano;
2. la base si costruisce con i fili e le collezioni intere; l'indice di «Cerca un tema» si scrive nella cartella
   temporanea (variabile ARMONI_DOMANDA);
3. si prende il ramo `online` com'è sul repository, si sostituisce il suo contenuto con `atlante/web` di main e
   con i file di «Cerca un tema» appena costruiti;
4. un commit sopra il ramo `online` e un push senza forzare: la storia del sito resta intera.
Alla fine la base locale torna quella dei soli fili, come la vuole il ramo main.

Uso: python3 -m armoni.pubblica            (costruisce e mostra che cosa cambierebbe, senza pubblicare)
     python3 -m armoni.pubblica --pubblica (pubblica)
"""
import sqlite3
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

from . import RADICE

AUTORE = ['-c', 'user.name=Daniele Miradoli', '-c', 'user.email=danielemiradoli@users.noreply.github.com']
TEST = ['python3', '-m', 'pytest', '-q', 'atlante/tests', 'tests/test_nucleo.py', 'tests/test_modello.py',
        'tests/test_vocabolari.py', 'tests/test_luoghi.py', 'tests/test_materiali.py', 'tests/test_indice.py']
GENERATI = ('catalogo.json', 'etichette.json', 'temi', 'elenchi', 'pezzi')  # i file di «Cerca un tema» costruiti qui


def esegui(*cmd, cwd=RADICE, env=None, cattura=False):
    print('$', ' '.join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=cattura)
    if r.returncode:
        sys.exit(f'fermo: il comando non è riuscito ({r.returncode})' + (f'\n{r.stdout}\n{r.stderr}' if cattura else ''))
    return r.stdout if cattura else None


def main(pubblica=False):
    if esegui('git', 'status', '--porcelain', '--untracked-files=no', cattura=True).strip():
        sys.exit('fermo: il ramo main ha modifiche non salvate in un commit')
    esegui('git', 'pull', '-q', '--rebase')
    esegui(*TEST)
    tmp = Path(tempfile.mkdtemp(prefix='armoni_pubblica_'))
    try:
        esegui('python3', '-m', 'armoni.asserzioni', 'blu', 'lacca', 'collezioni', cattura=True)
        esegui('python3', '-m', 'armoni.indice', env={**os.environ, 'ARMONI_DOMANDA': str(tmp / 'domanda')})
        # gli Ambiti e gli universi del globo si contano sugli stessi file, con le collezioni intere
        amb = {**os.environ, 'ARMONI_DOMANDA': str(tmp / 'domanda'), 'ARMONI_AMBITI': str(tmp / 'ambiti.json'),
               'ARMONI_UNIVERSI': str(tmp / 'universi.json')}
        esegui('python3', 'atlante/src/ambiti.py', env=amb)
        esegui('python3', 'atlante/src/universi.py', env=amb)
        esegui('git', 'fetch', '-q', 'origin', 'online')
        sito = tmp / 'sito'
        esegui('git', 'worktree', 'add', '-q', '--detach', str(sito), 'origin/online')
        for x in sito.iterdir():  # il contenuto del sito si sostituisce per intero; la storia del ramo resta
            if x.name != '.git':
                shutil.rmtree(x) if x.is_dir() else x.unlink()
        shutil.copytree(RADICE / 'atlante/web', sito, dirs_exist_ok=True)
        for g in GENERATI:
            p = sito / 'domanda' / g
            shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)
            q = tmp / 'domanda' / g
            shutil.copytree(q, p) if q.is_dir() else shutil.copy(q, p)
        # le miniature dei pezzi dei fili: scaricate e ridotte qui, mai nel ramo main (armoni/immagini.py)
        from . import immagini as I
        I.pubblica_miniature(sqlite3.connect(RADICE / 'out/armoni.sqlite'), sito / 'immagini')
        shutil.copy(tmp / 'ambiti.json', sito / 'ambiti.json')
        shutil.copy(tmp / 'universi.json', sito / 'lib' / 'universi.json')
        esegui('git', 'add', '-A', '.', cwd=sito)
        print(esegui('git', 'diff', '--cached', '--shortstat', cwd=sito, cattura=True))
        principale = esegui('git', 'rev-parse', '--short', 'HEAD', cattura=True).strip()
        if pubblica:
            esegui('git', *AUTORE, 'commit', '-q', '-m', f'Pubblicazione dal ramo main {principale}, con le collezioni intere '
                   'in «Cerca un tema»', cwd=sito)
            esegui('git', 'push', 'origin', 'HEAD:online', cwd=sito)  # senza forzare: se il ramo è cambiato, si ferma
            print('pubblicato: https://danielemiradoli.github.io/armoni/')
        else:
            print('prova: niente è stato pubblicato (per pubblicare: --pubblica)')
    finally:
        subprocess.run(['git', 'worktree', 'remove', '--force', str(tmp / 'sito')], cwd=RADICE, capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
        # la base locale torna quella dei soli fili; il riepilogo nel repository non cambia
        esegui('python3', '-m', 'armoni.asserzioni', 'blu', 'lacca', cattura=True)
        esegui('git', 'checkout', '--', 'out/asserzioni.md')


if __name__ == '__main__':
    main('--pubblica' in sys.argv)
