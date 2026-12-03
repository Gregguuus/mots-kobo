"""Lecture / écriture StarDict minimale (format .ifo/.idx/.dict[.dz]/.syn)."""
import gzip, struct, os, io

def read_stardict(folder, base=None):
    names = os.listdir(folder)
    ifo = [n for n in names if n.endswith('.ifo')][0]
    base = ifo[:-4]
    info = {}
    for line in open(os.path.join(folder, ifo), encoding='utf-8').read().splitlines()[1:]:
        if '=' in line:
            k, v = line.split('=', 1); info[k] = v
    dpath = os.path.join(folder, base + '.dict.dz')
    if os.path.exists(dpath):
        dict_data = gzip.open(dpath, 'rb').read()
    else:
        dict_data = open(os.path.join(folder, base + '.dict'), 'rb').read()
    idx = open(os.path.join(folder, base + '.idx'), 'rb').read()
    bits = int(info.get('idxoffsetbits', 32)) // 8
    fmt = '>I' if bits == 4 else '>Q'
    entries = []   # (word, bytes)
    i = 0; n = len(idx)
    while i < n:
        j = idx.index(b'\0', i)
        w = idx[i:j].decode('utf-8')
        off = struct.unpack(fmt, idx[j+1:j+1+bits])[0]
        size = struct.unpack('>I', idx[j+1+bits:j+5+bits])[0]
        entries.append((w, dict_data[off:off+size]))
        i = j + 5 + bits
    syn = {}
    spath = os.path.join(folder, base + '.syn')
    if os.path.exists(spath):
        s = open(spath, 'rb').read(); i = 0
        while i < len(s):
            j = s.index(b'\0', i)
            w = s[i:j].decode('utf-8')
            k = struct.unpack('>I', s[j+1:j+5])[0]
            syn.setdefault(w, []).append(entries[k][0])   # synonyme -> mot principal
            i = j + 5
    return info, entries, syn


# ----------------------------- écriture -----------------------------
import zlib, time

def sd_key(w):
    b = w.encode('utf-8')
    return (b.translate(_LOWER), b)
_LOWER = bytes((c + 32) if 65 <= c <= 90 else c for c in range(256))

def dictzip_write(data, path, chunk=58315):
    """Écrit un .dict.dz (gzip + table d'accès aléatoire « RA »), lisible par sdcv/KOReader."""
    chunks = [data[i:i+chunk] for i in range(0, len(data), chunk)] or [b'']
    comp = []
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    for i, c in enumerate(chunks):
        out = co.compress(c)
        out += co.flush(zlib.Z_FINISH if i == len(chunks) - 1 else zlib.Z_FULL_FLUSH)
        comp.append(out)
    n = len(chunks)
    ra = struct.pack('<HHH', 1, chunk, n) + b''.join(struct.pack('<H', len(c)) for c in comp)
    extra = b'RA' + struct.pack('<H', len(ra)) + ra
    hdr = b'\x1f\x8b\x08\x04' + struct.pack('<I', 0) + b'\x02\x03' + struct.pack('<H', len(extra)) + extra
    with open(path, 'wb') as f:
        f.write(hdr)
        for c in comp: f.write(c)
        f.write(struct.pack('<II', zlib.crc32(data) & 0xffffffff, len(data) & 0xffffffff))

def write_stardict(outdir, name, entries, syns, info, compress=True):
    """entries: dict mot -> html (str). syns: dict synonyme -> [mots principaux]. Écrit un StarDict trié."""
    os.makedirs(outdir, exist_ok=True)
    words = sorted(entries, key=sd_key)
    index = {w: i for i, w in enumerate(words)}
    dict_buf = io.BytesIO(); idx_buf = io.BytesIO()
    for w in words:
        b = entries[w].encode('utf-8')
        off = dict_buf.tell(); dict_buf.write(b)
        idx_buf.write(w.encode('utf-8') + b'\0' + struct.pack('>II', off, len(b)))
    syn_items = []
    for s, targets in syns.items():
        for t in targets:
            if t in index and s != t:
                syn_items.append((s, index[t]))
    syn_items = sorted(set(syn_items), key=lambda x: (sd_key(x[0]), x[1]))
    syn_buf = io.BytesIO()
    for s, i in syn_items:
        syn_buf.write(s.encode('utf-8') + b'\0' + struct.pack('>I', i))
    data = dict_buf.getvalue()
    if compress: dictzip_write(data, os.path.join(outdir, name + '.dict.dz'))
    else: open(os.path.join(outdir, name + '.dict'), 'wb').write(data)
    open(os.path.join(outdir, name + '.idx'), 'wb').write(idx_buf.getvalue())
    open(os.path.join(outdir, name + '.syn'), 'wb').write(syn_buf.getvalue())
    lines = ["StarDict's dict ifo file", "version=3.0.0", f"bookname={info['bookname']}",
             f"wordcount={len(words)}", f"synwordcount={len(syn_items)}", f"idxfilesize={idx_buf.tell()}",
             "idxoffsetbits=32", "sametypesequence=h"]
    for k in ('author', 'website', 'description', 'date'):
        if info.get(k): lines.append(f"{k}={info[k]}")
    open(os.path.join(outdir, name + '.ifo'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    return len(words), len(syn_items), len(data)

def lookup(folder, word):
    """Recherche façon sdcv : binaire sur .idx puis .syn. Retourne la liste des (mot, html)."""
    info, ents, syn = read_stardict(folder)
    return info, ents, syn
