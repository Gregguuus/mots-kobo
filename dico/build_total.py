#!/usr/bin/env python3
"""Un SEUL dictionnaire StarDict « total » : espagnol→français (riche) + dictionnaire entièrement en espagnol.
Usage : python3 build_total.py [dossier_sortie]"""
import os, sys, re, html, datetime, shutil, pickle
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B                      # charge les sources et fournit build_es_fr / build_fr_es
from sdlib import write_stardict, read_stardict

NAME = 'es-total'
BOOK = 'Español → Français + Diccionario español (total)'
W = B.SP; OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(W, 'out')

def chip(t): return f'<div class="lg">{t}</div>'

def pivot_table():
    """anglais -> français, via les synsets du wordnet (pour les mots espagnols sans traduction française)."""
    syn = defaultdict(set)
    for line in open(os.path.join(W, 'src', 'omw', 'wns', 'eng', 'wn-data-eng.tab'), encoding='utf-8'):
        p = line.rstrip('\n').split('\t')
        if len(p) >= 3 and p[1] == 'lemma': syn[p[0]].add(p[2].replace('_', ' ').lower())
    en2fr = defaultdict(Counter)
    for sid, ens in syn.items():
        for f in B.D['omw_fr'].get(sid, ()):
            for e in ens: en2fr[e][f] += 1
    return en2fr

def pivot_row(en_line, en2fr):
    c = Counter()
    for g in re.split(r'\s*;\s*', en_line)[:3]:
        g = re.sub(r'^(to|a|an|the)\s+', '', g.strip().lower())
        if g and len(g.split()) <= 2 and re.fullmatch(r"[a-z' -]+", g):
            for f, n in en2fr.get(g, {}).items(): c[f] += n
    best = [f for f, _ in c.most_common(4)]
    return '<div class="tr"><i>via l’anglais</i> <small class="weak">' + ', '.join(B.esc(f) for f in best) + '</small></div>' if best else ''

_CJ = None
def _init():
    global _CJ
    import logging; logging.disable(logging.CRITICAL)
    from morph import Conj; _CJ = Conj('es')
def _work(v):
    from morph import conj_table
    return v, (conj_table(_CJ, v), _CJ.forms(v))

def meaning(v, lemma_html):
    """Sens du verbe : traductions françaises (sens verbaux seulement), sinon l'entrée du verbe si elle est courte."""
    c = B.es2fr.get(v)
    if c:
        vb = {p: x for p, x in c.items() if p == 'verbe'}
        t = B.render_translations(vb, B.gen_fr, 'fr', v) if vb else ''
        if t: return t
    if len(lemma_html) < 3000: return lemma_html
    m = re.match(r'(?:<div class="tr">.*?</div>)+', lemma_html)
    return m.group(0) if m else ''

def main():
    es_fr, syn_es = B.build_es_fr()
    info, ents, syn_ee = read_stardict(os.path.join(W, 'x', 'xxyzz-es-es'))
    es_es = {}
    for w, b in ents: es_es.setdefault(B.nfc(w), B.clean_html(b.decode('utf-8', 'replace')))
    print('Wikcionario es-es :', len(es_es), 'entrées,', sum(len(v) for v in syn_ee.values()), 'formes')

    en2fr = pivot_table(); n_piv = 0
    for w, h in list(es_fr.items()):
        if h.startswith('<div class="en">') and not es_es.get(w):
            r = pivot_row(re.sub(r'<[^>]+>', '', h).replace('EN', '', 1), en2fr)
            if r: es_fr[w] = r + h; n_piv += 1
    for w in es_es:
        if w not in es_fr: continue
        h = es_fr[w]
        if h.startswith('<div class="en">'):
            r = pivot_row(re.sub(r'<[^>]+>', '', h).replace('EN', '', 1), en2fr)
            if r: es_fr[w] = r + h; n_piv += 1
    print('mots complétés « via l’anglais » :', n_piv)

    entries = {}
    for w in set(es_fr) | set(es_es):
        parts = []
        if es_fr.get(w): parts.append(es_fr[w])
        if es_es.get(w): parts.append(('<div class="sep"></div>' if parts else '') + chip('Definición en español') + es_es[w])
        entries[w] = ''.join(parts)
    print('entrées totales', len(entries))

    # ---- tableaux de conjugaison complets + toutes les formes simples des verbes
    from morph import Conj
    cj = Conj('es'); inf = set(cj.cg.get_infinitives())
    vb = [w for w in entries if w in inf and ' ' not in w and re.search(r'verb', entries[w], re.I)]
    cache = os.path.join(W, 'conj_all.pkl')
    if os.path.exists(cache): res = pickle.load(open(cache, 'rb'))
    else:
        import multiprocessing as mp
        with mp.Pool(4, initializer=_init) as pool: res = dict(pool.imap_unordered(_work, vb, chunksize=50))
        pickle.dump(res, open(cache, 'wb'))
    n_t = n_f = 0; newsyn = defaultdict(set)
    for v in vb:
        t, forms = res.get(v, ('', {}))
        base = entries[v]
        if t:
            entries[v] += '<div class="sep"></div>' + chip('Conjugación') + t; n_t += 1
        for f, labs in forms.items():
            if f == v or f in entries: continue
            entries[f] = B.form_div([(v, labs)]) + meaning(v, base); n_f += 1; newsyn[f].add(v)
    print('tableaux de conjugaison', n_t, '| formes verbales ajoutées', n_f)

    syns = defaultdict(set)
    for k, v in syn_es.items(): syns[k].update(v)
    for k, v in syn_ee.items():
        k = B.nfc(k)
        for t in v:
            t = B.nfc(t)
            if t in entries and t != k: syns[k].add(t)
    for k, v in newsyn.items(): syns[k].update(v)
    syns = {k: sorted(v) for k, v in syns.items()}

    today = datetime.date.today().isoformat()
    desc = ("Un seul dictionnaire : espagnol → français (équivalents, Wiktionnaire, Apertium, wordnets) et dictionnaire entièrement en espagnol (Wikcionario), "
            "avec toutes les formes conjuguées, pluriels et pronoms collés. Voir LICENCES.md.")
    folder = os.path.join(OUT, NAME)
    n = write_stardict(folder, NAME, entries, syns, {'bookname': BOOK, 'author': 'Mots Kobo', 'description': desc, 'date': today})
    css = (open(os.path.join(W, 'x', 'xxyzz-es-fr', 'es-fr.css'), encoding='utf-8').read() + '\n' + B.CSS +
           '\n.lg{display:inline-block;margin:.5em 0 .2em;padding:0 .4em;border:1px solid #000;font-size:.72em;letter-spacing:.06em;text-transform:uppercase;font-family:sans-serif}\n.cm{margin:.7em 0 .15em;font-weight:bold;border-bottom:1px solid #000}.cm i{font-weight:normal;font-size:.85em}.ct{margin:.25em 0;font-size:.95em}.ct i{color:#444;font-size:.85em}.ct u{text-decoration:none;color:#555;font-size:.85em}\n')
    open(os.path.join(folder, NAME + '.css'), 'w', encoding='utf-8').write(css)
    lic = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'LICENCES.md')
    if os.path.exists(lic): shutil.copy(lic, os.path.join(folder, 'LICENCES.md'))
    print(NAME, 'mots / synonymes / octets', n)
main()
