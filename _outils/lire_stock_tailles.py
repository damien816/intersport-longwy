"""Lit l'export Ginkoia « État du stock détaillé » enregistré en CSV (séparateur ;, cp1252).

lire(path)        -> {chrono: {taille: quantité}} (quantités > 0, toutes couleurs additionnées)
lire_detail(path) -> {chrono: {'grille': [libellés des tailles],
                               'coloris': [(libellé couleur fournisseur, {taille: quantité > 0}), ...]}}
"""
import csv, io, re


def _taille(lab):
    lab = re.sub(r'^T[ ,.]?U$', 'TU', lab.strip())
    m2 = re.match(r'^(\d{2})(\d)/(\d)$', lab)  # 451/3 -> 45 1/3
    if m2:
        lab = f'{m2.group(1)} {m2.group(2)}/{m2.group(3)}'
    return lab


def lire_detail(path):
    raw = open(path, 'rb').read()
    try:
        txt = raw.decode('utf-8')
    except UnicodeDecodeError:
        txt = raw.decode('cp1252')
    rows = list(csv.reader(io.StringIO(txt), delimiter=';'))
    head = rows[1]
    i_t1 = head.index('T1')
    res, ch, labels = {}, None, None
    for r in rows[2:]:
        if not r:
            continue
        if r[0].startswith('Article :'):
            m = re.match(r'^Article : (.*?)-(\d-\d+)-', r[0].strip())
            ch = m.group(2) if m else None
            labels = None
            continue
        if ch is None or len(r) <= i_t1:
            continue
        if r[1] == 'GROUP':
            continue
        if labels is None:  # première ligne sous l'article : libellés des tailles
            labels = [x.strip() for x in r[i_t1:]]
            res.setdefault(ch, {'grille': [_taille(x) for x in labels if x], 'coloris': []})
            continue
        tailles = {}
        for lab, v in zip(labels, r[i_t1:]):
            v = v.strip().replace(',', '.')
            if not lab or not v:
                continue
            try:
                q = int(float(v))
            except ValueError:
                continue
            if q > 0:
                t = _taille(lab)
                tailles[t] = tailles.get(t, 0) + q
        if tailles:
            res[ch]['coloris'].append((r[1].strip(), tailles))
    return res


def lire(path):
    res = {}
    for ch, d in lire_detail(path).items():
        for _, tailles in d['coloris']:
            agg = res.setdefault(ch, {})
            for t, q in tailles.items():
                agg[t] = agg.get(t, 0) + q
    return res


if __name__ == '__main__':
    import sys
    r = lire(sys.argv[1])
    print(len(r), 'articles avec stock par taille ;', sum(sum(v.values()) for v in r.values()), 'pièces')
