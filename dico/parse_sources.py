"""Lit les sources brutes et produit data.pkl (structures Python)."""
import re, sys, os, gzip, json, pickle, html, unicodedata
import xml.etree.ElementTree as ET
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(__file__))
from sdlib import read_stardict

SP = os.environ.get("DICO_WORK", os.path.join(os.path.dirname(os.path.abspath(__file__)), "work"))
nfc = lambda s: unicodedata.normalize('NFC', s)

def strip_tags(s):
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    return re.sub(r'\s+', ' ', s).strip()

# ---------- Wiktionnaire (3 dictionnaires StarDict déjà construits) ----------
def load_sd(folder):
    info, ents, syn = read_stardict(folder)
    d = {}
    for w, b in ents:
        d.setdefault(nfc(w), b.decode('utf-8', 'replace'))
    s = {}
    for k, v in syn.items():
        s[nfc(k)] = [nfc(x) for x in v]
    return d, s

# ---------- Apertium ----------
POSMAP = {'n':'nom','vblex':'verbe','vbmod':'verbe','vaux':'verbe','vbser':'verbe','vbhaver':'verbe',
          'adj':'adjectif','adv':'adverbe','pr':'préposition','prn':'pronom','det':'déterminant',
          'cnjcoo':'conjonction','cnjsub':'conjonction','cnjadv':'conjonction','num':'numéral','ij':'interjection',
          'predet':'déterminant','np':'np'}
def apertium(path):
    out = []   # (fr, es, pos, genre_fr, genre_es, dir)
    tree = ET.parse(path)
    def side(el):
        txt = (el.text or '')
        tags = []
        for ch in el:
            if ch.tag == 'b': txt += ' '
            elif ch.tag == 's': tags.append(ch.get('n'))
            elif ch.tag == 'g':
                for c2 in ch:
                    if c2.tag == 'b': txt += ' '
                txt += ''.join((c.text or '') + (c.tail or '') for c in ch)
            txt += ch.tail or ''
        return nfc(txt.strip()), tags
    for e in tree.getroot().iter('e'):
        p = e.find('p')
        if p is None: continue
        l, r = p.find('l'), p.find('r')
        if l is None or r is None: continue
        lw, lt = side(l); rw, rt = side(r)
        if not lw or not rw or not lt: continue
        pos = POSMAP.get(lt[0], lt[0])
        if pos == 'np': continue
        gl = next((t for t in lt[1:] if t in ('m','f','mf','nt')), None)
        gr = next((t for t in rt[1:] if t in ('m','f','mf','nt')), None)
        out.append((lw, rw, pos, gl, gr, e.get('r') or ''))
    return out

# ---------- OMW ----------
def omw(path, lang):
    syn = defaultdict(set)     # synset -> {lemmes}
    with open(path, encoding='utf-8') as f:
        for line in f:
            if line.startswith('#') or not line.strip(): continue
            parts = line.rstrip('\n').split('\t')
            if len(parts) < 3 or not parts[1].endswith(':lemma'): continue
            syn[parts[0]].add(nfc(parts[2].replace('_', ' ')))
    return syn

# ---------- Vuizur (anglais) ----------
def vuizur(path):
    d = {}
    for line in open(path, encoding='utf-8'):
        w, _, h = line.rstrip('\n').partition('\t')
        if not h: continue
        d.setdefault(nfc(w), []).append(h)
    return d

if __name__ == '__main__':
    D = {}
    D['alexis'], D['alexis_syn'] = load_sd(SP + '/x/alexis/es-fr-wiktionnaire')
    D['xx_esfr'], D['xx_esfr_syn'] = load_sd(SP + '/x/xxyzz-es-fr')
    D['xx_fres'], D['xx_fres_syn'] = load_sd(SP + '/x/xxyzz-fr-es')
    D['apertium'] = apertium(SP + '/src/apertium/apertium-fra-spa.fra-spa.dix')
    D['omw_es'] = omw(SP + '/src/omw/wns/mcr/wn-data-spa.tab', 'spa')
    D['omw_fr'] = omw(SP + '/src/omw/wns/fra/wn-data-fra.tab', 'fra')
    D['omw_en'] = omw(SP + '/src/omw/wns/eng/wn-data-eng.tab', 'eng')
    D['vz_es'] = vuizur(SP + '/dl/Spanish-English.tsv')
    D['vz_fr'] = vuizur(SP + '/dl/French-English.tsv')
    for k, v in D.items(): print(k, len(v))
    pickle.dump(D, open(SP + '/data.pkl', 'wb'))
