#!/usr/bin/env python3
"""Convertit un dictionnaire StarDict (es-total / en-total) en paquet pour l'application web hors ligne (iPhone).
Usage : python3 pack_web.py <dossier_stardict> <dossier_sortie> [nom_affiché]
Sortie : <nom>.meta.json  <nom>.etab (table des entrées, gzip)  <nom>.index (fragments de recherche gzip)  <nom>.blocks (entrées gzip par blocs)
Format lu par dico-app/app.js ; la normalisation des clés doit rester identique à norm() dans app.js."""
import os, sys, json, gzip, struct, unicodedata, re
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdlib import read_stardict

BLOCK = 48 * 1024

def norm(s):
    s = unicodedata.normalize('NFD', s.replace('’', "'")).lower()
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return ''.join(c for c in s if c.isalpha() or c.isdigit() or c in " '-")

def shard_of(k):
    return (k + '  ')[:2] if k else '_'

def main(src, out, book=None):
    name = os.path.basename(os.path.normpath(src))
    info, entries, syn = read_stardict(src)
    os.makedirs(out, exist_ok=True)
    # --- blocs d'entrées : jamais d'entrée coupée entre deux blocs
    blocks = []; cur = bytearray(); etab = []
    heads = []
    def flush():
        nonlocal cur
        if cur: blocks.append(gzip.compress(bytes(cur), 9, mtime=0)); cur = bytearray()
    seen = {}
    for w, b in entries:
        if w in seen: continue
        if cur and len(cur) + len(b) > BLOCK: flush()
        seen[w] = len(etab)
        etab.append((len(blocks), len(cur), len(b))); heads.append(w)
        cur += b
    flush()
    offs = [0]
    for b in blocks: offs.append(offs[-1] + len(b))
    open(os.path.join(out, name + '.blocks'), 'wb').write(b''.join(blocks))
    raw = b''.join(struct.pack('<III', *t) for t in etab)
    open(os.path.join(out, name + '.etab'), 'wb').write(gzip.compress(raw, 9, mtime=0))
    # --- index : clé -> entrées
    recs = defaultdict(lambda: defaultdict(list))        # shard -> raw key -> [(id, head|'')]
    for w, i in seen.items():
        k = norm(w)
        if k: recs[shard_of(k)][w].append([i])
    for form, targets in syn.items():
        ids = [(seen[t], t) for t in targets if t in seen]
        k = norm(form)
        if not ids or not k: continue
        for i, t in ids: recs[shard_of(k)][form].append([i, t] if t != form else [i])
    sdir = {}; buf = bytearray()
    for sh in sorted(recs):
        items = sorted(recs[sh].items(), key=lambda kv: (norm(kv[0]), kv[0]))
        # dédoublonnage des cibles
        rows = []
        for key, tg in items:
            d = {};
            for t in tg: d.setdefault(t[0], t)
            rows.append([key] + list(d.values()))
        z = gzip.compress(json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode('utf-8'), 9, mtime=0)
        sdir[sh] = [len(buf), len(z)]; buf += z
    open(os.path.join(out, name + '.index'), 'wb').write(bytes(buf))
    css = open(os.path.join(src, name + '.css'), encoding='utf-8').read() if os.path.exists(os.path.join(src, name + '.css')) else ''
    sizes = {e: os.path.getsize(os.path.join(out, name + '.' + e)) for e in ('blocks', 'etab', 'index')}
    meta = {'sizes': sizes, 'name': name, 'book': book or info.get('bookname', name), 'count': len(etab), 'blockOffsets': offs, 'shards': sdir, 'css': css, 'version': info.get('date', '')}
    open(os.path.join(out, name + '.meta.json'), 'w', encoding='utf-8').write(json.dumps(meta, ensure_ascii=False, separators=(',', ':')))
    for ext in ('blocks', 'etab', 'index', 'meta.json'):
        print(name + '.' + ext, os.path.getsize(os.path.join(out, name + '.' + ext)) // 1024, 'Ko')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
