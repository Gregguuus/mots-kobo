"""Contrôle de conformité StarDict (tri, décalages, synonymes, dictzip) — indépendant du code d'écriture."""
import sys, struct, zlib, os, io
def cmp_key(b):  # g_ascii_strcasecmp puis strcmp, comme stardict_strcmp
    return (bytes((c + 32) if 65 <= c <= 90 else c for c in b), b)
def validate(folder):
    base = [f for f in os.listdir(folder) if f.endswith('.ifo')][0][:-4]
    ifo = dict(l.split('=', 1) for l in open(f'{folder}/{base}.ifo', encoding='utf-8').read().splitlines()[1:] if '=' in l)
    idx = open(f'{folder}/{base}.idx', 'rb').read()
    assert len(idx) == int(ifo['idxfilesize']), 'idxfilesize'
    # --- dictzip
    raw = open(f'{folder}/{base}.dict.dz', 'rb').read()
    assert raw[:2] == b'\x1f\x8b' and raw[3] & 4, 'entête gzip + FEXTRA'
    xlen = struct.unpack('<H', raw[10:12])[0]; extra = raw[12:12+xlen]
    assert extra[:2] == b'RA'
    ver, chlen, chcnt = struct.unpack('<HHH', extra[4:10]); sizes = struct.unpack('<%dH' % chcnt, extra[10:10+2*chcnt])
    pos = 12 + xlen; chunks = []
    for sz in sizes: chunks.append(raw[pos:pos+sz]); pos += sz
    data = b''.join(zlib.decompressobj(-15).decompress(c) if False else b'' for c in [])  # (placeholder)
    # décompression par blocs indépendants (accès aléatoire) puis comparaison avec la décompression gzip complète
    import gzip
    full = gzip.open(f'{folder}/{base}.dict.dz', 'rb').read()
    rebuilt = b''.join(zlib.decompressobj(-15).decompress(c) for c in chunks)
    assert rebuilt == full, 'accès aléatoire dictzip incohérent'
    # --- idx
    words = []; i = 0; prev = None; n = len(idx)
    while i < n:
        j = idx.index(b'\0', i); w = idx[i:j]
        off, size = struct.unpack('>II', idx[j+1:j+9]); i = j + 9
        assert off + size <= len(full), 'décalage hors dict'
        if prev is not None: assert cmp_key(prev) <= cmp_key(w), f'idx non trié : {prev!r} > {w!r}'
        assert prev != w, f'doublon {w!r}'
        prev = w; words.append(w)
    assert len(words) == int(ifo['wordcount']), 'wordcount'
    # --- syn
    syn = open(f'{folder}/{base}.syn', 'rb').read(); i = 0; prev = None; cnt = 0
    while i < len(syn):
        j = syn.index(b'\0', i); w = syn[i:j]; k = struct.unpack('>I', syn[j+1:j+5])[0]; i = j + 5
        assert k < len(words), 'index syn invalide'
        if prev is not None: assert cmp_key(prev) <= cmp_key(w), f'syn non trié {prev!r} {w!r}'
        prev = w; cnt += 1
    assert cnt == int(ifo['synwordcount']), 'synwordcount'
    # --- recherche binaire à la sdcv de 2000 mots au hasard
    import random, bisect
    keys = [cmp_key(w) for w in words]
    for w in random.sample(words, 2000):
        k = bisect.bisect_left(keys, cmp_key(w)); assert words[k] == w
    print(f"OK {base}: {len(words)} mots, {cnt} synonymes, dict {len(full)/1e6:.1f} Mo (dictzip {len(raw)/1e6:.1f} Mo, {chcnt} blocs)")
for f in sys.argv[1:]: validate(f)
