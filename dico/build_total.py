#!/usr/bin/env python3
"""Un SEUL dictionnaire StarDict « total » : espagnol→français + définitions en espagnol + français→espagnol.
Usage : python3 build_total.py [dossier_sortie]"""
import os, sys, re, html, datetime, shutil
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B                      # charge les sources et fournit build_es_fr / build_fr_es
from sdlib import write_stardict, read_stardict

NAME = 'es-total'
BOOK = 'Español ⇄ Français (total)'
W = B.SP; OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(W, 'out')

def chip(t): return f'<div class="lg">{t}</div>'

def main():
    es_fr, syn_es = B.build_es_fr()
    fr_es, syn_fr = B.build_fr_es()
    info, ents, syn_ee = read_stardict(os.path.join(W, 'x', 'xxyzz-es-es'))
    es_es = {}
    for w, b in ents: es_es.setdefault(B.nfc(w), B.clean_html(b.decode('utf-8', 'replace')))
    print('Wikcionario es-es :', len(es_es), 'entrées,', sum(len(v) for v in syn_ee.values()), 'formes')

    entries = {}
    both = 0
    for w in set(es_fr) | set(es_es) | set(fr_es):
        parts = []
        spanish = bool(es_fr.get(w) or es_es.get(w))
        french = bool(fr_es.get(w))
        if es_fr.get(w):
            parts.append((chip('Español → Français') if french else '') + es_fr[w])
        if es_es.get(w):
            parts.append('<div class="sep"></div>' + chip('Definición en español') + es_es[w])
        if french:
            parts.append(('<div class="sep"></div>' + chip('Français → Español') if spanish else '') + fr_es[w])
        if spanish and french: both += 1
        entries[w] = ''.join(parts)
    print('entrées totales', len(entries), '| mots présents dans les deux langues', both)

    syns = defaultdict(set)
    for src in (syn_es, syn_fr):
        for k, v in src.items(): syns[k].update(v)
    for k, v in syn_ee.items():
        k = B.nfc(k)
        for t in v:
            t = B.nfc(t)
            if t in entries and t != k: syns[k].add(t)
    syns = {k: sorted(v) for k, v in syns.items()}

    today = datetime.date.today().isoformat()
    desc = ("Un seul dictionnaire : espagnol → français (équivalents, Wiktionnaire), définitions en espagnol (Wikcionario), français → espagnol, "
            "avec toutes les formes conjuguées, pluriels et pronoms collés. Voir LICENCES.md.")
    folder = os.path.join(OUT, NAME)
    n = write_stardict(folder, NAME, entries, syns, {'bookname': BOOK, 'author': 'Mots Kobo', 'description': desc, 'date': today})
    css = (open(os.path.join(W, 'x', 'xxyzz-es-fr', 'es-fr.css'), encoding='utf-8').read() + '\n' + B.CSS +
           '\n.lg{display:inline-block;margin:.5em 0 .2em;padding:0 .4em;border:1px solid #000;font-size:.72em;letter-spacing:.06em;text-transform:uppercase;font-family:sans-serif}\n')
    open(os.path.join(folder, NAME + '.css'), 'w', encoding='utf-8').write(css)
    lic = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'LICENCES.md')
    if os.path.exists(lic): shutil.copy(lic, os.path.join(folder, 'LICENCES.md'))
    print(NAME, 'mots / synonymes / octets', n)
main()
