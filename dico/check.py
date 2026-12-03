import sys, os, re, html, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdlib import read_stardict
from wordfreq import top_n_list
def load(folder):
    info, ents, syn = read_stardict(folder)
    d = {}
    for w, b in ents: d.setdefault(w, b.decode())
    return info, d, syn
def find(d, syn, w):
    res = []
    for cand in (w, w.lower(), w.capitalize()):
        if cand in d: res.append(cand); break
    for cand in (w, w.lower()):
        for t in syn.get(cand, []):
            if t not in res: res.append(t)
    return res
def txt(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()
if __name__ == '__main__':
    base = sys.argv[1]
    for name, lang, samples in [('es-fr-riche', 'es', sys.argv[2].split(',')), ('fr-es-riche', 'fr', sys.argv[3].split(','))]:
        info, d, syn = load(f"{base}/{name}")
        words = [w for w in top_n_list(lang, 30000) if w.isalpha()]
        miss = [w for w in words if not find(d, syn, w)]
        print(f"== {name}: {len(d)} entrées, couverture des 30 000 mots les plus fréquents : {100*(1-len(miss)/len(words)):.1f} % ; manquants ex. {miss[:25]}")
        for w in samples:
            r = find(d, syn, w)
            print(f"\n-- {w} -> {r}")
            for t in r[:2]: print("   ", t, ":", txt(d[t])[:420])
