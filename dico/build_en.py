#!/usr/bin/env python3
"""Un SEUL dictionnaire StarDict « total » pour l'anglais : anglais→français (riche) + dictionnaire entièrement en anglais,
avec formes conjuguées/fléchies (sens du verbe affiché) et tableau de conjugaison complet.
Usage : DICO_WORK=… python3 build_en.py [dossier_sortie]    (sources dans $DICO_WORK/en/x/{en-fr,en-en}, cf. fetch_en.py)"""
import os, sys, re, pickle, datetime, shutil, html, unicodedata, logging
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdlib import read_stardict, write_stardict
from wordfreq import zipf_frequency
from lemminflect import getAllInflections

logging.disable(logging.CRITICAL)
W = os.environ.get('DICO_WORK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work'))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(W, 'out')
NAME = 'en-total'
BOOK = 'English → Français + English dictionary (total)'
nfc = lambda s: unicodedata.normalize('NFC', s)
esc = lambda s: html.escape(s, quote=False)
zipf = lambda w: zipf_frequency(w, 'en')

def clean_html(h):
    h = re.sub(r'<style.*?</style>', '', h, flags=re.S)
    h = re.sub(r'<(svg|math|mjx[^>]*)\b.*?</\1>', '', h, flags=re.S)
    h = re.sub(r'<img[^>]*>', '', h)
    h = re.sub(r'<(/?)(table|tbody|thead|tr|td|th|path|g)\b[^>]*>', '', h)
    return h

def sections(h):
    """(préfixe <section…>, [sections commençant par <h4>…]) ; le </section> final est retiré."""
    parts = re.split(r'(?=<h4[ >])', h)
    pre = parts[0] if parts and not parts[0].startswith('<h4') else ''
    secs = [p for p in parts if p.startswith('<h4')]
    if secs: secs[-1] = re.sub(r'</section>\s*$', '', secs[-1])
    return pre, secs

def title(sec): return re.sub(r'<[^>]+>', '', re.match(r'<h4[^>]*>(.*?)</h4>', sec, re.S).group(1)).strip()

CAP = 7000
def slim_en(h):
    """Entrée anglaise allégée : sans étymologie ni formes alternatives, plafonnée."""
    pre, secs = sections(clean_html(h))
    if not secs: return h if len(h) < CAP else ''
    keep = [s for s in secs if not re.match(r'(Etymology|Alternative forms|Further reading|References|Anagrams|Pronunciation)', title(s))]
    out = []; n = 0
    for s in keep:
        if out and n + len(s) > CAP: break
        out.append(s); n += len(s)
    return pre + ''.join(out) + ('</section>' if pre else '')

# ------------------------------------------------------------------ pivot OMW : anglais -> français
def pivot_table():
    D = pickle.load(open(os.path.join(W, 'data.pkl'), 'rb'))
    syn = defaultdict(set)
    for line in open(os.path.join(W, 'src', 'omw', 'wns', 'eng', 'wn-data-eng.tab'), encoding='utf-8'):
        p = line.rstrip('\n').split('\t')
        if len(p) >= 3 and p[1] == 'lemma': syn[p[0]].add(p[2].replace('_', ' ').lower())
    en2fr = defaultdict(Counter)
    for sid, ens in syn.items():
        for f in D['omw_fr'].get(sid, ()):
            for e in ens: en2fr[e][f] += 1
    return en2fr

# ------------------------------------------------------------------ verbes : formes et tableau
LAB = {'VBZ': 'présent, 3e pers. du sing.', 'VBD': 'prétérit', 'VBN': 'participe passé', 'VBG': 'participe présent (-ing)'}
def verb_forms(v):
    try: d = getAllInflections(v, upos='VERB')
    except Exception: return {}
    if not all(k in d for k in ('VBZ', 'VBD', 'VBG')): return {}
    d = dict(d)
    d.setdefault('VBN', d['VBD'])
    out = {}
    for tag in LAB:
        for f in d[tag]: out.setdefault(f, set()).add(LAB[tag])
    out['_'] = {'z': d['VBZ'][0], 'd': d['VBD'][0], 'n': d['VBN'][0], 'g': d['VBG'][0]}
    return out

def conj_table(v, f):
    z, d, n, g = f['z'], f['d'], f['n'], f['g']
    be = (v == 'be')
    P = ['I', 'you', 'he/she/it', 'we', 'they']
    def pres(p): return {'I': 'am', 'he/she/it': 'is'}.get(p, 'are') if be else (z if p == 'he/she/it' else v)
    def past(p): return ('was' if p in ('I', 'he/she/it') else 'were') if be else d
    def aux(p): return {'I': 'am', 'he/she/it': 'is'}.get(p, 'are')
    def wa(p): return 'was' if p in ('I', 'he/she/it') else 'were'
    def hv(p): return 'has' if p == 'he/she/it' else 'have'
    def line(fn): return ' · '.join(f'<u>{p}</u> {esc(fn(p))}' for p in P)
    rows = [
        ('Formes de base', 'formes', ' · '.join(f'<b>{a}</b> {esc(b)}' for a, b in
            (('Infinitive', v), ('3rd sg.', z), ('Past', d), ('Past participle', n), ('-ing', g)))),
        ('Simple present', 'présent', line(pres)),
        ('Present continuous', 'présent continu', line(lambda p: f'{aux(p)} {g}')),
        ('Simple past', 'prétérit', line(past)),
        ('Past continuous', 'prétérit continu', line(lambda p: f'{wa(p)} {g}')),
        ('Present perfect', 'passé composé', line(lambda p: f'{hv(p)} {n}')),
        ('Past perfect', 'plus-que-parfait', line(lambda p: f'had {n}')),
        ('Future', 'futur', line(lambda p: f'will {v}')),
        ('Future perfect', 'futur antérieur', line(lambda p: f'will have {n}')),
        ('Conditional', 'conditionnel présent', line(lambda p: f'would {v}')),
        ('Past conditional', 'conditionnel passé', line(lambda p: f'would have {n}')),
        ('Imperative', 'impératif', f'{esc(v)} · let’s {esc(v)} · don’t {esc(v)}'),
    ]
    return '<div class="cm">Conjugation <i>Conjugaison</i></div>' + ''.join(
        f'<div class="ct"><b>{a}</b> <i>{b}</i><br>{c}</div>' for a, b, c in rows)

PARTS = {'up','down','out','off','on','in','over','away','back','through','along','around','about','apart','aside','forward','together','by','with','for','at','into','onto','across','ahead','behind','after','against','from','to','of','round','under','past','up to','out of'}
def is_phrasal(w):
    t = w.split()
    return (2 <= len(t) <= 3 and w == w.lower() and t[0].isalpha() and (t[-1] in PARTS) and all(x.isalpha() for x in t))

def first_items(h, n=2):
    out = []
    for li in re.findall(r'<li[^>]*>(.*?)</li>', h, re.S):
        t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.split(r'<(?:ul|dl|ol)', li)[0])).strip(' .;')
        t = re.sub(r'\s+([.,;:!?])', r'\1', t)
        if len(t) >= 3 and not t.lower().startswith(('synonym', 'ipa', 'compare')): out.append(t[:150])
        if len(out) >= n: break
    return out

def main():
    X = os.path.join(W, 'en', 'x')
    info, ents, syn_fr = read_stardict(os.path.join(X, 'en-fr'))
    def pick(ents):
        """Mots présents plusieurs fois dans la source : on fusionne les copies, sauf celles dont l'étymologie « Composé de X et de Y » ne correspond pas au mot."""
        multi = defaultdict(list)
        for w, b in ents: multi[nfc(w)].append(b.decode('utf-8', 'replace'))
        out = {}
        for w, L in multi.items():
            toks = set(w.lower().split())
            good = []
            for h in L:
                m = re.search(r'Composé de\s+([\w-]+)\s+et de\s+([\w-]+)', re.sub(r'<[^>]+>', '', h))
                if ' ' in w and m and not ({m.group(1).lower(), m.group(2).lower()} & toks): continue
                good.append(h)
            out[w] = '<div class="sep"></div>'.join(good or L[:1])
        return out
    en_fr = {w: clean_html(h) for w, h in pick(ents).items()}
    info, ents, syn_en = read_stardict(os.path.join(X, 'en-en'))
    en_en_raw = pick(ents)
    print('Wiktionnaire en-fr', len(en_fr), '| Wiktionary en-en', len(en_en_raw))
    en2fr = pivot_table()

    # --- quels mots anglais garder (utiles), sinon le dictionnaire dépasse 100 Mo
    def useful(w): return w in en_fr or (' ' not in w and zipf(w) >= 1.7) or (' ' in w and zipf(w.replace(' ', '')) >= 0 and zipf(w.split()[0]) >= 3.5 and w in en2fr)
    en_en = {}
    for w, h in en_en_raw.items():
        if w in en_fr or (w == w.lower() and useful(w)):
            s = slim_en(h)
            if s: en_en[w] = s
    print('entrées anglaises retenues', len(en_en))

    def pivot_row(w):
        c = en2fr.get(w)
        if not c: return ''
        best = [f for f, _ in c.most_common(5)]
        return '<div class="tr"><i>≈</i> <small class="weak">' + ', '.join(esc(f) for f in best) + '</small></div>'

    def meaning(lem, verb):
        h = en_fr.get(lem)
        if h:
            pre, secs = sections(h)
            pick = [s for s in secs if title(s).startswith('Verbe')] if verb else []
            pick = pick or secs[:2]
            t = ''.join(pick)
            if t and len(t) <= 6000: return pivot_row(lem) + '<section>' + t + '</section>'
        r = pivot_row(lem)
        if r: return r
        e = en_en.get(lem)
        if e:
            pre, secs = sections(e)
            if secs:
                t = ''.join(secs[:2])
                return '<section>' + t[:5000] + '</section>' if len(t) <= 5000 else '<section>' + secs[0][:5000] + '</section>' if len(secs[0]) <= 5000 else ''
        return ''

    chip = lambda t: f'<div class="lg">{t}</div>'
    entries = {}
    for w in set(en_fr) | set(en_en):
        parts = []
        if w in en_fr: parts.append(en_fr[w])
        else:
            r = pivot_row(w)
            if r: parts.append(r)
        if w in en_en: parts.append(('<div class="sep"></div>' if parts else '') + chip('Definition in English') + en_en[w])
        entries[w] = ''.join(parts)
    print('entrées', len(entries))

    # --- verbes à particule (phrasal verbs)
    def phr_gloss(p):
        if p in en_fr:
            it = first_items(en_fr[p])
            if it: return ' ; '.join(it)
        if p in en_en_raw:
            _, secs = sections(clean_html(en_en_raw[p]))
            for sec in secs:
                if title(sec).startswith('Verb'):
                    it = first_items(sec)
                    if it: return ' ; '.join(it)
        c = en2fr.get(p)
        return ', '.join(f for f, _ in c.most_common(3)) if c else ''
    pv = defaultdict(list)
    for p in entries:
        if is_phrasal(p) and (p in en_fr or p in en_en):
            g = phr_gloss(p)
            if g: pv[p.split()[0]].append((zipf(p), p, g))
    pv = {v: sorted(l, reverse=True)[:30] for v, l in pv.items()}
    print('verbes ayant des verbes à particule', len(pv), '| total', sum(len(l) for l in pv.values()))
    def pv_block(v):
        l = pv.get(v)
        if not l: return ''
        return ('<div class="cm">Phrasal verbs <i>Verbes à particule</i></div>' +
                ''.join(f'<div class="pv"><b>{esc(p)}</b> — {esc(g)}</div>' for _, p, g in l))

    # --- verbes : formes + sens + tableau
    verbs = [w for w in entries if ' ' not in w and w.isalpha() and w == w.lower()
             and (re.search(r'<h4[^>]*>(<span[^>]*>)?Verb', entries[w]) or '<h4>Verb' in entries[w])]
    print('verbes', len(verbs))
    forms_of = defaultdict(dict)       # forme -> lemme -> étiquettes
    extra_syn = defaultdict(set)
    n_t = 0
    for v in verbs:
        f = verb_forms(v)
        if not f: continue
        base = entries[v]
        t = conj_table(v, f.pop('_'))
        entries[v] = base + '<div class="sep"></div>' + chip('Conjugation') + t; n_t += 1
        for form, labs in f.items():
            if form != v: forms_of[form][v] = labs
        entries[v] = pv_block(v) + entries[v]
        for form in list(f):
            for _, p, _g in pv.get(v, ()):
                rest = p.split(' ', 1)[1]
                if form != v: extra_syn[form + ' ' + rest].add(p)
        for _, p, _g in pv.get(v, ()): extra_syn[p.split(' ', 1)[0] + ' ' + p.split(' ', 1)[1]].add(p)
    n_new = n_app = 0
    for form, lems in forms_of.items():
        blocks = ''.join(f'<div class="form"><i>forme de</i> <b>{esc(l)}</b> — {esc(" ; ".join(sorted(labs)))}</div>' for l, labs in sorted(lems.items())[:3])
        mean = ''.join(meaning(l, True) + pv_block(l) for l in sorted(lems)[:2])
        if form in entries:
            entries[form] = blocks + mean + '<div class="sep"></div>' + entries[form]; n_app += 1
        else:
            entries[form] = blocks + mean; n_new += 1
    print('tableaux', n_t, '| formes ajoutées', n_new, '| complétées', n_app)

    # --- autres formes (pluriels, comparatifs…) connues de Wiktionary : « forme de » + sens
    syns = defaultdict(set)
    for src in (syn_fr, syn_en):
        for k, v in src.items():
            k = nfc(k)
            for t in v:
                t = nfc(t)
                if t in entries and t != k: syns[k].add(t)
    n_gen = 0
    for form, lems in list(syns.items()):
        if form in forms_of or form not in entries or form in en_fr: continue
        if len(entries[form]) > 2500: continue
        l = sorted(lems)[0]
        m = meaning(l, False)
        if m:
            entries[form] = '<div class="form"><i>forme de</i> <b>' + esc(l) + '</b></div>' + m + '<div class="sep"></div>' + entries[form]; n_gen += 1
    print('formes complétées avec le sens :', n_gen)
    for form, lems in forms_of.items():
        for l in lems: syns[form].add(l)
    for k, v in extra_syn.items():
        if k not in entries: syns[k].update(x for x in v if x in entries)
    syns = {k: sorted(v) for k, v in syns.items() if k not in ()}

    today = datetime.date.today().isoformat()
    desc = ('Un seul dictionnaire : anglais → français (Wiktionnaire, wordnets) et dictionnaire entièrement en anglais (Wiktionary), '
            'avec formes conjuguées et sens du verbe, tableau de conjugaison complet. Voir LICENCES.md.')
    folder = os.path.join(OUT, NAME)
    n = write_stardict(folder, NAME, entries, syns, {'bookname': BOOK, 'author': 'Mots Kobo', 'description': desc, 'date': today})
    css = (open(os.path.join(X, 'en-fr', 'en-fr.css'), encoding='utf-8').read() + '\n' + open(os.path.join(X, 'en-en', 'en-en.css'), encoding='utf-8').read() + '\n' +
           """body{font-family:serif;line-height:1.35}
.tr{margin:.2em 0;font-size:1.05em}.tr i{color:#444;margin-right:.4em}.weak{color:#555;font-size:.85em}
.form{margin:.3em 0;color:#222}.pv{margin:.15em 0;font-size:.95em}.sep{border-top:1px solid #999;margin:.5em 0}
.lg{display:inline-block;margin:.5em 0 .2em;padding:0 .4em;border:1px solid #000;font-size:.72em;letter-spacing:.06em;text-transform:uppercase;font-family:sans-serif}
.cm{margin:.7em 0 .15em;font-weight:bold;border-bottom:1px solid #000}.cm i{font-weight:normal;font-size:.85em}.ct{margin:.25em 0;font-size:.95em}.ct i{color:#444;font-size:.85em}.ct u{text-decoration:none;color:#555;font-size:.85em}
""")
    open(os.path.join(folder, NAME + '.css'), 'w', encoding='utf-8').write(css)
    lic = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'LICENCES.md')
    if os.path.exists(lic): shutil.copy(lic, os.path.join(folder, 'LICENCES.md'))
    print(NAME, 'mots / synonymes / octets', n)

main()
