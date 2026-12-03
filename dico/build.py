#!/usr/bin/env python3
"""Construit deux dictionnaires StarDict pour KOReader :
   Espagnol→Français et Français→Espagnol, en fusionnant plusieurs sources libres."""
import re, os, sys, html, gzip, json, pickle, unicodedata, datetime, shutil
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdlib import write_stardict
import spacy_lookups_data
from wordfreq import zipf_frequency

SP = os.environ.get("DICO_WORK", os.path.join(os.path.dirname(os.path.abspath(__file__)), "work"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SP, 'out')
def clean_html(h):
    h = re.sub(r'<style.*?</style>', '', h, flags=re.S)
    h = re.sub(r'<(svg|math|mjx[^>]*)\b.*?</\1>', '', h, flags=re.S)
    h = re.sub(r'<img[^>]*>', '', h)
    h = re.sub(r'<(/?)(table|tbody|thead|tr|td|th|path|g)\b[^>]*>', '', h)
    return h

D = pickle.load(open(SP + '/data.pkl', 'rb'))
for _k in ('alexis', 'xx_esfr', 'xx_fres'):
    D[_k] = {w: clean_html(h) for w, h in D[_k].items()}
nfc = lambda s: unicodedata.normalize('NFC', s)
esc = lambda s: html.escape(s, quote=False)

def strip_tags(s):
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()

# ------------------------------------------------------------------ POS
POS_ORDER = ['nom', 'verbe', 'adjectif', 'adverbe', 'préposition', 'pronom', 'déterminant', 'conjonction', 'interjection', 'numéral', 'locution', 'autre']
def norm_pos(label):
    l = label.lower()
    for k, v in [('nom', 'nom'), ('verb', 'verbe'), ('adj', 'adjectif'), ('adv', 'adverbe'), ('prép', 'préposition'),
                 ('prep', 'préposition'), ('pron', 'pronom'), ('dét', 'déterminant'), ('art', 'déterminant'), ('conj', 'conjonction'),
                 ('interj', 'interjection'), ('num', 'numéral'), ('locution', 'locution'), ('expr', 'locution'), ('prov', 'locution')]:
        if l.startswith(k): return v
    return 'autre'
OMW_POS = {'n': 'nom', 'v': 'verbe', 'a': 'adjectif', 's': 'adjectif', 'r': 'adverbe'}

# ------------------------------------------------------------------ glosses du Wiktionnaire
FORMWORDS = re.compile(r'^(Première|Deuxième|Troisième|Premier|Pluriel|Féminin|Masculin|Participe|Gérondif|Forme|Variante|Autre|Pronominal|Impératif|Infinitif|Orthographe|Abréviation|Graphie|Diminutif|Augmentatif|Superlatif)\b', re.I)
def gloss_blocks(h):
    """Retourne [(pos, [texte de définition,...])] depuis le HTML d'une entrée Wiktionnaire (alexis ou xxyzz)."""
    out = []; pos = 'autre'
    for m in re.finditer(r'<span class="titredef">(.*?)</span>|<i>([^<]{2,30})</i>(?=<ol>)|<ol>(.*?)</ol>', h, re.S):
        if m.group(1): pos = norm_pos(strip_tags(m.group(1)))
        elif m.group(2): pos = norm_pos(m.group(2))
        else:
            blk = re.sub(r'<ul>.*?</ul>', '', m.group(3), flags=re.S)
            items = [strip_tags(x) for x in re.findall(r'<li>(.*?)</li>', blk, re.S)]
            out.append((pos, [x for x in items if x]))
    return out

def short_gloss(t, headword_lower):
    """Si la définition est en fait une (ou des) traduction(s) courte(s) (« Maison. », « tenir, maintenir »), renvoie la liste des mots."""
    t = re.sub(r'^(\([^)]{1,40}\)\s*)+', '', t).strip().rstrip(' .;').strip()
    if not t or FORMWORDS.match(t) or len(t) > 60: return []
    if re.search(r'[:«»\[\]()]|\bde l[’\']|\b(d’un|d\'un|qui|que|dont|lorsque|quand)\b', t): return []
    out = []
    for piece in re.split(r'\s*[,;]\s*', t):
        piece = piece.strip(' .')
        if not piece or len(piece.split()) > 3 or len(piece) > 28: return [] if not out else out
        if headword_lower: piece = piece[0].lower() + piece[1:]
        out.append(piece)
    return out

# ------------------------------------------------------------------ stockage des traductions
es2fr = defaultdict(lambda: defaultdict(Counter))   # es -> pos -> {fr: score}
fr2es = defaultdict(lambda: defaultdict(Counter))
gen_es, gen_fr = {}, {}

# Apertium (liste lexicale bilingue révisée à la main)
for fr, es, pos, gfr, ges, direction in D['apertium']:
    if direction != 'LR': es2fr[es][pos][fr] += 3
    if direction != 'RL': fr2es[fr][pos][es] += 3
    if ges and pos == 'nom': gen_es.setdefault(es, ges)
    if gfr and pos == 'nom': gen_fr.setdefault(fr, gfr)

# Wiktionnaire : définitions réduites à une traduction + genres
for src in ('alexis', 'xx_esfr'):
    for w, h in D[src].items():
        low = w[:1].islower()
        for pos, items in gloss_blocks(h):
            for t in items[:6]:
                for g in short_gloss(t, low):
                    es2fr[w][pos][g] += 2.5
                    fr2es[g][pos][w] += 2
        if src == 'xx_esfr':
            m = re.search(r'ligne-de-forme"><i>(masculin|féminin)', h)
            if m: gen_es.setdefault(w, 'm' if m.group(1) == 'masculin' else 'f')
for w, h in D['xx_fres'].items():
    low = w[:1].islower()
    for pos, items in gloss_blocks(h):
        for t in items[:6]:
            for g in short_gloss(t, low):
                fr2es[w][norm_pos(pos)][g] += 2.5
                es2fr[g][norm_pos(pos)][w] += 2
    m = re.search(r'Sustantivo (masculino|femenino)', h)
    if m: gen_fr.setdefault(w, 'm' if m.group(1) == 'masculino' else 'f')

# OpenMultilingual Wordnet (WOLF français × MCR espagnol, alignés par sens)
n_pairs = 0
for sid, esl in D['omw_es'].items():
    frl = D['omw_fr'].get(sid)
    if not frl: continue
    pos = OMW_POS.get(sid[-1], 'autre')
    for e in esl:
        for f in frl:
            es2fr[e][pos][f] += 0.7; fr2es[f][pos][e] += 0.7; n_pairs += 1
print('paires OMW', n_pairs, '| es2fr', len(es2fr), '| fr2es', len(fr2es))

# ------------------------------------------------------------------ anglais (complément)
def english_line(h):
    out = []
    for blk in h[:3]:
        pos = re.search(r'<i>(.*?)</i>', blk)
        items = re.findall(r'<li>(.*?)</li>', re.sub(r'<ul>.*?</ul>', '', blk, flags=re.S), re.S)
        for it in items[:2]:
            t = strip_tags(it)
            t = re.sub(r'^(\([^)]{1,60}\)\s*)+', '', t).strip(' .;')
            if t and not re.match(r'(first|second|third)[- ]person|inflection of|plural of|feminine (singular|plural)|masculine plural|gerund|past participle|alternative|obsolete|form of|(present|imperfect|preterite)\b', t, re.I):
                out.append(t[:60])
    seen = []; [seen.append(x) for x in out if x not in seen]
    return '; '.join(seen[:4])
def en_for(vz, w):
    h = vz.get(w) or vz.get(w.lower())
    return english_line(h) if h else ''

# ------------------------------------------------------------------ mise en forme
GEN = {'m': 'm.', 'f': 'f.', 'mf': 'm./f.', 'nt': 'n.'}
def zipf(w, lang): return zipf_frequency(w, lang)
def render_translations(cands, genders, lang, head=''):
    """cands: pos -> Counter. Équivalents corroborés en gras ; équivalents d'une seule source de sens en petit (« aussi »)."""
    low = head[:1].islower()
    prepared = []
    for pos, c in cands.items():
        seen = set(); items = []
        for w, sc in sorted(c.items(), key=lambda kv: (-kv[1], -zipf(kv[0], lang), kv[0])):
            k = w.lower()
            if k in seen or k == head.lower(): continue
            if low and w[:1].isupper(): continue
            if sc < 2 and zipf(w, lang) < 2.0 and ' ' not in w: continue
            seen.add(k); items.append((w, sc))
        strong = [kv for kv in items if kv[1] >= 2]
        weak = [kv for kv in items if kv[1] < 2]
        if items: prepared.append((pos, strong, weak))
    if any(st for _, st, _ in prepared): prepared = [p for p in prepared if p[1]]
    prepared.sort(key=lambda p: (-sum(sc for _, sc in p[1]) - 0.3 * sum(sc for _, sc in p[2]), POS_ORDER.index(p[0]) if p[0] in POS_ORDER else 99))
    rows = []
    for pos, strong, weak in prepared[:4]:
        fmt = lambda w: f"<b>{esc(w)}</b>" + (f" <small>({GEN[genders[w]]})</small>" if pos == 'nom' and genders.get(w) in GEN else '')
        if strong:
            txt = ', '.join(fmt(w) for w, _ in strong[:8])
            wk = weak[:max(2, 6 - len(strong[:8]))]
            if wk: txt += f" <small class=\"weak\">· aussi : {', '.join(esc(w) for w, _ in wk)}</small>"
        else:
            txt = ', '.join(fmt(w) for w, _ in weak[:6])
        rows.append(f'<div class="tr"><i>{pos}</i> {txt}</div>')
    return ''.join(rows)

CSS = """body{font-family:serif;line-height:1.35}
.tr{margin:.2em 0;font-size:1.05em}
.tr i{color:#444;margin-right:.4em}
.en{margin:.4em 0;color:#333;font-size:.92em}
.en span{border:1px solid #555;padding:0 .25em;margin-right:.35em;font-size:.8em}
.weak{color:#555;font-size:.85em}
.form{margin:.3em 0;color:#222}
.src{color:#555;font-size:.75em;margin-top:.5em}
.sep{border-top:1px solid #999;margin:.5em 0}
"""

# ------------------------------------------------------------------ lemmatisation (formes → lemmes)
dpath = os.path.dirname(spacy_lookups_data.__file__) + '/data/'
L = lambda n: json.load(gzip.open(dpath + n))
es_lookup = L('es_lemma_lookup.json.gz')
fr_lookup = L('fr_lemma_lookup.json.gz')
fr_exc = L('fr_lemma_exc.json.gz')

from morph import Conj, es_nominal_forms, fr_nominal_forms, clitic_forms, gerund_accent, CL1, CL2

def forms_to_syn(entries, lookup, extra_syn):
    syn = defaultdict(set)
    for form, lemma in lookup.items():
        form = nfc(form)
        for lem in ([lemma] if isinstance(lemma, str) else lemma):
            lem = nfc(lem)
            if form != lem and lem in entries: syn[form].add(lem)
    for form, lemmas in extra_syn.items():
        for l in lemmas:
            if l in entries and l != form: syn[form].add(l)
    return syn

ARROW = re.compile(r'<p>&#8594; <b>(.*?)</b>')
def is_pure_form(a):
    """Vrai si toutes les définitions alexis de l'entrée décrivent seulement des formes conjuguées/fléchies."""
    items = [t for _, its in gloss_blocks(a) for t in its]
    return bool(items) and all(FORMWORDS.match(t) for t in items)
def form_part(a):
    blocks = []
    for m in re.finditer(r'(<i>[^<]{2,30}</i><ol>.*?</ol>)(<p>&#8594; .*?</p>)?', a, re.S):
        its = [strip_tags(x) for x in re.findall(r'<li>(.*?)</li>', m.group(1), re.S)]
        if its and all(FORMWORDS.match(t) for t in its): blocks.append(m.group(1) + (m.group(2) or ''))
    return ''.join(blocks)

def pos_table(*sources):
    """mot -> ensemble de POS (nom, verbe, adjectif…) d'après le Wiktionnaire et les traductions."""
    pos = defaultdict(set)
    for src in sources:
        for w, h in src.items():
            for p, items in gloss_blocks(h):
                if any(not FORMWORDS.match(t) for t in items): pos[w].add(p)
    return pos

def form_div(items):
    """items: [(lemme, [étiquettes])] → bloc HTML « forme de … »."""
    rows = []
    for lem, labs in items:
        rows.append(f'<div class="form"><i>forme de</i> <b>{esc(lem)}</b> — {esc(" ; ".join(sorted(labs)))}</div>')
    return ''.join(rows)

# ================================================================== ESPAGNOL → FRANÇAIS
def build_es_fr():
    print('ES→FR : assemblage des entrées…')
    entries = {}
    alexis_forms = set()
    heads = set(D['alexis']) | set(D['xx_esfr']) | {k for k in es2fr if k} | set(D['vz_es']) | {e for s in D['omw_es'].values() for e in s}
    pos_es = pos_table(D['alexis'], D['xx_esfr'])
    for w, d in es2fr.items():
        for p in d: pos_es[w].add(p)
    stats = Counter()
    for w in heads:
        if not w or len(w) > 60: continue
        a = D['alexis'].get(w); x = D['xx_esfr'].get(w)
        pure = bool(a and not x and is_pure_form(a))
        if a and ARROW.search(a): alexis_forms.add(w)
        parts = []
        if not pure and w in es2fr:
            t = render_translations(es2fr[w], gen_fr, 'fr', w)
            if t: parts.append(t); stats['trad'] += 1
        if x:
            parts.append(x); stats['xx'] += 1
            if a and ARROW.search(a):
                fp = form_part(a)
                if fp: parts.append('<div class="form">' + fp + '</div>'); stats['forme+'] += 1
        elif a:
            parts.append(a); stats['alexis'] += 1
        if a and ARROW.search(a):
            for lem in dict.fromkeys(html.unescape(m) for m in ARROW.findall(a)):
                if lem in es2fr and lem != w:
                    t = render_translations(es2fr[lem], gen_fr, 'fr', lem)
                    if t: parts.append(f'<div class="sep"></div><div class="src">{esc(lem)}</div>' + t); stats['lemme'] += 1
        if not pure:
            en = en_for(D['vz_es'], w)
            if en: parts.append(f'<div class="en"><span>EN</span>{esc(en)}</div>'); stats['en'] += 1
        if parts: entries[w] = ''.join(parts)

    # ---- conjugaisons complètes (verbecc) : une entrée « forme de … » par forme absente
    cj = Conj('es')
    verbs = [w for w in entries if w.endswith(('ar', 'er', 'ir', 'ír', 'ár')) and 'verbe' in pos_es.get(w, ()) and ' ' not in w and not w.endswith('se')]
    formmap = defaultdict(lambda: defaultdict(set))     # forme -> lemme -> étiquettes
    base_forms = defaultdict(set)                       # lemme -> {('inf'|'ger'|'imp', forme)}
    for v in verbs:
        for f, labs in cj.forms(v).items():
            if f == v: continue
            formmap[f][v].update(labs)
            for l in labs:
                if l == 'gérondif': base_forms[v].add(('ger', f))
                elif l.startswith('impératif'): base_forms[v].add(('imp', f))
        base_forms[v].add(('inf', v))
        # participes accordés : tenida, tenidos…
        for f, labs in cj.forms(v).items():
            if any(l == 'participe passé' for l in labs):
                for g in es_nominal_forms(f, 'adjectif'):
                    formmap[g][v].add('participe passé, accordé')
    print('  verbes conjugués', len(verbs), '| formes', len(formmap))
    new_forms = 0
    for f, lems in formmap.items():
        if f in entries and f in alexis_forms: continue          # déjà décrite par le Wiktionnaire
        items = [(lem, labs) for lem, labs in lems.items()]
        block = form_div(items)
        if f in entries:
            a = D['alexis'].get(f)
            pure_alexis = bool(a and f not in D['xx_esfr'] and is_pure_form(a))
            tr = ''.join(render_translations(es2fr[lem], gen_fr, 'fr', lem) for lem, _ in items[:2] if lem in es2fr) if pure_alexis else ''
            entries[f] += '<div class="sep"></div>' + block + tr; stats['forme_ajoutée'] += 1
        else:
            tr = ''.join(render_translations(es2fr[lem], gen_fr, 'fr', lem) for lem, _ in items[:2] if lem in es2fr)
            entries[f] = block + tr; new_forms += 1
    stats['formes_nouvelles'] = new_forms

    # ---- synonymes : formes → lemmes
    extra = defaultdict(set)
    for k, v in list(D['alexis_syn'].items()) + list(D['xx_esfr_syn'].items()):
        for t in v: extra[k].add(t)
    syn = forms_to_syn(entries, es_lookup, extra)
    # pluriels / féminins des noms et adjectifs
    n_nom = 0
    for w, ps in pos_es.items():
        if w not in entries or w in alexis_forms and is_pure_form(D['alexis'].get(w, '')): continue
        for p in ps & {'nom', 'adjectif'}:
            for f in es_nominal_forms(w, p):
                if f != w: syn[f].add(w); n_nom += 1
    # pronoms collés : infinitifs / gérondifs / impératifs
    n_cl = 0
    for v, bases in base_forms.items():
        freq = zipf(v, 'es')
        if freq < 2.3: continue
        for kind, b in bases:
            if kind == 'imp' and (freq < 3.2 or b.endswith(('mos',))): continue
            if kind in ('ger', 'imp') and freq < 2.8: continue
            for f in clitic_forms(b, kind, double=(freq >= 3.0)):
                if f not in entries: syn[f].add(v); n_cl += 1
    print('ES→FR entrées', len(entries), '| stats', dict(stats), '| formes nominales', n_nom, '| clitiques', n_cl, '| syn total', sum(len(v) for v in syn.values()))
    return entries, {k: sorted(v) for k, v in syn.items()}

# ================================================================== FRANÇAIS → ESPAGNOL
def build_fr_es():
    print('FR→ES : assemblage des entrées…')
    entries = {}
    heads = set(D['xx_fres']) | {k for k in fr2es if k} | set(D['vz_fr']) | {f for s in D['omw_fr'].values() for f in s}
    pos_fr = pos_table(D['xx_fres'])
    for w, d in fr2es.items():
        for p in d: pos_fr[w].add(p)
    stats = Counter()
    for w in heads:
        if not w or len(w) > 60: continue
        parts = []
        tr = fr2es.get(w)
        if tr:
            t = render_translations(tr, gen_es, 'es', w)
            if t: parts.append(t); stats['trad'] += 1
        x = D['xx_fres'].get(w)
        if x: parts.append(x); stats['xx'] += 1
        en = en_for(D['vz_fr'], w)
        if en: parts.append(f'<div class="en"><span>EN</span>{esc(en)}</div>'); stats['en'] += 1
        if parts: entries[w] = ''.join(parts)
    cj = Conj('fr')
    verbs = [w for w in entries if w.endswith(('er', 'ir', 're', 'oir')) and 'verbe' in pos_fr.get(w, ()) and ' ' not in w and '-' not in w]
    formmap = defaultdict(lambda: defaultdict(set))
    for v in verbs:
        for f, labs in cj.forms(v).items():
            if f != v: formmap[f][v].update(labs)
    print('  verbes conjugués', len(verbs), '| formes', len(formmap))
    new_forms = 0
    for f, lems in formmap.items():
        items = list(lems.items())
        block = form_div(items)
        if f in entries:
            entries[f] += '<div class="sep"></div>' + block; stats['forme_ajoutée'] += 1
        else:
            tr = ''.join(render_translations(fr2es[lem], gen_es, 'es', lem) for lem, _ in items[:2] if lem in fr2es)
            entries[f] = block + tr; new_forms += 1
    stats['formes_nouvelles'] = new_forms
    extra = defaultdict(set)
    for k, v in D['xx_fres_syn'].items():
        for t in v: extra[k].add(t)
    lk = {k: v for k, v in fr_lookup.items()}
    for pos, tbl in fr_exc.items():
        for form, lemmas in tbl.items():
            if lemmas: lk.setdefault(form, lemmas if isinstance(lemmas, list) else [lemmas])
    syn = forms_to_syn(entries, lk, extra)
    n_nom = 0
    for w, ps in pos_fr.items():
        if w not in entries: continue
        for p in ps & {'nom', 'adjectif'}:
            for f in fr_nominal_forms(w, p):
                if f != w: syn[f].add(w); n_nom += 1
    print('FR→ES entrées', len(entries), '| stats', dict(stats), '| formes nominales', n_nom, '| syn total', sum(len(v) for v in syn.values()))
    return entries, {k: sorted(v) for k, v in syn.items()}

if __name__ == '__main__':
    today = datetime.date.today().isoformat()
    DESC = ("Fusion de : Wiktionnaire/Wikcionario (CC BY-SA 4.0, via xxyzz et alexis-morain), Apertium fr-es (GPL), "
            "WOLF et MCR via Open Multilingual Wordnet (CeCILL-C, CC BY 3.0), Wiktionary anglais (Vuizur), spaCy lookups (MIT). "
            "Voir LICENCES.md.")
    for name, fn, book in [('es-fr-riche', build_es_fr, 'Espagnol → Français (riche)'), ('fr-es-riche', build_fr_es, 'Français → Espagnol (riche)')]:
        entries, syn = fn()
        folder = os.path.join(OUT, name)
        n = write_stardict(folder, name, entries, syn, {'bookname': book, 'author': 'Mots Kobo', 'description': DESC, 'date': today})
        wikt_css = open(SP + '/x/xxyzz-es-fr/es-fr.css', encoding='utf-8').read()
        open(os.path.join(folder, name + '.css'), 'w', encoding='utf-8').write(wikt_css + '\n' + CSS)
        lic = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'LICENCES.md')
        if os.path.exists(lic): shutil.copy(lic, os.path.join(folder, 'LICENCES.md'))
        print(name, 'mots/synonymes/octets', n)
