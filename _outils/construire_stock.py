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
ORDRE = ['id', 'marque', 'modele', 'categorie', 'genre', 'couleur_principale', 'autres_couleurs', 'prix_final',
         'prix_catalogue', 'prix_special', 'prix_special_jusqu_au', 'prix_pack', 'disponibilite',
         'tailles_en_stock', 'tailles_en_stock_partiel', 'stock', 'stock_par_taille', 'stock_par_taille_partiel', 'pointure_systeme', 'pointure_eu', 'pointure_eu_source', 'coloris',
         'couleur_fournisseur', 'article', 'ref', 'rayon']
TEL = '+33 3 57 75 65 20'
A_SAVOIR = [
    'Stock relevé dans le logiciel de caisse du magasin à la date et à l’heure indiquées dans stock_au (relevé chaque matin du lundi au samedi, avant l’ouverture) : il a pu changer depuis. Ne jamais promettre qu’un article est encore disponible : pour confirmer la disponibilité actuelle ou faire réserver, appeler le magasin au ' + TEL + '.',
    'valable_jusqu_au = matin du prochain relevé attendu : après cette date, considérer les disponibilités comme périmées, ne plus les citer et renvoyer vers le téléphone du magasin.',
    'Réponse au client : donner le modèle, le prix au magasin (prix_final), la taille et l’heure du relevé (stock_au), sans promettre que l’article est encore en stock, et proposer d’appeler le magasin pour confirmer ou réserver.',
    'Une ligne = un article (un modèle dans un coloris). modele = nom courant du modèle (libellé du fournisseur nettoyé) ; article = libellé d’origine ; categorie = type d’article en clair (baskets, chaussures de running, claquettes, doudoune…).',
    'couleur_principale = couleur dominante en clair, déduite du libellé du fournisseur (couleur_fournisseur) ; absente quand le libellé ne permet pas de la connaître (nom de couleur commercial) : dans ce cas, ne pas deviner. autres_couleurs = couleurs secondaires reconnues. coloris = détail par couleur quand un même article existe en plusieurs couleurs.',
    'Chaussures : les tailles de tailles_en_stock sont les pointures d’origine du fournisseur ; pointure_systeme indique leur système (EU, US homme, US femme, US enfant…). pointure_eu donne la pointure européenne correspondante, seulement quand elle vient du tableau officiel de la marque (pointure_eu_source). Sans pointure_eu, ne pas convertir soi-même une pointure US ou UK : appeler le magasin.',
    'Prix TTC en euros, valables uniquement au magasin Intersport Mont-Saint-Martin (pas sur intersport.fr ni dans un autre magasin). prix_catalogue = prix catalogue du fournisseur (prix de référence). prix_final = prix payé au magasin pour cet article acheté seul, prix spécial en cours compris ; prix_special et prix_special_jusqu_au = prix spécial appliqué et dernier jour (inclus).',
    'prix_pack = prix pack sur deux articles achetés ensemble (par exemple deux jeans) : le plus cher des deux au prix catalogue, le moins cher des deux à la moitié de son prix catalogue ; prix_si_c_est_le_moins_cher_des_deux = prix de cet article s’il est le moins cher des deux ; jusqu_au = dernier jour (inclus). Un article acheté seul ne bénéficie pas du prix pack : il reste à prix_final. Non cumulable : un article déjà en prix spécial n’a pas de prix pack. Détail : https://www.intersport-longwy.fr/prix-speciaux.json',
]


# Quantités exactes dans les fichiers publics : non (mission du 31/12/2026). Avec un relevé par jour et un dépôt
# public, elles permettaient à n'importe qui de déduire les ventes quotidiennes article par article.
PUBLIER_QUANTITES = False


def sans_quantites(x):
    """Remplace les quantités par la seule liste des tailles en stock (disponibilité oui / non)."""
    def tailles(e):
        for src, dst in (('stock_par_taille', 'tailles_en_stock'),
                         ('stock_par_taille_partiel', 'tailles_en_stock_partiel')):
            if src in e:
                e[dst] = [t for t, q in e.pop(src).items() if q > 0]
    tailles(x)
    for e in x.get('coloris') or []:
        tailles(e)
    x.pop('stock', None)
    x['disponibilite'] = 'en stock au relevé'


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

    complet, detail = {}, {}
    sys.path.insert(0, ICI)
    import enrichir
    if a.tailles_csv:
        from lire_stock_tailles import lire, lire_detail
        complet = lire(a.tailles_csv)
        detail = lire_detail(a.tailles_csv)

    ps = json.load(open(os.path.join(DEPOT, 'prix-speciaux.json'), encoding='utf-8'))
    regles, annonces, notes = [], [], []
    for x in ps.get('prix_speciaux', []):
        fin = x.get('valable_jusqu_au')
        if fin and fin != 'permanent' and fin < a.aujourdhui:
            continue
        if x.get('note_stock'):  # annonce sans prix à l'article (soldes…) : note dans les fichiers du stock
            notes.append(x['note_stock'])
        if x.get('note_page'):
            annonces.append(x['note_page'])
        if 'articles' in (x.get('perimetre') or {}):  # prix spécial déjà porté article par article
            continue
        regles.append(x)

    articles, sans_prix, chaussures_ids = [], 0, set()
    for r in lignes(a.stock):
        ch = txt(r.get('Chrono'))
        q = nombre(r.get('Stk'))
        if not ch or q is None or q <= 0:
            continue
        marque, art = txt(r.get('Marque')), enrichir.reparer_accents(txt(r.get('Article')))
        if marque.upper() in EXCLURE_MARQUES or txt(r.get('Ex Univers')) == 'PUBLICITE' \
                or re.search(r'FRAIS ?DE ?PORT|FRAISPORT|ARTICLE INCONU|PSEUDO', art.upper()):
            continue
        ex = txt(r.get('Ex Univers'))
        rayon = rayons.get(ch) or (ex if ex not in ('', '.') else '')
        rayon = enrichir.reparer_accents(rayon)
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
        # données de recherche (modèle, type, couleur, pointure) : jamais de prix ni de quantité ici
        det = detail.get(ch, {})
        grille = det.get('grille', [])
        nom_chaussure = enrichir.chaussure(rayon, art, grille)
        blouson = est_blouson(rayon, art)
        mod = enrichir.modele(marque, art, bool(nom_chaussure))
        if mod:
            item['modele'] = mod
        cat = enrichir.type_article(rayon, art, nom_chaussure, blouson)
        if cat:
            item['categorie'] = cat
        coloris = det.get('coloris', [])
        if coloris:
            libelles = [c for c, _ in coloris]
            princ, autres = enrichir.couleur_fr(libelles[0])
            if len(coloris) == 1:
                if princ:
                    item['couleur_principale'] = princ
                if autres:
                    item['autres_couleurs'] = autres
                item['couleur_fournisseur'] = libelles[0]
            else:
                item['coloris'] = []
                for lib, t in coloris:
                    p2, a2 = enrichir.couleur_fr(lib)
                    e = {'couleur_fournisseur': lib}
                    if p2:
                        e['couleur_principale'] = p2
                    if a2:
                        e['autres_couleurs'] = a2
                    e['stock_par_taille'] = t
                    item['coloris'].append(e)
        if nom_chaussure:
            chaussures_ids.add(ch)
        if nom_chaussure and item.get('stock_par_taille'):
            systeme, conv, source = enrichir.pointure(marque, item['genre'], grille, item['stock_par_taille'])
            if systeme:
                item['pointure_systeme'] = systeme
            if conv:
                item['pointure_eu'] = conv
                item['pointure_eu_source'] = source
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
            if t == 'chaussures':
                ok_type = bool(nom_chaussure) and nom_chaussure not in per.get('types_exclus', [])
            else:
                ok_type = (t in (None, 'tous')) or (t in MOTS_TYPE and type_article(rayon, art, t))
            if not (ok_marque and ok_type):
                continue
            if 'coefficient' in x:  # prix spécial à l'article
                candidats.append((round(pc * x['coefficient'] + 1e-9, 2), x['id'], x.get('valable_jusqu_au')))
            else:  # prix pack, calculé sur deux articles
                packs.append(x)
        prix, regle, fin = min(candidats, key=lambda c: c[0])
        item['prix_final'] = prix
        if regle:
            item['prix_special'] = regle
            item['prix_special_jusqu_au'] = fin
        elif packs:  # non cumulable : pas de prix pack sur un article déjà en prix spécial
            item['prix_pack'] = []
            for x in packs:
                coef = next(v for k, v in x.items() if k.startswith('coefficient_'))
                item['prix_pack'].append({
                    'offre': x['id'],
                    'condition': x.get('condition_courte') or x.get('condition'),
                    'prix_si_c_est_le_moins_cher_des_deux': round(pc * coef + 1e-9, 2),
                    'jusqu_au': x.get('valable_jusqu_au'),
                    'en_magasin_uniquement': True,
                })
        articles.append(item)

    articles.sort(key=lambda x: (x['marque'], x['article'], x['id']))
    articles = [{k: x[k] for k in ORDRE if k in x} for x in articles]
    import horaires
    exc = horaires.exceptions(a.aujourdhui)
    doc = {
        'magasin': 'Intersport Mont-Saint-Martin (Longwy), Avenue de l\'Europe, Parc des Trois Frontières, 54350 Mont-Saint-Martin',
        'telephone': '+33 3 57 75 65 20',
        'horaires': 'Du lundi au samedi, 9 h – 19 h' + (' ; sauf ' + exc if exc else ''),
        'stock_au': a.stock_au,
        'mise_a_jour': a.aujourdhui,
        'valable_jusqu_au': horaires.fin_validite(a.aujourdhui),
        'annonces': annonces,
        'a_savoir': notes + A_SAVOIR + ([
            'tailles_en_stock = tailles présentes au magasin au moment du relevé (stock_au), avec la taille d’origine du fournisseur ; une taille absente = épuisée au moment du relevé. Les quantités ne sont pas publiées.',
        ] if complet else [
            'tailles_en_stock_partiel = tailles en stock au moment du relevé, parmi les seules tailles vendues depuis le 1er du mois. Une taille absente de cette liste n’est pas forcément épuisée : pour la confirmer, appeler le magasin au +33 3 57 75 65 20.',
        ]),
        'nombre_articles': len(articles),
        'articles': articles,
    }
    quantite_totale = sum(x['stock'] for x in articles)
    if not PUBLIER_QUANTITES:
        for x in articles:
            sans_quantites(x)
    with open(os.path.join(DEPOT, 'stock.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    masques = {'coloris'} | (set() if PUBLIER_QUANTITES else {'stock', 'stock_par_taille', 'stock_par_taille_partiel'})
    cols = [c for c in ORDRE if c not in masques]
    def cellule(x, c):
        v = x.get(c)
        if v is None:
            return ''
        if c == 'prix_pack':
            return ' + '.join(f"{p['offre']} ({p['condition']} ; si c'est le moins cher des deux : "
                              f"{str(p['prix_si_c_est_le_moins_cher_des_deux']).replace('.', ',')} € ; jusqu'au {p['jusqu_au']})"
                              for p in v)
        if isinstance(v, dict):
            return ' | '.join(f'{k} : {w}' for k, w in v.items())
        if isinstance(v, list):
            return ', '.join(map(str, v))
        if c in ('prix_catalogue', 'prix_final'):
            return str(v).replace('.', ',')
        return v
    with open(os.path.join(DEPOT, 'stock.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(cols)
        for x in articles:
            if x.get('coloris'):  # une ligne par couleur dans le CSV
                for e in x['coloris']:
                    y = dict(x, **{k: v for k, v in e.items()})
                    if PUBLIER_QUANTITES:
                        y['stock'] = sum(e['stock_par_taille'].values())
                    w.writerow([cellule(y, c) for c in cols])
            else:
                w.writerow([cellule(x, c) for c in cols])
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
        entete = {'magasin': doc['magasin'], 'telephone': doc['telephone'], 'horaires': doc['horaires'], 'stock_au': a.stock_au,
                  'valable_jusqu_au': doc['valable_jusqu_au'], 'a_savoir': doc['a_savoir'], 'marque': marque}
        if rayon:
            entete['univers'] = rayon if rayon != 'CHAUSSURES' else 'toutes les chaussures de la marque'
        entete['articles'] = groupe
        json.dump(entete, open(os.path.join(rep, nom), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        e = {'marque': marque, 'articles': len(groupe), 'url': base + nom}
        if rayon:
            e['univers'] = rayon
        cats = {}
        for y in groupe:
            if y.get('categorie'):
                cats[y['categorie']] = cats.get(y['categorie'], 0) + 1
        if cats:
            e['types_d_articles'] = [k for k, _ in sorted(cats.items(), key=lambda kv: -kv[1])[:5]]
        index.append(e)
    for marque, groupe in sorted(par_marque.items()):
        sm = slug(marque)
        if taille(groupe) <= 80000:
            ecrire(sm + '.json', marque, groupe)
            continue
        par_univers = {}
        for x in groupe:  # toutes les chaussures d'une marque ensemble, le reste par univers
            u = 'CHAUSSURES' if x['id'] in chaussures_ids else (x['rayon'].split(' / ')[0] or 'autres')
            par_univers.setdefault(u, []).append(x)
        for univers, g2 in sorted(par_univers.items()):
            parts = [g2]
            while any(taille(p) > 80000 for p in parts):
                parts = [q for p in parts for q in ((p[:len(p) // 2], p[len(p) // 2:]) if taille(p) > 80000 else (p,))]
            for i, p in enumerate(parts, 1):
                ecrire(f'{sm}--{slug(univers)}' + (f'-{i}' if len(parts) > 1 else '') + '.json', marque, p, univers)
    json.dump({'magasin': doc['magasin'], 'telephone': doc['telephone'], 'horaires': doc['horaires'], 'stock_au': a.stock_au,
               'mise_a_jour': a.aujourdhui, 'valable_jusqu_au': doc['valable_jusqu_au'], 'a_savoir': doc['a_savoir'] + [
                   'Le stock est découpé par marque (et, pour les grandes marques, en un fichier pour toutes les chaussures de la marque et un par univers pour le reste) : ouvrir le fichier url de la marque cherchée ; types_d_articles résume ce que contient chaque fichier. Le fichier complet est https://www.intersport-longwy.fr/stock.json (environ 4 Mo, trop long pour être lu d’un coup par la plupart des assistants).'],
               'fichiers': index}, open(os.path.join(rep, 'index.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))

    # Pages HTML du stock par marque (référencement Google, demande de Damien du 19/12/2026) :
    # stock/index.html, stock/<marque>.html, stock/autres-marques.html, stock/sitemap.xml.
    # Une erreur ici ne doit jamais empêcher la publication du stock JSON / CSV.
    try:
        import pages_html
        print('Pages HTML du stock : ' + json.dumps(pages_html.generer(DEPOT), ensure_ascii=False), file=sys.stderr)
    except Exception as ex:
        print('ATTENTION : pages HTML du stock non générées : ' + repr(ex), file=sys.stderr)

    json.dump(rayons, open(cache_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    interdit = re.compile(r'pump|stk val|pxa|marge|nego|prix_achat', re.I)
    publie = open(os.path.join(DEPOT, 'stock.json'), encoding='utf-8').read()
    assert not interdit.search(json.dumps(list(articles[0].keys()))), 'champ interdit'
    print(json.dumps({'articles': len(articles), 'quantite': quantite_totale,
                      'sans_prix': sans_prix,
                      'prix_special': sum(1 for x in articles if x.get('prix_special')),
                      'prix_pack': sum(1 for x in articles if x.get('prix_pack')),
                      'avec_tailles': sum(1 for x in articles if x.get('tailles_en_stock') or x.get('tailles_en_stock_partiel')
                                          or x.get('stock_par_taille') or x.get('stock_par_taille_partiel')),
                      'taille_json_ko': round(len(publie.encode()) / 1024)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
