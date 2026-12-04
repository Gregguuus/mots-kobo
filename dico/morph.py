"""Morphologie : conjugaisons (verbecc), pluriels/féminins, pronoms collés espagnols."""
import re, json, logging, unicodedata
logging.disable(logging.CRITICAL)
from verbecc import CompleteConjugator

# ------------------------------------------------------------------ conjugaison
ES_SIMPLE = {
    ('indicativo', 'presente'): "présent de l’indicatif",
    ('indicativo', 'pretérito-imperfecto'): "imparfait de l’indicatif",
    ('indicativo', 'pretérito-perfecto-simple'): "passé simple (prétérit) de l’indicatif",
    ('indicativo', 'futuro'): "futur de l’indicatif",
    ('condicional', 'presente'): "conditionnel présent",
    ('subjuntivo', 'presente'): "présent du subjonctif",
    ('subjuntivo', 'pretérito-imperfecto-1'): "imparfait du subjonctif",
    ('subjuntivo', 'pretérito-imperfecto-2'): "imparfait du subjonctif",
    ('subjuntivo', 'futuro'): "futur du subjonctif",
    ('imperativo', 'afirmativo'): "impératif",
    ('gerundio', 'gerundio'): "gérondif",
    ('participo', 'participo'): "participe passé",
    ('infinitivo', 'infinitivo'): "infinitif",
}
FR_SIMPLE = {
    ('indicatif', 'présent'): "présent de l’indicatif",
    ('indicatif', 'imparfait'): "imparfait de l’indicatif",
    ('indicatif', 'passé-simple'): "passé simple",
    ('indicatif', 'futur-simple'): "futur simple",
    ('conditionnel', 'présent'): "conditionnel présent",
    ('subjonctif', 'présent'): "présent du subjonctif",
    ('subjonctif', 'imparfait'): "imparfait du subjonctif",
    ('imperatif', 'imperatif-présent'): "impératif",
    ('participe', 'participe-présent'): "participe présent",
    ('participe', 'participe-passé'): "participe passé",
    ('infinitif', 'infinitif-présent'): "infinitif",
}
PERS = {('1', 's'): '1re pers. du sing.', ('2', 's'): '2e pers. du sing.', ('3', 's'): '3e pers. du sing.',
        ('1', 'p'): '1re pers. du plur.', ('2', 'p'): '2e pers. du plur.', ('3', 'p'): '3e pers. du plur.'}
PRON_ES = re.compile(r'^(yo|tú|vos|él|ella|usted|nosotros|vosotros|ellos|ellas|ustedes|que)\s+', re.I)
PRON_FR = re.compile(r"^(que |qu’|qu')?(j’|j'|je |tu |il |elle |on |nous |vous |ils |elles )", re.I)

class Conj:
    def __init__(self, lang):
        self.lang = lang
        self.cg = CompleteConjugator(lang)
        self.table = ES_SIMPLE if lang == 'es' else FR_SIMPLE
        self.pron = PRON_ES if lang == 'es' else PRON_FR
    def forms(self, verb):
        """Retourne {forme: set(étiquette)}. Uniquement des formes simples (un seul mot)."""
        try:
            d = json.loads(self.cg.conjugate(verb).to_json())
        except Exception:
            return {}
        out = {}
        for mood, tenses in d.get('moods', {}).items():
            for tense, items in tenses.items():
                lab = self.table.get((mood, tense))
                if not lab: continue
                if isinstance(items, dict): items = [items]
                for it in items:
                    for c in it.get('c', []):
                        c = self.pron.sub('', c.strip())
                        c = self.pron.sub('', c)
                        if not c or ' ' in c or "'" in c or '’' in c: continue
                        p = PERS.get((it.get('p'), it.get('n')))
                        l = lab + (', ' + p if p and lab not in ('infinitif', 'gérondif', 'participe passé', 'participe présent') else '')
                        if lab == 'participe passé' and it.get('g') and it.get('n'):
                            l += {'m': ', masc.', 'f': ', fém.'}.get(it['g'], '') + {'s': ' sing.', 'p': ' plur.'}.get(it['n'], '')
                        out.setdefault(c, set()).add(l)
        return out

# ------------------------------------------------------------------ espagnol : syllabes, accents, pronoms collés
VOW = 'aeiouáéíóúü'
STRONG = 'aeoáéó'
ACUTE = {'a': 'á', 'e': 'é', 'i': 'í', 'o': 'ó', 'u': 'ú'}
UNACC = {'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u'}

def nuclei(w):
    """Liste de (début, fin) de chaque noyau vocalique (diphtongue = 1 syllabe, hiatus = 2)."""
    w = w.lower(); res = []; i = 0
    while i < len(w):
        c = w[i]
        isv = c in VOW or (c == 'y' and i == len(w) - 1 and i > 0)
        if c == 'u' and i > 0 and w[i-1] in 'qg' and i + 1 < len(w) and w[i+1] in 'eií': isv = False   # gue, gui, que, qui
        if isv:
            if res and res[-1][1] == i:     # voyelle collée à la précédente
                p = w[i-1]
                hiatus = (p in STRONG and c in STRONG) or (p in 'íú' and c in VOW) or (c in 'íú' and p in VOW and p != c)
                if hiatus: res.append((i, i + 1))
                else: res[-1] = (res[-1][0], i + 1)
            else: res.append((i, i + 1))
        i += 1
    return res

def stressed_index(w):
    n = nuclei(w)
    if not n: return None
    for k, (a, b) in enumerate(n):
        if any(ch in 'áéíóú' for ch in w[a:b]): return k
    if len(n) == 1: return 0
    return len(n) - 2 if w[-1].lower() in 'aeiouyns' else len(n) - 1

def put_accent(w, k):
    """Écrit l'accent sur la voyelle accentuée du noyau k."""
    n = nuclei(w); a, b = n[k]; seg = w[a:b]
    if any(ch in 'áéíóú' for ch in seg): return w
    idx = None
    for j, ch in enumerate(seg):
        if ch in 'aeo': idx = j; break
    if idx is None: idx = len(seg) - 1
    ch = seg[idx]
    if ch not in ACUTE: return w
    return w[:a + idx] + ACUTE[ch] + w[a + idx + 1:]

def drop_accent(w):
    return ''.join(UNACC.get(c, c) for c in w)

def attach(base, suffix):
    """Ajoute des pronoms enclitiques en plaçant l'accent écrit comme l'orthographe l'exige."""
    k = stressed_index(base)
    if k is None: return base + suffix
    clean = drop_accent(base) if any(ch in 'áéíóú' for ch in base) and len(nuclei(base)) > 0 and False else base
    new = base + suffix
    nn = nuclei(new)
    p_from_end = len(nn) - k          # 1 = aiguë, 2 = grave, 3+ = esdrújula
    ends_vns = new[-1].lower() in 'aeiouns'
    need = p_from_end >= 3 or (p_from_end == 2 and not ends_vns) or (p_from_end == 1 and ends_vns and len(nn) > 1)
    has = any(ch in 'áéíóú' for ch in drop_accent_keep_hiatus(base))
    if need:
        return put_accent(new, k)
    return new
def drop_accent_keep_hiatus(w): return w

CL1 = ['me', 'te', 'se', 'lo', 'la', 'le', 'nos', 'os', 'los', 'las', 'les']
CL2 = [a + b for a in ('me', 'te', 'se', 'nos', 'os') for b in ('lo', 'la', 'los', 'las')]
def gerund_accent(g):
    return re.sub(r'([aeiou])ndo$', lambda m: ACUTE[m.group(1)] + 'ndo', g)
def clitic_forms(base, kind, double=True):
    out = []
    cls = CL1 + (CL2 if double else [])
    for c in cls:
        if kind == 'inf': out.append(base + c)
        elif kind == 'ger': out.append(gerund_accent(base) + c)
        else:
            # impératif : -mos + se/nos → « vámonos », « sentémonos » (non géré), sinon accent standard
            if base.endswith('mos') and c in ('nos', 'os', 'se'): continue
            if base.endswith('d') and c == 'os': out.append(base[:-1] + 'os'); continue   # tomad+os → tomaos
            out.append(attach(base, c))
    return out

# ------------------------------------------------------------------ pluriels et féminins
def es_nominal_forms(w, pos):
    """Pluriels (et féminins pour les adjectifs/noms de personnes) d'un nom ou adjectif espagnol."""
    out = set()
    if ' ' in w or len(w) < 3 or '-' in w: return out
    def plural(x):
        if x.endswith(('a', 'e', 'o')): return [x + 's']
        if x.endswith(('í', 'ú')): return [x + 's', x + 'es']
        if x.endswith('z'): return [x[:-1] + 'ces']
        if len(nuclei(x)) > 1 and x.endswith(('ón', 'án', 'én', 'ín', 'ún', 'ás', 'és', 'ós')):
            return [drop_accent(x) + 'es']
        if x.endswith('s'):
            return [x + 'es'] if len(nuclei(x)) == 1 or x.endswith(('ís', 'ús')) else []   # lunes, crisis : invariables
        if len(nuclei(x)) > 1 and x.endswith('en') and not any(ch in 'áéíóú' for ch in x):
            return [put_accent(x + 'es', stressed_index(x))]
        return [x + 'es']
    out.update(plural(w))
    fem = []
    if w.endswith('o') and pos in ('adjectif', 'nom'): fem.append(w[:-1] + 'a')
    elif w.endswith(('ón', 'án', 'ín')) and not w.endswith(('ión', 'ción', 'sión')) and pos in ('adjectif', 'nom'): fem.append(drop_accent(w) + 'a')
    elif w.endswith('és') and pos in ('adjectif', 'nom'): fem.append(drop_accent(w) + 'a')
    elif w.endswith('or') and pos in ('adjectif', 'nom'): fem.append(w + 'a')
    for f in fem:
        if f != w:
            out.add(f)
            out.update(plural(f))
    out.discard(w)
    return out

FR_IRR = {'beau': ['bel', 'belle', 'belles', 'beaux'], 'nouveau': ['nouvel', 'nouvelle', 'nouvelles', 'nouveaux'],
          'vieux': ['vieil', 'vieille', 'vieilles'], 'fou': ['fol', 'folle', 'folles', 'fous'], 'mou': ['mol', 'molle', 'molles', 'mous'],
          'jumeau': ['jumelle', 'jumelles', 'jumeaux'], 'bon': ['bonne', 'bonnes', 'bons'], 'gentil': ['gentille', 'gentilles', 'gentils'],
          'frais': ['fraîche', 'fraîches'], 'sec': ['sèche', 'sèches', 'secs'], 'blanc': ['blanche', 'blanches', 'blancs'],
          'long': ['longue', 'longues', 'longs'], 'doux': ['douce', 'douces'], 'faux': ['fausse', 'fausses'], 'roux': ['rousse', 'rousses'],
          'public': ['publique', 'publiques', 'publics'], 'grec': ['grecque', 'grecques', 'grecs'], 'favori': ['favorite', 'favorites', 'favoris'],
          'tout': ['toute', 'toutes', 'tous'], 'ce': ['cet', 'cette', 'ces'], 'mon': ['ma', 'mes'], 'ton': ['ta', 'tes'], 'son': ['sa', 'ses'],
          'le': ['la', 'les', "l'"], 'un': ['une', 'uns', 'unes'], 'cheval': ['chevaux'], 'œil': ['yeux'], 'ciel': ['cieux']}
def fr_nominal_forms(w, pos):
    out = set()
    if ' ' in w or len(w) < 3 or '-' in w: return out
    if w in FR_IRR: return set(FR_IRR[w])
    def plural(x):
        if x.endswith(('s', 'x', 'z')): return []
        if x.endswith('al'): return [x[:-2] + 'aux', x + 's']
        if x.endswith(('au', 'eu')): return [x + 'x', x + 's']
        if x.endswith('ou'): return [x + 's', x + 'x']
        return [x + 's']
    out.update(plural(w))
    fem = []
    if w.endswith('er'): fem.append(w[:-2] + 'ère')
    elif w.endswith('teur'): fem += [w[:-4] + 'trice', w[:-4] + 'teuse', w + 'e']
    elif w.endswith('eur'): fem += [w[:-3] + 'euse', w + 'e']
    elif w.endswith('eux'): fem.append(w[:-3] + 'euse')
    elif w.endswith('if'): fem.append(w[:-2] + 'ive')
    elif w.endswith(('el', 'eil', 'iel')): fem.append(w + 'le')
    elif w.endswith(('en', 'on')): fem.append(w + 'ne')
    elif w.endswith('et'): fem += [w + 'te', w[:-2] + 'ette']
    elif w.endswith('gu'): fem.append(w + 'ë')
    elif w.endswith('g'): fem.append(w + 'ue')
    elif w.endswith('c'): fem += [w[:-1] + 'che', w[:-1] + 'que']
    elif w.endswith('f'): fem.append(w[:-1] + 've')
    elif w.endswith('x'): fem += [w[:-1] + 'se', w[:-1] + 'ce']
    elif w.endswith('e'): pass
    elif w.endswith(('as', 'os', 'is')): fem.append(w + 'se')
    elif w.endswith('s'): fem.append(w + 'e')
    else: fem.append(w + 'e')
    for f in fem:
        if f != w:
            out.add(f)
            out.update(plural(f))
    out.discard(w)
    return out

# ------------------------------------------------------------------ tableau de conjugaison complet (ordre RAE)
CT_ORDER = [
    ('Indicativo', 'Indicatif', [('presente', 'Presente', 'présent'), ('pretérito-perfecto-compuesto', 'Pretérito perfecto compuesto', 'passé composé'),
        ('pretérito-imperfecto', 'Pretérito imperfecto', 'imparfait'), ('pretérito-pluscuamperfecto', 'Pretérito pluscuamperfecto', 'plus-que-parfait'),
        ('pretérito-perfecto-simple', 'Pretérito perfecto simple', 'passé simple'), ('pretérito-anterior', 'Pretérito anterior', 'passé antérieur'),
        ('futuro', 'Futuro simple', 'futur'), ('futuro-perfecto', 'Futuro compuesto', 'futur antérieur')]),
    ('Condicional', 'Conditionnel', [('presente', 'Condicional simple', 'présent'), ('perfecto', 'Condicional compuesto', 'passé')]),
    ('Subjuntivo', 'Subjonctif', [('presente', 'Presente', 'présent'), ('pretérito-perfecto', 'Pretérito perfecto', 'passé'),
        ('pretérito-imperfecto-1', 'Pretérito imperfecto (-ra)', 'imparfait'), ('pretérito-imperfecto-2', 'Pretérito imperfecto (-se)', 'imparfait'),
        ('pretérito-pluscuamperfecto-1', 'Pretérito pluscuamperfecto (-ra)', 'plus-que-parfait'), ('pretérito-pluscuamperfecto-2', 'Pretérito pluscuamperfecto (-se)', 'plus-que-parfait'),
        ('futuro', 'Futuro simple', 'futur'), ('futuro-perfecto', 'Futuro compuesto', 'futur antérieur')]),
    ('Imperativo', 'Impératif', [('afirmativo', 'Afirmativo', 'affirmatif'), ('negativo', 'Negativo', 'négatif')]),
]
_SHOW = {'yo': 'yo', 'tú': 'tú', 'vos': 'vos', 'él': 'él/ella/ud.', 'nosotros': 'nosotros', 'vosotros': 'vosotros', 'ellos': 'ellos/ellas/uds.'}

def _esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def conj_table(cj, verb):
    """HTML compact du tableau complet (modes et temps dans l'ordre classique), ou '' si indisponible."""
    try: d = json.loads(cj.cg.conjugate(verb).to_json())
    except Exception: return ''
    mo = d.get('moods', {})
    refl = verb.endswith('se')
    def one(m, t):
        items = mo.get(m, {}).get(t)
        if not items: return ''
        if isinstance(items, dict): items = [items]
        seen = {}; tu = None
        for it in items:
            pr = it.get('pr')
            if pr in ('ella', 'usted', 'ellas', 'ustedes') or not it.get('c'): continue
            c = it['c'][0].strip()
            if m == 'imperativo' and (refl and ' ' in c.split(' ', 1)[0] + ' ' and c.endswith((' tú', ' él', ' ellos', ' nosotros', ' vosotros', ' ella'))): return ''
            body = c.split(' ', 1)[1] if pr and c.split(' ', 1)[0] == pr and ' ' in c else c
            if m == 'imperativo' and pr == 'vos' and body == (seen.get('tú') or ''): continue
            if pr == 'vos' and body == seen.get('tú'): continue
            seen[pr] = body
        if not seen: return ''
        return ' · '.join(f'<u>{_SHOW.get(p, p)}</u> {_esc(b)}' for p, b in seen.items())
    out = []
    for m, fr, tenses in CT_ORDER:
        rows = []
        for key, es, frn in tenses:
            l = one(m.lower(), key)
            if l: rows.append(f'<div class="ct"><b>{es}</b> <i>{frn}</i><br>{l}</div>')
        if rows: out.append(f'<div class="cm">{m} <i>{fr}</i></div>' + ''.join(rows))
    nonp = []
    for k, lab in (('infinitivo', 'Infinitivo'), ('gerundio', 'Gerundio'), ('participo', 'Participio')):
        v = mo.get(k, {}).get(k)
        if v:
            v = v[0] if isinstance(v, list) else v
            if v.get('c'): nonp.append(f'<b>{lab}</b> {_esc(v["c"][0])}')
    if nonp: out.insert(0, '<div class="cm">Formas no personales <i>Formes non personnelles</i></div><div class="ct">' + ' · '.join(nonp) + '</div>')
    return ''.join(out)
