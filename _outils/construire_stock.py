#!/usr/bin/env python3
"""Construit stock.json et stock.csv (stock du magasin pour les assistants IA).

Entrées (fichiers Excel exportés de Ginkoia, rangés dans Drive > sauvegarde ginkoia) :
  --stock    export « état du stock » du soir (Dbg_Stk*.xlsx), une ligne par modèle-coloris
  --tarif    un ou plusieurs exports du tarif de vente GENERAL (colonnes Chrono, PV Mag)
  --oc       export de l'OC magasin « Alignement Prix » (colonnes Chrono, Tarif OC)
  --ventes   journaux des ventes récents (pour le rayon : Univers / Famille / Sous-Famille)
Fichiers du dépôt :
  _outils/rayons.json   cache chrono -> rayon (complété à chaque passage)
  prix-speciaux.json    prix spéciaux en cours (formules appliquées article par article)

Règles :
  - jamais de prix d'achat, de PUMP, de valeur de stock ni de marge dans les fichiers publiés ;
  - vocabulaire de Damien : « prix spécial », prix de référence = prix catalogue du fournisseur ;
  - un seul prix spécial par article (le prix final retenu est le plus bas des prix possibles).
"""
import argparse, csv, datetime, json, os, re, sys
import openpyxl

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.dirname(ICI)

MOTS_TYPE = {  # type_article de prix-speciaux.json -> mots cherchés dans le rayon puis le libellé
    'blouson': (['BLOUSON'], [r'\bBLOUSON']),
    'jean': (['JEAN'], [r'\bJEANS?\b']),
    'chaussures': (['CHAUSSURE'], []),
}
EXCLURE_MARQUES = {'', 'SUPERGROUP'}


def txt(v):
    return ('' if v is None else str(v)).strip()


def lignes(path, entete_ligne=0):
    ws = openpyxl.load_workbook(path, read_only=True).worksheets[0]
    it = ws.iter_rows(values_only=True)
    for _ in range(entete_ligne):
        next(it)
    h = [txt(x) for x in next(it)]
    for r in it:
        if r:
            yield dict(zip(h, r))


def nombre(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def est_blouson(rayon, article):
    """Blousons, doudounes et parkas (règle de Damien du 15/12/2026), jamais les vestes de survêtement
    ni les coupe-vent."""
    r, a = rayon.upper(), article.upper()
    if re.search(r'COUPE-VENT|COUPE VENT|WINDRUNNER|WINDBREAKER|TRACK|\bTT\b|ANTHEM|SURVET', a):
        return False
    if re.search(r'\bBLOUSON|DOUDOUNE|\bPARKA|PUFFER|PADDED (JACKET|HOOD|COAT|VEST)|DOWN JACKET', a):
        return True
    if r.split(' / ')[0] in ('FOOTBALL', 'BASKETBALL', 'TRAINING', 'RUNNING', 'HANDBALL', 'RUGBY', 'VOLLEYBALL'):
        return False  # « blousons » des sports collectifs = vestes de survêtement ou d'avant-match
    familles = r.split(' / ')[1:]  # famille et sous-famille seulement
    return any(re.search(r'BLOUSON|DOUDOUNE|PARKA', f) for f in familles)


def type_article(rayon, article, t):
    if t == 'blouson':
        return est_blouson(rayon, article)
    mots_rayon, motifs_libelle = MOTS_TYPE[t]
    r = rayon.upper()
    if any(m in r for m in mots_rayon):
        return True
    # libellé seulement si le rayon est inconnu ou très général
    if '/' not in rayon:
        return any(re.search(p, article.upper()) for p in motifs_libelle)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stock', required=True)
    ap.add_argument('--tarif', nargs='+', required=True)
    ap.add_argument('--oc', default=None)
    ap.add_argument('--ventes', nargs='*', default=[])
    ap.add_argument('--tailles', default=None,
                    help="journal des ventes du mois en cours, exporté le même soir que le stock : sa colonne Stk donne le stock de chaque taille vendue")
    ap.add_argument('--tailles-csv', default=None,
                    help="export Ginkoia « État du stock détaillé » enregistré en CSV : stock complet par taille")
    ap.add_argument('--stock-au', required=True, help='ex. "2026-12-14 au soir"')
    ap.add_argument('--aujourdhui', default=datetime.date.today().isoformat())
    a = ap.parse_args()

    tarif = {}
    for f in a.tarif:
        for r in lignes(f):
            ch, p = txt(r.get('Chrono')), nombre(r.get('PV Mag'))
            if ch and p is not None:
                tarif[ch] = p
    align = {}
    if a.oc:
        for r in lignes(a.oc, entete_ligne=1):
            ch, p = txt(r.get('Chrono')), nombre(r.get('Tarif OC'))
            if ch and p is not None:
                align[ch] = p

    cache_path = os.path.join(ICI, 'rayons.json')
    rayons = json.load(open(cache_path, encoding='utf-8')) if os.path.exists(cache_path) else {}
    for f in sorted(a.ventes):
        for r in lignes(f):
            ch = txt(r.get('Chrono'))
            if not ch or not r.get('Date'):
                continue
            parts = [txt(r.get(k)) for k in ('Univers', 'Famille', 'Sous-Famille')]
            ray = ' / '.join(p for p in parts if p and p != '.')
            if ray:
                rayons[ch] = ray

    tailles = {}
    if a.tailles:
        for r in lignes(a.tailles):
            ch, t, q = txt(r.get('Chrono')), txt(r.get('Taille')), nombre(r.get('Stk'))
            if not ch or not t or not r.get('Date') or q is None:
                continue
            m = re.match(r'^(\d{2})(\d)/(\d)$', t)  # 391/3 -> 39 1/3
            if m:
                t = f'{m.group(1)} {m.group(2)}/{m.group(3)}'
            tailles.setdefault(ch, {})[t] = max(int(q), 0)

    complet = {}
    if a.tailles_csv:
        sys.path.insert(0, ICI)
        from lire_stock_tailles import lire
        complet = lire(a.tailles_csv)

    ps = json.load(open(os.path.join(DEPOT, 'prix-speciaux.json'), encoding='utf-8'))
    regles = []
    for x in ps.get('prix_speciaux', []):
        fin = x.get('valable_jusqu_au')
        if fin and fin != 'permanent' and fin < a.aujourdhui:
            continue
        if 'articles' in (x.get('perimetre') or {}):  # prix spécial déjà porté article par article
            continue
        regles.append(x)

    articles, sans_prix = [], 0
    for r in lignes(a.stock):
        ch = txt(r.get('Chrono'))
        q = nombre(r.get('Stk'))
        if not ch or q is None or q <= 0:
            continue
        marque, art = txt(r.get('Marque')), txt(r.get('Article'))
        if marque.upper() in EXCLURE_MARQUES or txt(r.get('Ex Univers')) == 'PUBLICITE' \
                or re.search(r'FRAIS ?DE ?PORT|FRAISPORT|ARTICLE INCONU|PSEUDO', art.upper()):
            continue
        ex = txt(r.get('Ex Univers'))
        rayon = rayons.get(ch) or (ex if ex not in ('', '.') else '')
        pc = tarif.get(ch)
        item = {'id': ch, 'ref': txt(r.get('Référence')), 'marque': marque, 'article': art,
                'genre': txt(r.get('Genre')), 'rayon': rayon, 'stock': int(q),
                'prix_catalogue': pc}
        if complet:
            if ch in complet:
                item['stock_par_taille'] = complet[ch]
                item['stock'] = sum(complet[ch].values())
            elif ch in tailles:
                item['stock_par_taille_partiel'] = tailles[ch]
        elif ch in tailles:
            item['stock_par_taille_partiel'] = tailles[ch]
        if item['stock'] <= 0:
            continue
        if pc is None:
            sans_prix += 1
            item['prix_final'] = None
            articles.append(item)
            continue
        candidats = [(pc, None, None)]
        if ch in align and align[ch] < pc:
            candidats.append((align[ch], 'prix-magasin-permanent', 'permanent'))
        packs = []
        for x in regles:
            per = x.get('perimetre', {})
            ok_marque = ('marque' not in per) or per['marque'].upper() == marque.upper()
            t = per.get('type_article')
            ok_type = (t in (None, 'tous')) or (t in MOTS_TYPE and type_article(rayon, art, t))
            if not (ok_marque and ok_type):
                continue
            if 'coefficient' in x:  # prix spécial à l'article
                candidats.append((round(pc * x['coefficient'] + 1e-9, 2), x['id'], x.get('valable_jusqu_au')))
            else:  # prix pack, calculé sur deux articles
                packs.append(x['id'])
        prix, regle, fin = min(candidats, key=lambda c: c[0])
        item['prix_final'] = prix
        if regle:
            item['prix_special'] = regle
            item['prix_special_jusqu_au'] = fin
        if packs:
            item['prix_pack'] = packs
        articles.append(item)

    articles.sort(key=lambda x: (x['marque'], x['article'], x['id']))
    doc = {
        'magasin': 'Intersport Mont-Saint-Martin (Longwy), Avenue de l\'Europe, Parc des Trois Frontières, 54350 Mont-Saint-Martin',
        'telephone': '+33 3 57 75 65 20',
        'horaires': 'Du lundi au samedi, 9 h – 19 h',
        'stock_au': a.stock_au,
        'mise_a_jour': a.aujourdhui,
        'a_savoir': [
            'Stock relevé au moment indiqué dans stock_au : il a pu changer depuis.',
            'Une ligne = un modèle dans un coloris, toutes tailles confondues. Pour une taille précise, appeler le magasin.',
            'Prix TTC en euros. prix_catalogue = prix catalogue du fournisseur (prix de référence). prix_final = prix payé au magasin pour un article, prix spécial en cours compris.',
            'Un seul prix spécial par article. prix_pack = article concerné par un prix pack sur deux articles achetés ensemble (le moins cher des deux au prix catalogue × 0,50) : détail dans https://www.intersport-longwy.fr/prix-speciaux.json.',
            'Prix valables uniquement au magasin Intersport Mont-Saint-Martin (pas sur intersport.fr).',
        ] + ([
            'stock_par_taille = stock de chaque taille disponible au moment du relevé (une taille absente = épuisée). Pour réserver ou faire mettre de côté, appeler le magasin au +33 3 57 75 65 20.',
        ] if complet else [
            'stock_par_taille_partiel = stock exact, le même soir, des seules tailles vendues depuis le 1er du mois (0 = taille épuisée). Une taille absente de cette liste n’est pas forcément épuisée : pour la confirmer, appeler le magasin au +33 3 57 75 65 20.',
        ]),
        'nombre_articles': len(articles),
        'articles': articles,
    }
    with open(os.path.join(DEPOT, 'stock.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    cols = ['id', 'ref', 'marque', 'article', 'genre', 'rayon', 'stock', 'prix_catalogue', 'prix_final',
            'prix_special', 'prix_special_jusqu_au', 'prix_pack', 'stock_par_taille', 'stock_par_taille_partiel']
    with open(os.path.join(DEPOT, 'stock.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(cols)
        for x in articles:
            w.writerow([' + '.join(x[c]) if c == 'prix_pack' and c in x else
                        ' | '.join(f'{k} : {v}' for k, v in x[c].items()) if c in ('stock_par_taille', 'stock_par_taille_partiel') and c in x else
                        (str(x[c]).replace('.', ',') if c in ('prix_catalogue', 'prix_final') and x.get(c) is not None else x.get(c, ''))
                        for c in cols])
    # Découpage par marque (puis par univers) : les lecteurs des assistants IA coupent souvent
    # une page vers 100 000 caractères ; chaque fichier reste sous ~80 Ko.
    import shutil, unicodedata
    def slug(s):
        s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
        return re.sub(r'[^a-z0-9]+', '-', s).strip('-') or 'sans-nom'
    def taille(v):
        return len(json.dumps(v, ensure_ascii=False, separators=(',', ':')).encode())
    rep = os.path.join(DEPOT, 'stock')
    shutil.rmtree(rep, ignore_errors=True)
    os.makedirs(rep)
    par_marque = {}
    for x in articles:
        par_marque.setdefault(x['marque'], []).append(x)
    index, base = [], 'https://www.intersport-longwy.fr/stock/'
    def ecrire(nom, marque, groupe, rayon=None):
        entete = {'magasin': doc['magasin'], 'telephone': doc['telephone'], 'stock_au': a.stock_au,
                  'a_savoir': doc['a_savoir'], 'marque': marque}
        if rayon:
            entete['univers'] = rayon
        entete['articles'] = groupe
        json.dump(entete, open(os.path.join(rep, nom), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        e = {'marque': marque, 'articles': len(groupe), 'quantite': sum(y['stock'] for y in groupe), 'url': base + nom}
        if rayon:
            e['univers'] = rayon
        index.append(e)
    for marque, groupe in sorted(par_marque.items()):
        sm = slug(marque)
        if taille(groupe) <= 80000:
            ecrire(sm + '.json', marque, groupe)
            continue
        par_univers = {}
        for x in groupe:
            par_univers.setdefault((x['rayon'].split(' / ')[0] or 'autres'), []).append(x)
        for univers, g2 in sorted(par_univers.items()):
            parts = [g2]
            while any(taille(p) > 80000 for p in parts):
                parts = [q for p in parts for q in ((p[:len(p) // 2], p[len(p) // 2:]) if taille(p) > 80000 else (p,))]
            for i, p in enumerate(parts, 1):
                ecrire(f'{sm}--{slug(univers)}' + (f'-{i}' if len(parts) > 1 else '') + '.json', marque, p, univers)
    json.dump({'magasin': doc['magasin'], 'telephone': doc['telephone'], 'stock_au': a.stock_au,
               'mise_a_jour': a.aujourdhui, 'a_savoir': doc['a_savoir'] + [
                   'Le stock est découpé par marque (et par univers pour les grandes marques) : ouvrir le fichier url de la marque cherchée. Le fichier complet est https://www.intersport-longwy.fr/stock.json (environ 2 Mo).'],
               'fichiers': index}, open(os.path.join(rep, 'index.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=0)

    json.dump(rayons, open(cache_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    interdit = re.compile(r'pump|stk val|pxa|marge|nego|prix_achat', re.I)
    publie = open(os.path.join(DEPOT, 'stock.json'), encoding='utf-8').read()
    assert not interdit.search(json.dumps(list(articles[0].keys()))), 'champ interdit'
    print(json.dumps({'articles': len(articles), 'quantite': sum(x['stock'] for x in articles),
                      'sans_prix': sans_prix,
                      'prix_special': sum(1 for x in articles if x.get('prix_special')),
                      'prix_pack': sum(1 for x in articles if x.get('prix_pack')),
                      'avec_tailles': sum(1 for x in articles if x.get('stock_par_taille') or x.get('stock_par_taille_partiel')),
                      'taille_json_ko': round(len(publie.encode()) / 1024)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
