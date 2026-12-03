#!/usr/bin/env python3
"""Télécharge les sources libres dans $DICO_WORK (par défaut dico/work). Idempotent : ne retélécharge pas ce qui existe.
Dépendances : Python 3, git, pip install -r requirements.txt"""
import os, subprocess, sys, tarfile, urllib.request, shutil
import zstandard

WORK = os.environ.get('DICO_WORK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work'))
DL, X, SRC = (os.path.join(WORK, d) for d in ('dl', 'x', 'src'))
for d in (DL, X, SRC): os.makedirs(d, exist_ok=True)

def get(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0: return
    print('télécharge', url); urllib.request.urlretrieve(url, dest)

def untar(path, dest, zst=False):
    if os.path.isdir(dest) and os.listdir(dest): return
    os.makedirs(dest, exist_ok=True)
    with open(path, 'rb') as f:
        stream = zstandard.ZstdDecompressor().stream_reader(f) if zst else f
        with tarfile.open(fileobj=stream, mode='r|' if zst else 'r:gz') as t: t.extractall(dest)

def clone(url, dest):
    if os.path.isdir(dest): return
    print('clone', url)
    subprocess.run(['git', 'clone', '--depth', '1', '-q', url, dest], check=True, env=dict(os.environ, GIT_LFS_SKIP_SMUDGE='1'))

# Wiktionnaire (fr.wiktionary, section espagnol) — alexis-morain, MIT / CC BY-SA 4.0
get('https://github.com/alexis-morain/koreader-spanish-french-dictionary/releases/latest/download/es-fr-wiktionnaire.tar.gz', f'{DL}/alexis-es-fr.tar.gz')
untar(f'{DL}/alexis-es-fr.tar.gz', f'{X}/alexis')
# Wiktionnaire / Wikcionario — xxyzz/wiktionary_stardict, GPLv3+ et CC BY-SA 4.0
get('https://github.com/xxyzz/wiktionary_stardict/releases/latest/download/es-fr.tar.zst', f'{DL}/xxyzz-es-fr.tar.zst')
untar(f'{DL}/xxyzz-es-fr.tar.zst', f'{X}/xxyzz-es-fr', zst=True)
get('https://github.com/xxyzz/wiktionary_stardict/releases/latest/download/fr-es.tar.zst', f'{DL}/xxyzz-fr-es.tar.zst')
untar(f'{DL}/xxyzz-fr-es.tar.zst', f'{X}/xxyzz-fr-es', zst=True)
get('https://github.com/xxyzz/wiktionary_stardict/releases/latest/download/es-es.tar.zst', f'{DL}/xxyzz-es-es.tar.zst')
untar(f'{DL}/xxyzz-es-es.tar.zst', f'{X}/xxyzz-es-es', zst=True)
# Apertium fr-es (GPL) et Open Multilingual Wordnet (WOLF, MCR)
clone('https://github.com/apertium/apertium-fr-es', f'{SRC}/apertium')
clone('https://github.com/omwn/omw-data', f'{SRC}/omw')
# Wiktionnaire anglais (glose en anglais) — Vuizur/Wiktionary-Dictionaries
for n in ('Spanish-English', 'French-English'):
    get(f'https://raw.githubusercontent.com/Vuizur/Wiktionary-Dictionaries/master/{n}%20Wiktionary%20dictionary.tsv', f'{DL}/{n}.tsv')
print('Sources prêtes dans', WORK)
