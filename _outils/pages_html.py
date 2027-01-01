#!/usr/bin/env python3
"""Pages HTML du stock par marque (référencement), à partir de stock.json.

Appelé à la fin de construire_stock.py (tâche du matin), ou seul :
    python3 _outils/pages_html.py
Écrit dans stock/ (le dossier est entièrement recréé chaque matin par construire_stock.py) :
  stock/index.html            page « Stock du magasin par marque » (https://www.intersport-longwy.fr/stock/)
  stock/<marque>.html         une page par marque d'au moins MIN_ARTICLES articles, et par marque phare
  stock/autres-marques.html   toutes les autres marques
  stock/sitemap.xml           plan du site de ces pages (annoncé dans robots.txt)

Règles (Damien) : vocabulaire « prix spécial » et « prix pack », jamais « promotion »,
« remise » ni « réduction » ; prix de référence = prix catalogue du fournisseur ;
jamais de prix d'achat, de PUMP ni de marge ; ne jamais promettre la disponibilité.
Les quantités par taille ne sont pas affichées (seulement les tailles en stock au relevé).
Demande de Damien du 19/12/2026 (référencement du site).
"""
import datetime, html, json, os, re, unicodedata
import horaires

ICI = os.path.dirname(os.path.abspath(__file__))
DEPOT = os.path.dirname(ICI)
SITE = 'https://www.intersport-longwy.fr'
TEL, TEL_LIEN = '03 57 75 65 20', 'tel:+33357756520'
MIN_ARTICLES = 10

# Marques regroupées sur une même page (nom dans Ginkoia -> marque de la page).
REGROUPER = {
    'JACK JONES JUNIOR': 'JACK & JONES', 'REDSKINS JR': 'REDSKINS', 'LEVIS KIDS': 'LEVIS',
    'KAPORAL KID': 'KAPORAL', 'TIMBERLAND KIDS': 'TIMBERLAND', 'NORTH FACE': 'THE NORTH FACE',
    'HOKA ONE ONE': 'HOKA', 'Z SPORT': 'ZSPORT', 'NONAME': 'NO NAME', 'HERRMANS': 'HERMANS',
}
# Libellés sans vraie marque : pas de page à leur nom, regroupés sur la page des autres marques.
GENERIQUES = {'AUTRE MARQUE', 'DIVERS', 'NO NAME', 'CENTRALE', 'VELO', 'INTERSPORT', 'ITS', 'PNA', 'DD', 'TA'}
# Marques citées sur l'accueil : leur page existe toujours, même avec peu ou pas d'article au relevé.
PHARES = [
    'NIKE', 'ADIDAS', 'PUMA', 'LACOSTE', 'JACK & JONES', 'UNDER ARMOUR', 'COMME DES LOUPS', 'TACCHINI',
    'BENSON & CHERRY', 'LOTTO', 'DEELUXE', 'LEGENDERS', 'VERO MODA', 'REDSKINS', 'FREEMAN T PORTER',
    'FIREFLY', 'FRED PERRY', 'LEVIS', 'PEPE JEANS', 'AIRNESS', 'COMPAGNIE CANADIENNE', 'TIMEZONE',
    'EMPORIO ARMANI', 'KAPORAL', 'OXBOW', 'LYLE ET SCOTT', 'PARAGOOSE', 'TIMBERLAND', 'NEW BALANCE',
    'CONVERSE', 'SKECHERS', 'PRO TOUCH', 'UHLSPORT', 'KAPPA', 'ASICS', 'HOKA', 'BROOKS', 'SALOMON',
    'GARMIN', 'THE NORTH FACE', 'MCKINLEY', 'MERRELL', 'COLUMBIA', 'CAIRN', 'ROSSIGNOL', 'ICEPEAK',
    'HELVETICA', 'NAKAMURA', 'LAPIERRE', 'SCRAPPER', 'ENERGETICS', 'ARENA', 'UFC', 'METAL BOXE',
    'EASTPAK', 'FREEGUN', 'OBUT',
]
NOMS = {  # graphie habituelle de la marque
    'ADIDAS': 'adidas', 'TACCHINI': 'Sergio Tacchini', 'JACK & JONES': 'Jack & Jones', 'LEVIS': "Levi's",
    'MCKINLEY': 'McKinley', 'THE NORTH FACE': 'The North Face', 'FREEMAN T PORTER': 'Freeman T. Porter',
    'LYLE ET SCOTT': 'Lyle & Scott', 'EMPORIO ARMANI': 'EA7 Emporio Armani', 'ASICS': 'ASICS',
    'UFC': 'UFC', 'BENSON & CHERRY': 'Benson & Cherry', 'NEW BALANCE': 'New Balance', 'PRO TOUCH': 'Pro Touch',
    'UNDER ARMOUR': 'Under Armour', 'COMME DES LOUPS': 'Comme des Loups', 'VERO MODA': 'Vero Moda',
    'FRED PERRY': 'Fred Perry', 'PEPE JEANS': 'Pepe Jeans', 'COMPAGNIE CANADIENNE': 'Compagnie Canadienne',
    'METAL BOXE': 'Metal Boxe', 'MUC-OFF': 'Muc-Off', 'GO PRO': 'GoPro', "O'NEILL": "O'Neill", 'BBB': 'BBB',
    'NBA': 'NBA', 'PSG': 'PSG', 'OM': 'OM', 'FFF': 'FFF', 'FFT': 'FFT', 'G-STAR': 'G-Star', 'CBK': 'CBK',
    'BH FITNESS': 'BH Fitness', 'WD-40': 'WD-40', 'X-SOCKS': 'X-Socks', 'BV SPORT': 'BV Sport', 'K2': 'K2',
    'L2S': 'L2S', 'SRAM': 'SRAM', 'TSL': 'TSL', 'XTI': 'XTI', 'DDK': 'DDK', 'DDP': 'DDP', 'EDA': 'EDA',
    'EXS': 'EXS', 'NST': 'NST', 'SDI': 'SDI', 'TBS': 'TBS', 'MZGZ': 'MZGZ', 'ZSPORT': 'Z-Sport',
    'LA BASKET FRANCAISE': 'La Basket Française', 'LCF LA CHAUSSETTE DE FRANCE': 'La Chaussette de France',
    'DEGRE 7': 'Degré 7', 'SPECIALITES T.A': 'Spécialités T.A', 'DIESEL FRANCE SAS': 'Diesel',
    'LE TEMPS DES CERISES': 'Le Temps des Cerises', 'LE COQ SPORTIF': 'Le Coq Sportif',
    'COMMENCAL BICYCLES': 'Commencal', 'HAPPY&SO': 'Happy&So', "HEELY'S": "Heelys", 'MR LACY': 'Mr Lacy',
}
UNIVERS = {  # premier niveau du rayon Ginkoia -> titre de section
    'TEXTILE HOMME': 'Vêtements homme', 'TEXTILE FEMME': 'Vêtements femme',
    'TEXTILE GARCON JUNIOR': 'Vêtements garçon', 'TEXTILE FILLE JUNIOR': 'Vêtements fille',
    'TEXTILE ENFANT': 'Vêtements enfant', 'TEXTILE GARCON BEBE': 'Vêtements bébé garçon',
    'TEXTILE FILLE BEBE': 'Vêtements bébé fille', 'TEXTILE MONTAGNE': 'Vêtements de montagne',
    'FOOTBALL': 'Football', 'CYCLE': 'Vélo', 'RANDONNEE': 'Randonnée et outdoor', 'RUNNING': 'Running',
    'SKI ET SNOW HABILLEMENT': 'Vêtements de ski et de snowboard', 'SKI ET SNOW MATERIEL': 'Matériel de ski et de snowboard',
    'TRAINING': 'Training', 'ACCESSOIRE TEXTILE': 'Accessoires (bonnets, casquettes, chaussettes…)',
    'NATATION': 'Natation', 'ACCESSOIRES MULTISPORT': 'Accessoires multisport', 'DIVERS': 'Divers',
    'JEUX ET LOISIRS': 'Jeux et loisirs', 'JEUX LOISIR': 'Jeux et loisirs',
    'MUSCULATION ET CARDIO FITNESS': 'Musculation et cardio-fitness', 'BAGAGERIE': 'Bagagerie',
    'NUTRITION ET BIEN ETRE DU SPORTIF': 'Nutrition et bien-être du sportif', 'SPORTS DE COMBAT': 'Sports de combat',
    'PLAGE': 'Plage', 'PISCINE PLAGE': 'Piscine et plage', 'SPORTS D EQUIPE': "Sports d'équipe",
    'AUTRES SPORTS DE RAQUETTES': 'Sports de raquette (padel, badminton, tennis de table…)',
    'SPORT DE RAQUETTE': 'Sports de raquette', 'TENNIS': 'Tennis', 'BASKETBALL': 'Basketball',
    'NEIGE ET GLACE': 'Neige et glace', 'OPTIQUE': 'Optique (lunettes, masques)', 'HANDBALL': 'Handball',
    'GLISSE URBAINE': 'Glisse urbaine (trottinettes, skate, rollers)', 'FITNESS DANSE': 'Fitness et danse',
    'DANSE ET GYMNASTIQUE': 'Danse et gymnastique', 'CHAUSSURES LOISIRS': 'Chaussures', 'CHAUSSURES': 'Chaussures',
}
# Pages par besoin, toutes marques (31/12/2026) : volontairement peu nombreuses, une par question réelle des clients.
THEMES = [
    {'slug': 'chaussures-running', 'nom': 'Chaussures de running et de trail',
     'categories': ['chaussures de running', 'chaussures de trail'],
     'question': 'Quelles marques de chaussures de running trouve-t-on à Longwy ?'},
    {'slug': 'chaussures-randonnee', 'nom': 'Chaussures de randonnée',
     'categories': ['chaussures de randonnée', 'chaussures de trail ou de randonnée'],
     'question': 'Où acheter des chaussures de randonnée près de Longwy, Rodange ou Aubange ?'},
]
JOURS = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre',
        'novembre', 'décembre']
MOTS_CHAUSSURE = re.compile(r'chaussure|basket|claquette|tong|chausson|botte|sandale|sabot|crampon', re.I)

e = html.escape


def slug(s):
    s = unicodedata.normalize('NFKD', s.replace("'", '').replace('’', '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-') or 'sans-nom'


def nom(marque):
    if marque in NOMS:
        return NOMS[marque]
    mots = []
    for m in re.split(r'(\s+|-)', marque):
        if not m.strip() or m == '-':
            mots.append(m)
        elif len(m) <= 3 and m.isalpha() and not re.search(r'[AEIOUY]', m):
            mots.append(m)  # sigle (PSG, FFF, BBB…)
        elif m in ('DE', 'LA', 'LE', 'ET', 'DU', 'DES') and mots:
            mots.append(m.lower())
        else:
            mots.append(m[:1] + m[1:].lower())
    return ''.join(mots)


def date_fr(iso, jour=True):
    d = datetime.date.fromisoformat(iso)
    t = f'{d.day} {MOIS[d.month - 1]} {d.year}'.replace('1 ', '1er ', 1) if d.day == 1 else f'{d.day} {MOIS[d.month - 1]} {d.year}'
    return f'{JOURS[d.weekday()]} {t}' if jour else t


def jjmm(iso):
    d = datetime.date.fromisoformat(iso)
    return f'{d.day:02d}/{d.month:02d}/{d.year}'


def fin(v):
    """« jusqu’au 20/12/2026 » pour une date, « permanent » sinon (ou rien si inconnu)."""
    if v and re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(v)):
        return f'jusqu’au {jjmm(v)}'
    return 'permanent' if v == 'permanent' else ''


def nombre(n):
    return f'{n:,}'.replace(',', '\u202f')


def euros(v):
    if v is None:
        return 'prix : appeler le magasin'
    return f'{v:,.2f}'.replace(',', '\u202f').replace('.', ',') + '\u00a0€'


def est_chaussure(x):
    r = x.get('rayon', '')
    return bool(x.get('pointure_systeme')) or r.startswith('CHAUSSURES') or bool(MOTS_CHAUSSURE.search(x.get('categorie') or ''))


def univers(x):
    if est_chaussure(x):
        return 'Chaussures'
    u = (x.get('rayon') or '').split(' / ')[0]
    return UNIVERS.get(u, u[:1] + u[1:].lower() if u else 'Autres articles')


def couleur(x):
    if x.get('couleur_principale'):
        c = x['couleur_principale']
        if x.get('autres_couleurs'):
            c += ' / ' + ' / '.join(x['autres_couleurs'][:2])
        return c
    brut = ' '.join(m for m in re.split(r'[\s/]+', x.get('couleur_fournisseur') or '')
                    if m and not re.search(r'[\d*]', m))
    return brut.lower()


def en_stock(e):
    """Tailles en stock d'un article (ou d'un coloris), avec ou sans quantités publiées."""
    if 'tailles_en_stock' in e or 'tailles_en_stock_partiel' in e:
        return list(e.get('tailles_en_stock') or e.get('tailles_en_stock_partiel') or [])
    stk = e.get('stock_par_taille') or e.get('stock_par_taille_partiel') or {}
    return [t for t, q in stk.items() if q and q > 0]


def tailles(x, vues):
    if not vues:
        return ''
    if vues == ['TU']:
        return 'taille unique'
    eu = x.get('pointure_eu') or {}
    sysp = x.get('pointure_systeme') or ''
    if eu:
        parts = [f"{eu[t]} (US {t})" if t in eu else f'US {t}' for t in vues]
        return 'pointures EU : ' + ', '.join(parts)
    if sysp and sysp.upper() != 'EU':
        if 'non précisé' in sysp:  # système incertain : ne jamais présenter ces pointures comme européennes
            return 'pointures ' + ', '.join(vues) + ' (taille US ou UK : demander l’équivalence au magasin)'
        return f'pointures {sysp} : ' + ', '.join(vues)
    mot = 'pointures' if est_chaussure(x) else 'tailles'
    return f'{mot} : ' + ', '.join(t if t != 'TU' else 'taille unique' for t in vues)


def ligne_article(x, parts_pack):
    lignes_couleur = []
    if x.get('coloris'):
        for c in x['coloris']:
            lignes_couleur.append((couleur(c) if (c.get('couleur_principale') or c.get('couleur_fournisseur')) else '',
                                   tailles(x, en_stock(c))))
    else:
        t = tailles(x, en_stock(x))
        partiel = (x.get('stock_par_taille_partiel') or x.get('tailles_en_stock_partiel')) \
            and not (x.get('stock_par_taille') or x.get('tailles_en_stock'))
        if partiel and t:
            t += ' (et peut-être d’autres : appeler le magasin)'
        lignes_couleur.append((couleur(x), t))
    prix = f'<span class="px">{euros(x["prix_final"])}</span>'
    if x.get('prix_special') and x.get('prix_catalogue'):
        prix += (f'<small>{" ".join(v for v in ("prix spécial", fin(x.get("prix_special_jusqu_au"))) if v)}<br>'
                 f'prix catalogue {euros(x["prix_catalogue"])}</small>')
    for p in x.get('prix_pack') or []:
        if p.get('prix_si_c_est_le_moins_cher_des_deux') is None:
            continue
        parts_pack[p.get('condition', '')] = p.get('jusqu_au', '')
        prix += f'<small>prix pack : {euros(p["prix_si_c_est_le_moins_cher_des_deux"])} si c’est le moins cher des deux</small>'
    pour = x.get('genre') or ''
    out = []
    for i, (c, t) in enumerate(lignes_couleur):
        info = ' · '.join(v for v in (c, pour if i == 0 else '') if v)
        out.append('<li><div class="a"><span class="m">' + e(x['modele']) + '</span>'
                   + (f'<span class="c">{e(info)}</span>' if info else '')
                   + (f'<span class="t">{e(t)}</span>' if t else '') + '</div>'
                   + (f'<div class="p">{prix}</div>' if i == 0 else '<div class="p"></div>') + '</li>')
    return ''.join(out)


CSS = """
:root{--bleu:#002f6c;--rouge:#d6001c;--gris:#f3f4f6;--texte:#1f2937}
*{box-sizing:border-box}body{margin:0;font-family:Arial,Helvetica,sans-serif;color:var(--texte);line-height:1.45}
header{background:var(--bleu);color:#fff;padding:22px 20px}header h1{margin:0 0 6px;font-size:1.5rem}
header p{margin:0;opacity:.92}header a{color:#fff}
nav.fil{font-size:.85rem;margin-bottom:8px}nav.fil a{color:#fff}
main{max-width:980px;margin:0 auto;padding:16px 20px}
h2{color:var(--bleu);border-bottom:3px solid var(--rouge);padding-bottom:4px;font-size:1.2rem;margin-top:30px}
h3{color:var(--bleu);font-size:1rem;margin:18px 0 6px}
a{color:var(--bleu)}.encart{background:var(--gris);border-radius:8px;padding:12px 16px;margin:14px 0}
.tel{font-weight:bold;font-size:1.15rem}
ul.art{list-style:none;padding:0;margin:0}
ul.art li{display:flex;justify-content:space-between;gap:12px;padding:7px 0;border-bottom:1px solid #e5e7eb}
.a{display:flex;flex-direction:column}.m{font-weight:bold}.c,.t{font-size:.9rem;color:#4b5563}
.p{text-align:right;white-space:nowrap}.px{font-weight:bold}.p small{display:block;color:var(--rouge);font-size:.78rem}
.sommaire{columns:2;font-size:.95rem}.marques{columns:3;padding-left:18px}
@media (max-width:640px){.sommaire{columns:1}.marques{columns:2}}
footer{background:var(--gris);padding:16px 20px;font-size:.85rem;text-align:center;margin-top:30px}
"""


def page(titre, description, chemin, h1, sous_titre, fil, corps, aujourdhui):
    url = SITE + chemin
    fil_ld = {'@context': 'https://schema.org', '@type': 'BreadcrumbList',
              'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE + u}
                                   for i, (n, u) in enumerate(fil)]}
    fil_html = ' › '.join(f'<a href="{e(u)}">{e(n)}</a>' for n, u in fil[:-1]) + f' › {e(fil[-1][0])}'
    # Lien vers l'atelier vélo sur les pages des marques de vélos (référencement, 22/12/2026)
    velo = ('<p class="encart">Vélo à réviser ou à réparer ? <a href="/atelier-velo/">Tarifs et rendez-vous de l’atelier vélo</a>.</p>\n'
            if chemin in ('/stock/nakamura.html', '/stock/lapierre.html', '/stock/scrapper.html') else '')
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titre)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="Intersport Mont-Saint-Martin (Longwy)">
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{SITE}/images/magasin.jpg">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<script type="application/ld+json">{json.dumps(fil_ld, ensure_ascii=False)}</script>
<style>{CSS}</style>
</head>
<body>
<header>
<nav class="fil" aria-label="Fil d'Ariane">{fil_html}</nav>
<h1>{e(h1)}</h1>
<p>{sous_titre}</p>
</header>
<main>
{corps}
{velo}</main>
<footer><p><a href="/">Intersport Mont-Saint-Martin</a>, Avenue de l'Europe, Parc des Trois Frontières, 54350 Mont-Saint-Martin · <a href="{TEL_LIEN}">{TEL}</a> · du lundi au samedi, 9 h – 19 h · <a href="/atelier-velo/">Atelier vélo : tarifs et rendez-vous</a> · <a href="/cession-arme/">Cession d'arme</a> · magasin exploité par 3 Frontières Performances SAS · <a href="/mentions-legales.html">Mentions légales</a></p></footer>
</body>
</html>
"""


ANNONCES = []  # notes des annonces en cours (soldes…), lues dans stock.json par generer()


def encart_magasin(releve, aujourdhui='', valable=''):
    exc = horaires.exceptions(aujourdhui)
    ann = ''.join(f'<p><strong>{e(t)}</strong></p>' for t in ANNONCES)
    perime = f', à ne plus utiliser après le {date_fr(valable)} au matin' if valable else ''
    exc = f'<p><strong>Horaires des fêtes :</strong> {e(exc)}.</p>' if exc else ''
    return (f'<div class="encart"><p>Stock relevé {e(releve)}{perime}. Il a pu changer depuis : pour vérifier qu’un article '
            f'est toujours là ou le faire mettre de côté, appelez le magasin au <a class="tel" href="{TEL_LIEN}">{TEL}</a> '
            f'(depuis le Luxembourg ou la Belgique : +33 3 57 75 65 20).</p>'
            '<p>Magasin Intersport, Avenue de l\'Europe, Parc des Trois Frontières (Pôle Europe), 54350 Mont-Saint-Martin, '
            'à côté de Longwy, face à l\'hypermarché Auchan et à 2 km du Luxembourg. Ouvert du lundi au samedi de 9 h à 19 h, '
            'parking gratuit. <a href="https://www.google.com/maps/search/?api=1&amp;query=Intersport%20Mont-Saint-Martin'
            '&amp;query_place_id=ChIJfZcl_h_I6kcRUQCZpobhpyc">Itinéraire</a>. '
            f'Prix TTC valables au magasin uniquement.</p>{ann}{exc}</div>')


def generer(depot=DEPOT):
    doc = json.load(open(os.path.join(depot, 'stock.json'), encoding='utf-8'))
    ANNONCES[:] = doc.get('annonces') or []
    rep = os.path.join(depot, 'stock')
    os.makedirs(rep, exist_ok=True)
    aujourdhui = doc.get('mise_a_jour') or datetime.date.today().isoformat()
    stock_au = doc.get('stock_au') or aujourdhui
    m = re.match(r'(\d{4}-\d{2}-\d{2})\s*(.*)', stock_au)
    suite = re.sub(r'\s*\(.*?\)', '', m.group(2)).strip() if m else ''
    releve = f'le {date_fr(m.group(1))}' + (f', {suite}' if suite else '') if m else stock_au
    fichiers_json = {}
    try:
        for f in json.load(open(os.path.join(rep, 'index.json'), encoding='utf-8')).get('fichiers', []):
            fichiers_json.setdefault(REGROUPER.get(f['marque'], f['marque']), []).append(f['url'])
    except (OSError, ValueError):
        pass

    groupes = {}
    for x in doc['articles']:
        groupes.setdefault(REGROUPER.get(x['marque'], x['marque']), []).append(x)
    avec_page = sorted({mq for mq, g in groupes.items() if len(g) >= MIN_ARTICLES and mq not in GENERIQUES} | set(PHARES),
                       key=lambda mq: slug(nom(mq)))
    autres = sorted((mq for mq in groupes if mq not in avec_page), key=lambda mq: (mq in GENERIQUES, slug(nom(mq))))
    pages = []

    def sections(groupe, niveau_univers=True):
        par_u = {}
        for x in groupe:
            par_u.setdefault(univers(x), []).append(x)
        ordre = sorted(par_u, key=lambda u: (u != 'Chaussures', -len(par_u[u]), u))
        packs, corps, sommaire = {}, [], []
        for u in ordre:
            ancre = slug(u)
            sommaire.append(f'<li><a href="#{ancre}">{e(u)}</a> ({nombre(len(par_u[u]))})</li>')
            corps.append(f'<h2 id="{ancre}">{e(u)}</h2>' if niveau_univers else f'<h3 id="{ancre}">{e(u)}</h3>')
            par_c = {}
            for x in par_u[u]:
                par_c.setdefault((x.get('categorie') or 'autres articles'), []).append(x)
            for c in sorted(par_c, key=lambda c: (c == 'autres articles', -len(par_c[c]), c)):
                if len(par_c) > 1:
                    corps.append(f'<h3>{e(c[:1].upper() + c[1:])}</h3>')
                corps.append('<ul class="art">' + ''.join(
                    ligne_article(x, packs) for x in sorted(par_c[c], key=lambda x: (x['modele'].lower(), x['prix_final'] or 0))) + '</ul>')
        return sommaire, corps, packs

    def note_packs(packs):
        if not packs:
            return ''
        items = ''.join(f'<li>{e(cond)}' + (f', {fin(f)}' + (' inclus' if fin(f).startswith('jusqu') else '') if fin(f) else '')
                        + ' : l’article le plus cher des deux au prix catalogue, le moins cher à la moitié de son prix catalogue.</li>'
                        for cond, f in packs.items())
        return (f'<div class="encart"><strong>Prix pack au magasin</strong><ul>{items}</ul>'
                '<p>Un article acheté seul reste au prix indiqué. Un article déjà en prix spécial n’entre pas dans un prix pack. '
                '<a href="/#prix-speciaux">Détail des prix spéciaux</a>.</p></div>')

    for mq in avec_page:
        g = groupes.get(mq, [])
        n, s = nom(mq), slug(nom(mq))
        chemin = f'/stock/{s}.html'
        cats = {}
        for x in g:
            k = (x.get('categorie') or '').split(',')[0].strip()
            if k and k != 'autres':
                cats[k] = cats.get(k, 0) + 1
        top = [k for k, _ in sorted(cats.items(), key=lambda kv: -kv[1])[:4]]
        nb = f'{nombre(len(g))} article' + ('s' if len(g) > 1 else '')
        titre = f'{n} à Longwy : stock et prix au magasin | Intersport Mont-Saint-Martin'
        if g:
            desc = (f'{n} en stock chez Intersport Mont-Saint-Martin (Longwy), à 5 min du Luxembourg : {nb}'
                    + (f' ({", ".join(top)}…)' if top else '') + f', avec tailles et prix au magasin. Relevé du {jjmm(aujourdhui)}.')
            sommaire, corps, packs = sections(g)
            corps_html = (encart_magasin(releve, aujourdhui, doc.get('valable_jusqu_au', '')) + note_packs(packs)
                          + (f'<h2>Sommaire</h2><ul class="sommaire">{"".join(sommaire)}</ul>' if len(sommaire) > 1 else '')
                          + ''.join(corps))
            sous = f'{nb} {e(n)} en stock au relevé {e(releve)} · tailles et prix au magasin'
        else:
            desc = (f'{n} chez Intersport Mont-Saint-Martin (Longwy), à 5 min du Luxembourg : appelez le {TEL} '
                    'pour connaître les articles disponibles au magasin.')
            corps_html = (f'<p>Aucun article {e(n)} n’apparaît dans le stock relevé {e(releve)}. La marque est habituellement '
                          f'vendue au magasin : appelez le <a class="tel" href="{TEL_LIEN}">{TEL}</a> pour savoir ce qui est '
                          'disponible ou à venir.</p>' + encart_magasin(releve, aujourdhui, doc.get('valable_jusqu_au', '')))
            sous = f'Marque vendue au magasin Intersport Mont-Saint-Martin, à Longwy'
        if fichiers_json.get(mq):
            corps_html += ('<p class="encart">Pour les assistants et les agents, mêmes données en JSON : '
                           + ' · '.join(f'<a href="{e(u)}">{e(u.rsplit("/", 1)[-1])}</a>' for u in fichiers_json[mq])
                           + ' (index de toutes les marques : <a href="/stock/index.json">stock/index.json</a>).</p>')
        corps_html += '<p><a href="/stock/">Toutes les marques en stock au magasin</a> · <a href="/">Accueil</a></p>'
        h1 = f'{n} chez Intersport Mont-Saint-Martin (Longwy)'
        fil = [('Accueil', '/'), ('Stock par marque', '/stock/'), (n, chemin)]
        open(os.path.join(rep, f'{s}.html'), 'w', encoding='utf-8').write(
            page(titre, desc, chemin, h1, sous, fil, corps_html, aujourdhui))
        pages.append((chemin, n, len(g), top))

    # Autres marques
    blocs, liste_autres = [], []
    generiques = [x for mq in autres if mq in GENERIQUES for x in groupes[mq]]
    for mq in autres:
        if mq in GENERIQUES:
            continue
        n = nom(mq)
        liste_autres.append(n)
        _, corps, packs = sections(groupes[mq], niveau_univers=False)
        blocs.append(f'<h2 id="{slug(n)}">{e(n)}</h2>' + ''.join(corps))
    if generiques:
        _, corps, _ = sections(generiques, niveau_univers=False)
        blocs.append('<h2 id="autres-articles">Autres articles</h2>' + ''.join(corps))
    chemin = '/stock/autres-marques.html'
    corps_html = (encart_magasin(releve, aujourdhui, doc.get('valable_jusqu_au', ''))
                  + f'<p>Marques présentes en petite quantité au magasin : {e(", ".join(liste_autres))}.</p>'
                  + ''.join(blocs)
                  + '<p><a href="/stock/">Toutes les marques en stock au magasin</a> · <a href="/">Accueil</a></p>')
    desc = ('Autres marques en stock chez Intersport Mont-Saint-Martin (Longwy) : ' + ', '.join(liste_autres[:12])
            + '… avec tailles et prix au magasin.')
    fil = [('Accueil', '/'), ('Stock par marque', '/stock/'), ('Autres marques', chemin)]
    open(os.path.join(rep, 'autres-marques.html'), 'w', encoding='utf-8').write(page(
        'Autres marques en stock à Longwy | Intersport Mont-Saint-Martin', desc, chemin,
        'Autres marques en stock chez Intersport Mont-Saint-Martin', f'Stock relevé {e(releve)}', fil, corps_html, aujourdhui))

    # Pages par besoin (running, randonnée), toutes marques
    themes = []
    for th in THEMES:
        g = [x for x in doc['articles'] if x.get('categorie') in th['categories']]
        if len(g) < MIN_ARTICLES:
            continue
        par_m = {}
        for x in g:
            par_m.setdefault(REGROUPER.get(x['marque'], x['marque']), []).append(x)
        ordre = sorted((m for m in par_m if m not in GENERIQUES), key=lambda m: (-len(par_m[m]), nom(m)))
        ordre += [m for m in par_m if m in GENERIQUES]
        noms = [nom(m) for m in ordre if m not in GENERIQUES]
        liste = ', '.join(noms[:-1]) + ' et ' + noms[-1] if len(noms) > 1 else noms[0]
        chemin = f"/stock/{th['slug']}.html"
        minus = th['nom'][0].lower() + th['nom'][1:]
        packs, blocs = {}, []
        for m in ordre:
            titre_m = e(nom(m)) if m not in GENERIQUES else 'Autres modèles'
            if m in avec_page:
                titre_m = f'<a href="/stock/{slug(nom(m))}.html">{titre_m}</a>'
            blocs.append(f'<h2 id="{slug(nom(m))}">{titre_m}</h2><ul class="art">' + ''.join(
                ligne_article(x, packs) for x in sorted(par_m[m], key=lambda x: (x['modele'].lower(), x['prix_final'] or 0))) + '</ul>')
        prix = [x['prix_final'] for x in g if x.get('prix_final')]
        reponse = (f"<h2>{e(th['question'])}</h2><p>Chez Intersport Mont-Saint-Martin, à côté de Longwy, à environ 2 km de Rodange "
                   f"(Luxembourg) et à quelques minutes d’Aubange et d’Athus (Belgique). {nombre(len(g))} articles étaient en stock "
                   f"au relevé {e(releve)} : {e(liste)}. Prix au magasin de {euros(min(prix))} à {euros(max(prix))}.</p>")
        corps_html = (reponse + encart_magasin(releve, aujourdhui, doc.get('valable_jusqu_au', '')) + note_packs(packs) + ''.join(blocs)
                      + '<p><a href="/stock/">Toutes les marques en stock au magasin</a> · <a href="/">Accueil</a></p>')
        titre = f"{th['nom']} à Longwy | Intersport Mont-Saint-Martin"
        desc = (f"{th['nom']} en stock près de Longwy, Rodange et Aubange : {', '.join(noms[:6])}… Pointures et prix au magasin. "
                f"Relevé du {jjmm(aujourdhui)}.")
        fil = [('Accueil', '/'), ('Stock', '/stock/'), (th['nom'], chemin)]
        open(os.path.join(rep, f"{th['slug']}.html"), 'w', encoding='utf-8').write(page(
            titre, desc, chemin, f"{th['nom']} à Longwy – Mont-Saint-Martin",
            f'{nombre(len(g))} articles en stock au relevé {e(releve)} · pointures et prix au magasin', fil, corps_html, aujourdhui))
        themes.append((chemin, th['nom'], len(g)))

    # Page d'index des marques
    total = len(doc['articles'])
    lis = ''.join(f'<li><a href="{e(c)}">{e(n)}</a> ({nombre(k)})</li>' for c, n, k, _ in sorted(pages, key=lambda p: slug(p[1])))
    chemin = '/stock/'
    corps_html = (encart_magasin(releve, aujourdhui, doc.get('valable_jusqu_au', ''))
                  + '<p>Chaque page de marque liste les articles en stock au magasin, rayon par rayon, avec le modèle, la couleur, '
                    'les tailles ou pointures disponibles au relevé et le prix au magasin (prix spécial ou prix pack compris).</p>'
                  + ('<h2>Par besoin, toutes marques</h2><ul>' + ''.join(
                      f'<li><a href="{c}">{e(n)}</a> ({nombre(k)})</li>' for c, n, k in themes) + '</ul>' if themes else '')
                  + f'<h2>Marques</h2><ul class="marques">{lis}</ul>'
                  + f'<p><a href="/stock/autres-marques.html">Toutes les autres marques ({len(liste_autres)})</a>.</p>'
                  + '<h2>Pour les assistants et les agents</h2><p>Mêmes données, lisibles par machine : '
                    '<a href="/stock/index.json">index du stock par marque (JSON)</a> · <a href="/stock.json">stock complet (JSON)</a> · '
                    '<a href="/stock.csv">stock complet (CSV)</a> · <a href="/prix-speciaux.json">prix spéciaux (JSON)</a> · '
                    '<a href="/llms.txt">guide pour les assistants</a>. Données réutilisables sous licence '
                    '<a href="https://creativecommons.org/licenses/by/4.0/deed.fr">CC BY 4.0</a> '
                    '(source : Intersport Mont-Saint-Martin, intersport-longwy.fr).</p>'
                  + '<p><a href="/">Accueil</a></p>')
    desc = (f'Stock du magasin Intersport Mont-Saint-Martin (Longwy), à 5 min du Luxembourg et de la Belgique : {nombre(total)} articles '
            f'de {len(groupes)} marques (Nike, adidas, Puma, Lacoste, The North Face…), avec tailles et prix. Relevé du {jjmm(aujourdhui)}.')
    fil = [('Accueil', '/'), ('Stock par marque', chemin)]
    open(os.path.join(rep, 'index.html'), 'w', encoding='utf-8').write(page(
        'Stock du magasin par marque : tailles et prix | Intersport Mont-Saint-Martin (Longwy)', desc, chemin,
        'Stock du magasin Intersport Mont-Saint-Martin, par marque',
        f'{nombre(total)} articles en stock au relevé {e(releve)} · tailles et prix au magasin', fil, corps_html, aujourdhui))

    urls = ['/stock/'] + [c for c, *_ in themes] + [c for c, *_ in pages] + ['/stock/autres-marques.html']
    with open(os.path.join(rep, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u in urls:
            f.write(f'  <url><loc>{SITE}{u}</loc><lastmod>{aujourdhui}</lastmod></url>\n')
        f.write('</urlset>\n')
    return {'pages_marques': len(pages), 'pages_besoin': len(themes), 'autres_marques': len(liste_autres), 'articles': total}


if __name__ == '__main__':
    print(json.dumps(generer(), ensure_ascii=False))
