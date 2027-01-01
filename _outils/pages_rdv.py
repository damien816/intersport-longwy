#!/usr/bin/env python3
"""Pages « atelier vélo » et « cession d'arme », avec prise de rendez-vous (demande de Damien du 22/12/2026).

Source unique des prix : FORFAITS et REPARATIONS ci-dessous (affiches d'Eugenia du 05/12/2026, puis ses réponses du 26/12/2026, prix TTC).
Écrit atelier-velo/index.html, atelier-velo/tarifs.json, cession-arme/index.html et openapi.json.
Les horaires libres et les réservations viennent du script Google du standard (voir README).
Relancer après tout changement : python3 _outils/pages_rdv.py
"""
import html
import json
import pathlib

RACINE = pathlib.Path(__file__).resolve().parent.parent
SITE = 'https://www.intersport-longwy.fr'
API = 'https://standard-3fp-relais.damiengrzelak-dg.workers.dev/'
MAJ = '2026-12-30'
e = html.escape

FORFAITS = [  # clé, classe, nom, prix, résumé, contenu
    ('forfait_standard', '', 'Forfait Standard', 29.99, 'La révision de base', [
        'Contrôle, réglage et serrage de la direction, des freins, de la transmission, des manivelles, des pédales et de la selle',
        'Pression des pneus', 'Lubrification de la transmission']),
    ('forfait_premium', 'p', 'Forfait Premium', 49.99, 'La révision complète', [
        'Tout le forfait Standard', 'Remplacement des câbles et gaines (transmission et freins)', 'Purge des freins hydrauliques',
        'Changement des patins ou plaquettes de frein', 'Dévoilage des roues si nécessaire', 'Réglage des axes et moyeux de roue',
        'Changement de la chaîne et de la cassette']),
    ('forfait_electrique', 'e', 'Forfait Électrique', 69.99, 'Vélos électriques Nakamura, Lapierre et Sunn', [
        'Tout le forfait Standard et tout le forfait Premium', 'Entretien et protection des connexions électriques',
        'Contrôle du frein coupe-circuit, de l\'assistance au pédalage et à la marche, de l\'affichage de la vitesse',
        'Diagnostic des moteurs Ananda (Nakamura) et Bosch (Lapierre, Sunn) : mise à jour, état de la batterie, du moteur et de l\'afficheur',
        'Recherche et résolution des codes erreur']),
]
REPARATIONS = [  # clé de réservation (ou ''), libellé, prix, précision
    ('pneu', 'Changement de pneu ou de chambre à air (crevaison)', 10, 'Hors pneu et chambre à air'),
    ('derailleur', 'Réglage du dérailleur', 10, 'Avec lubrification de la transmission'),
    ('freins_derailleur', 'Réglage des freins ou changement des patins', 10, 'Hors patins'),
    ('autre', 'Changement des plaquettes de frein', 5, 'Hors plaquettes'),
    ('autre', 'Changement d\'un câble ou d\'une gaine', 10, 'Hors câble et gaine'),
    ('autre', 'Changement de la chaîne', 10, 'Hors chaîne'),
    ('autre', 'Changement de la cassette', 15, 'Hors cassette'),
    ('autre', 'Remplacement d\'un rayon', 15, 'Hors rayon'),
    ('autre', 'Entretien d\'un moyeu de roue à billes', 25, 'Dégraissage, contrôle des billes, cônes et cuvettes, graissage et réglage du jeu'),
    ('purge_frein', 'Purge de frein hydraulique', 15, 'Frein avant ou arrière'),
    ('devoilage', 'Dévoilage de roue', 15, 'Roue avant ou arrière, vélo sans moteur'),
    ('diagnostic_vae', 'Passage à la valise de diagnostic (vélo électrique)', 15, 'Moteurs Ananda (Nakamura) et Bosch (Lapierre, Sunn)'),
    ('accessoires', 'Montage d\'un accessoire', 8, 'Béquille, sonnette, porte-bidon…'),
    ('', 'Identification du vélo (MFC)', 10, 'Enregistrement de votre vélo auprès de la MFC'),
]
MAIN_OEUVRE = [('15 minutes', 10), ('30 minutes', 20), ('60 minutes', 40)]
OPTIONS = [  # menu du formulaire
    ('Révisions', [('forfait_standard', 'Forfait Standard – 29,99 €'), ('forfait_premium', 'Forfait Premium – 49,99 €'),
                   ('forfait_electrique', 'Forfait Électrique – 69,99 €'), ('revision_6_mois', 'Révision des 6 mois, vélo acheté dans notre magasin – offerte')]),
    ('Réparations', [('pneu', 'Crevaison, pneu ou chambre à air – 10 €'), ('derailleur', 'Réglage du dérailleur – 10 €'), ('freins_derailleur', 'Réglage des freins ou patins – 10 €'),
                     ('purge_frein', 'Purge de frein hydraulique – 15 €'), ('devoilage', 'Dévoilage de roue, vélo sans moteur – 15 €'),
                     ('accessoires', 'Montage d\'un accessoire – 8 €'), ('autre', 'Autre réparation (plaquettes, câble, chaîne, cassette, rayon, moyeu…), à décrire')]),
    ('Vélo électrique (Nakamura, Lapierre, Sunn)', [('diagnostic_vae', 'Diagnostic à la valise – 15 €')]),
    ('Gros travaux', [('depot_gros_travaux', 'Dépôt du vélo pour gros travaux ou commande de pièces')]),
]
PIED_TEL = '<a href="tel:+33357756520">03 57 75 65 20</a>'


def eur(p):
    return (f'{p:.2f}'.replace('.', ',') if p != int(p) else str(int(p))) + '\u00a0€'


ADRESSE = {'@type': 'PostalAddress', 'streetAddress': "Avenue de l'Europe, Parc des Trois Frontières, Pôle Europe", 'postalCode': '54350',
           'addressLocality': 'Mont-Saint-Martin', 'addressRegion': 'Meurthe-et-Moselle', 'addressCountry': 'FR'}
GEO = {'@type': 'GeoCoordinates', 'latitude': 49.54584, 'longitude': 5.80752}
VILLES = ['Longwy', 'Mont-Saint-Martin', 'Longlaville', 'Lexy', 'Réhon', 'Herserange', 'Villerupt', 'Longuyon', 'Rodange', 'Pétange', 'Differdange', 'Athus', 'Aubange', 'Messancy', 'Arlon']


def reserver(url):
    return {'@type': 'ReserveAction', 'name': 'Prendre rendez-vous en ligne',
            'target': {'@type': 'EntryPoint', 'urlTemplate': url + '#rendez-vous', 'inLanguage': 'fr',
                       'actionPlatform': ['https://schema.org/DesktopWebPlatform', 'https://schema.org/MobileWebPlatform']},
            'result': {'@type': 'Reservation', 'name': 'Rendez-vous'}}


def fil(nom, url):
    return {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Intersport Mont-Saint-Martin (Longwy)', 'item': SITE + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': nom, 'item': url}]}


def faq_ld(faq):
    return {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': r}} for q, r in faq]}


def faq_html(faq):
    return '\n'.join(f'  <h3>{e(q, False)}</h3>\n  <p>{e(r, False).replace("03 57 75 65 20", PIED_TEL)}</p>' for q, r in faq)


def page(url, titre, desc, ld, haut, corps, image):
    ld = ld + [{'@type': 'WebPage', '@id': url, 'url': url, 'name': titre, 'description': desc, 'inLanguage': 'fr', 'dateModified': MAJ,
                'primaryImageOfPage': {'@type': 'ImageObject', 'url': SITE + image, 'width': 1200, 'height': 630}}]
    return f'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titre)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="Intersport Mont-Saint-Martin (Longwy)">
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="service-desc" type="application/openapi+json" href="/openapi.json" title="Prise de rendez-vous pour les assistants IA">
<link rel="stylesheet" href="/rdv.css">
<script type="application/ld+json">
{json.dumps({'@context': 'https://schema.org', '@graph': ld}, ensure_ascii=False, indent=1)}
</script>
</head>
<body>
<header class="haut"><div>
<nav aria-label="Rubriques"><a href="/">Intersport Mont-Saint-Martin</a><a href="/atelier-velo/">Atelier vélo</a><a href="/cession-arme/">Cession d'arme</a><a href="/stock/">Stock par marque</a><a href="/#acces">Accès</a></nav>
{haut}
</div></header>
<main>
{corps}
</main>
<footer><p>Intersport Mont-Saint-Martin, magasin exploité par 3 Frontières Performances SAS, adhérent de la coopérative Intersport France. <a href="/">Accueil</a> · <a href="/mentions-legales.html">Mentions légales</a></p></footer>
<script src="/rdv.js" defer></script>
</body>
</html>
'''


COMMUN = '''    <p class="etat" id="etat" role="status" aria-live="polite">Recherche des horaires libres…</p>
    <div id="choix-heure" hidden>
      <p><label class="l" for="jour">Jour</label><select id="jour"></select></p>
      <fieldset><legend>Heure</legend><div class="heures" id="heures"></div></fieldset>
    </div>'''
IDENTITE = '''    <div><label class="l" for="nom">Nom et prénom</label><input type="text" id="nom" name="nom" autocomplete="name" required minlength="2" maxlength="80"></div>
    <div><label class="l" for="telephone">Téléphone</label><input type="tel" id="telephone" name="telephone" autocomplete="tel" required maxlength="25" placeholder="06…, +352…, +32…"></div>'''
FIN = '''    <div class="piege" aria-hidden="true"><label for="site_web">Ne pas remplir</label><input type="text" id="site_web" name="site_web" tabindex="-1" autocomplete="off"></div>
    <label class="case"><input type="checkbox" id="accord" name="accord" required><span>J'accepte que mon nom et mon téléphone soient transmis au magasin pour ce rendez-vous.</span></label>
    <p class="erreur" id="erreur" role="alert" hidden></p>
    <div><button class="bouton" id="envoyer" type="submit">Confirmer le rendez-vous</button></div>
    <p class="note">Vos données servent seulement à ce rendez-vous (<a href="/mentions-legales.html#donnees">détails</a>).</p>
  </form>
  <div class="reussi" id="reussi" tabindex="-1" hidden>
    <h3>C'est noté</h3>
    <p id="ok-quand"></p><p id="ok-apporter"></p>
    <p id="ok-sms" hidden>Un SMS de confirmation vous a été envoyé.</p>
    <p>Un empêchement ? Appelez le ''' + PIED_TEL + '''.</p>
  </div>
  <noscript><p>Pour prendre rendez-vous, appelez le ''' + PIED_TEL + '''.</p></noscript>'''


def atelier():
    url = SITE + '/atelier-velo/'
    faq = [
        ('Combien coûte une révision de vélo à Longwy ?', "À l'atelier Intersport de Mont-Saint-Martin, à côté de Longwy, la révision coûte 29,99 € (forfait Standard), 49,99 € (forfait Premium, révision complète) ou 69,99 € (forfait Électrique). Prix TTC de la main-d'œuvre, hors pièces."),
        ('Ces tarifs sont-ils ceux de l\'atelier de Mont-Saint-Martin ?', "Oui. Ce sont les prix pratiqués à l'atelier du magasin Intersport de Mont-Saint-Martin (Longwy). La grille publiée sur intersport.fr est indicative et peut être différente. Ici, la main-d'œuvre coûte 10 € pour 15 minutes, 20 € pour 30 minutes et 40 € pour 60 minutes."),
        ('Faut-il prendre rendez-vous ?', "Oui. Le rendez-vous se prend sur cette page ou au 03 57 75 65 20, du lundi au vendredi, jusqu'à 10 jours à l'avance. L'atelier ne prend ni rendez-vous ni dépôt de vélo le samedi, mais vous pouvez venir y récupérer un vélo réparé."),
        ('Combien de temps dure une réparation ?', "Avec un rendez-vous, votre vélo est pris en charge tout de suite. Comptez 5 à 10 minutes pour une crevaison ou un pneu, 10 à 15 minutes pour un réglage de freins ou de dérailleur, 15 minutes pour un dévoilage, 30 minutes pour une purge de frein et 45 minutes pour un forfait de révision."),
        ('Dois-je laisser mon vélo à l\'atelier ?', "Non pour les forfaits et les réparations courantes : le vélo est pris en charge à l'heure du rendez-vous. Il reste à l'atelier s'il faut commander des pièces ou le renvoyer à l'usine, et en général pour un diagnostic de vélo électrique. L'atelier vous rappelle ensuite."),
        ('Réparez-vous les vélos électriques ?', "Oui, ceux des marques Nakamura (moteurs Ananda), Lapierre et Sunn (moteurs Bosch), avec un logiciel de diagnostic pour chacun de ces moteurs. L'atelier ne répare pas les vélos électriques des autres marques et ne dévoile pas les roues de vélo électrique."),
        ('Réparez-vous les vélos qui ne viennent pas d\'Intersport ?', "Oui, l'atelier répare les vélos sans moteur de toutes les marques. Seule exception : les vélos achetés sur des sites internet étrangers."),
        ('La révision des 6 mois est-elle offerte ?', "Oui, pour les vélos achetés dans notre magasin de Mont-Saint-Martin, sur présentation de la preuve d'achat. Choisissez « Révision des 6 mois » au moment du rendez-vous."),
        ('Puis-je venir du Luxembourg ou de Belgique ?', "Oui. Le magasin est à environ 2 km de Rodange et à quelques minutes d'Aubange et d'Athus, avec un parking gratuit devant l'entrée. Depuis l'étranger, appelez le +33 3 57 75 65 20."),
        ('Un assistant IA peut-il prendre rendez-vous pour moi ?', "Oui. ChatGPT, Claude, Gemini ou un autre assistant peut lire les horaires libres et, s'il sait envoyer une demande en ligne, réserver avec votre accord. Le mode d'emploi pour les assistants est sur intersport-longwy.fr/llms.txt."),
    ]
    offres = [{'@type': 'Offer', 'price': f'{p:.2f}', 'priceCurrency': 'EUR', 'url': url + '#tarifs',
               'priceSpecification': {'@type': 'PriceSpecification', 'price': f'{p:.2f}', 'priceCurrency': 'EUR', 'valueAddedTaxIncluded': True},
               'itemOffered': {'@type': 'Service', 'name': n, 'description': d}} for n, p, d in
              [(f[2] + ' – révision vélo', f[3], f[4] + ' : ' + ' ; '.join(f[5]) + '. Hors pièces.') for f in FORFAITS] + [(r[1], r[2], r[3]) for r in REPARATIONS]]
    ld = [{'@type': 'BikeStore', '@id': url + '#atelier', 'name': 'Atelier vélo Intersport Mont-Saint-Martin (Longwy)',
           'description': 'Réparation, entretien et révision de vélos, vélos électriques Nakamura, Lapierre et Sunn, sur rendez-vous du lundi au vendredi.',
           'url': url, 'image': [SITE + '/images/atelier-velo.jpg', SITE + '/images/atelier-velo-poste.jpg', SITE + '/images/atelier-velo-comptoir.jpg'], 'telephone': '+33357756520', 'priceRange': '5 € – 70 €', 'address': ADRESSE, 'geo': GEO, 'areaServed': VILLES,
           'parentOrganization': {'@id': SITE + '/#magasin'}, 'potentialAction': reserver(url),
           'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': "Tarifs de l'atelier vélo (TTC)", 'itemListElement': offres}},
          fil('Atelier vélo', url), faq_ld(faq)]
    forfaits = '\n'.join(f'''    <article class="forfait {c}"><h3>{n}</h3><div class="prix">{eur(p)}</div><strong>{r}</strong>
      <ul>{''.join(f'<li>{e(x, False)}</li>' for x in l)}</ul><a href="#rendez-vous" data-choisir="{k}">Réserver ce forfait</a></article>''' for k, c, n, p, r, l in FORFAITS)
    lignes = '\n'.join(f'''    <tr><td>{e(n, False)}<small>{e(d, False)}{f' · <a href="#rendez-vous" data-choisir="{k}">Réserver</a>' if k else ''}</small></td><td class="m">{eur(p)}</td></tr>''' for k, n, p, d in REPARATIONS)
    opts = ''.join(f'<optgroup label="{e(g)}">' + ''.join(f'<option value="{k}">{e(t, False)}</option>' for k, t in o) + '</optgroup>' for g, o in OPTIONS)
    haut = '''<h1>Réparation et révision de vélo à Longwy – Intersport Mont-Saint-Martin</h1>
<p>L'atelier vélo d'Intersport Mont-Saint-Martin révise et répare votre vélo sur rendez-vous, du lundi au vendredi. Les prix sont affichés, vous choisissez votre horaire et le vélo est pris en charge dès votre arrivée.</p>
<div class="actions"><a class="bouton" href="#rendez-vous">Prendre rendez-vous</a><a href="tel:+33357756520">03 57 75 65 20</a></div>'''
    corps = f'''<div class="photos"><img src="/images/atelier-velo-poste.jpg" width="1080" height="720" fetchpriority="high" alt="Vélo électrique sur le pied de l'atelier vélo Intersport de Mont-Saint-Martin, devant l'établi et l'outillage"><img src="/images/atelier-velo-comptoir.jpg" width="750" height="500" alt="Atelier vélo du magasin : vélo en réparation, roues et pièces détachées"></div>
<section id="forfaits">
  <h2>Forfaits de révision</h2>
  <div class="forfaits">
{forfaits}
  </div>
  <p class="note">Prix TTC, hors pièces.</p>
</section>

<section id="tarifs">
  <h2>Tarifs des réparations</h2>
  <table>
    <tr><th>Réparation</th><th>Prix TTC</th></tr>
{lignes}
    <tr><td>Autre réparation<small>Main-d'œuvre au temps passé, hors pièces · <a href="#rendez-vous" data-choisir="autre">Réserver</a></small></td><td class="m">{'<br>'.join(f'{t} : {eur(p)}' for t, p in MAIN_OEUVRE)}</td></tr>
  </table>
  <p class="note">Tarifs de l'atelier de Mont-Saint-Martin au {int(MAJ[8:])} décembre 2026. La révision des 6 mois est offerte pour les vélos achetés dans notre magasin, avec la preuve d'achat.</p>
</section>

<section id="rendez-vous" class="rdv">
  <h2>Prendre rendez-vous à l'atelier</h2>
  <form id="form-rdv" data-service="atelier">
    <div><label class="l" for="prestation">Prestation</label><select id="prestation" name="prestation" required><option value="">Choisir…</option>{opts}</select></div>
{COMMUN}
    <div><label class="l" for="marque">Marque du vélo</label><input type="text" id="marque" name="marque" required maxlength="60"></div>
    <label class="case"><input type="checkbox" id="electrique" name="electrique"><span>C'est un vélo électrique (réparation des marques Nakamura, Lapierre et Sunn seulement)</span></label>
    <div><label class="l" for="details">Le problème, en quelques mots (facultatif)</label><textarea id="details" name="details" rows="3" maxlength="400"></textarea></div>
{IDENTITE}
{FIN}
</section>

<section id="acces">
  <h2>Où déposer votre vélo</h2>
  <div class="colonnes">
    <p><strong>Intersport Mont-Saint-Martin</strong><br>Avenue de l'Europe, Parc des Trois Frontières (Pôle Europe)<br>54350 Mont-Saint-Martin, face à l'hypermarché Auchan<br><a href="https://www.google.com/maps/search/?api=1&amp;query=Intersport%20Mont-Saint-Martin&amp;query_place_id=ChIJfZcl_h_I6kcRUQCZpobhpyc">Itinéraire Google Maps</a> · <a href="https://waze.com/ul?ll=49.54584,5.80752&amp;navigate=yes">Waze</a></p>
    <p>Parking gratuit devant le magasin, entrée de plain-pied. L'atelier est à côté de Longwy, à environ 2 km de Rodange (Luxembourg) et à quelques minutes d'Aubange et d'Athus (Belgique).</p>
  </div>
  <p>Besoin d'un vélo ou d'une pièce ? Voir le stock du magasin : <a href="/stock/nakamura.html">vélos Nakamura</a>, <a href="/stock/lapierre.html">vélos Lapierre</a>, <a href="/stock/">toutes les marques</a>.</p>
</section>

<section id="faq">
  <h2>Questions fréquentes</h2>
{faq_html(faq)}
</section>'''
    d = RACINE / 'atelier-velo'
    d.mkdir(exist_ok=True)
    (d / 'index.html').write_text(page(url, 'Réparation vélo Intersport Mont-Saint-Martin (Longwy) : tarifs',
        'Atelier vélo à Mont-Saint-Martin, près de Longwy : révision dès 29,99 €, crevaison 10 €, vélos électriques Nakamura, Lapierre, Sunn. Rendez-vous en ligne.',
        ld, haut, corps, '/images/atelier-velo.jpg'), encoding='utf-8')
    (d / 'tarifs.json').write_text(json.dumps({
        'atelier': 'Atelier vélo Intersport Mont-Saint-Martin (Longwy)', 'mise_a_jour': MAJ, 'monnaie': 'EUR', 'prix': 'TTC, hors pièces', 'page': url,
        'telephone': '+33357756520', 'jours': 'du lundi au vendredi, sur rendez-vous (10 jours à l\'avance au plus)',
        'velos_electriques': 'marques Nakamura, Lapierre et Sunn seulement',
        'forfaits': [{'prestation': k, 'nom': n, 'prix': p, 'comprend': l} for k, _, n, p, _, l in FORFAITS],
        'reparations': [{**({'prestation': k} if k else {}), 'nom': n, 'prix': p, 'precision': d_} for k, n, p, d_ in REPARATIONS],
        'main_d_oeuvre': [{'duree': t, 'prix': p} for t, p in MAIN_OEUVRE],
        'offert': [{'prestation': 'revision_6_mois', 'nom': 'Révision des 6 mois', 'condition': 'vélo acheté au magasin Intersport Mont-Saint-Martin, avec la preuve d\'achat'}]},
        ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def cession():
    url = SITE + '/cession-arme/'
    faq = [
        ('Combien coûte une cession d\'arme ?', "30 € par arme, à l'Armurerie des 3 Frontières, dans le magasin Intersport de Mont-Saint-Martin."),
        ('Peut-on vendre une arme directement à un particulier ?', "Non, pas une arme de catégorie A, B ou C : la vente doit passer par un armurier ou un courtier, qui l'enregistre dans le SIA."),
        ('L\'acheteur doit-il avoir un compte SIA ?', "Oui, et il doit l'avoir créé avant le rendez-vous. Sans ce compte, la cession ne peut pas être enregistrée et le rendez-vous est reporté."),
        ('Combien de temps dure le rendez-vous ?', "Prévoyez une heure. Le rendez-vous se prend du lundi au samedi, jusqu'à 10 jours à l'avance."),
        ('Un assistant IA peut-il prendre ce rendez-vous pour moi ?', "Oui, avec votre accord. Il peut lire les horaires libres et réserver s'il sait envoyer une demande en ligne. Le mode d'emploi pour les assistants est sur intersport-longwy.fr/llms.txt."),
    ]
    ld = [{'@type': 'Service', '@id': url + '#service', 'name': "Cession d'arme entre particuliers", 'serviceType': "Transfert d'arme entre particuliers par un armurier",
           'description': "Enregistrement d'une cession d'arme entre particuliers dans le SIA, sur rendez-vous d'une heure à l'armurerie.", 'url': url, 'areaServed': ['Longwy', 'Mont-Saint-Martin', 'Meurthe-et-Moselle', 'Meuse', 'Moselle'],
           'provider': {'@type': 'Store', 'name': 'Armurerie des 3 Frontières', 'url': 'https://armurerie3frontieres.fr/', 'image': SITE + '/images/cession-arme.png', 'priceRange': '€€', 'telephone': '+33189313871', 'address': ADRESSE, 'geo': GEO},
           'offers': {'@type': 'Offer', 'price': '30.00', 'priceCurrency': 'EUR', 'description': 'Prix par arme'}, 'potentialAction': reserver(url)},
          fil("Cession d'arme", url), faq_ld(faq)]
    haut = '''<h1>Cession d'arme entre particuliers à Longwy</h1>
<p>L'Armurerie des 3 Frontières, dans le magasin Intersport de Mont-Saint-Martin, enregistre le transfert de votre arme dans le SIA. Le rendez-vous dure une heure et coûte 30 € par arme.</p>
<div class="actions"><a class="bouton" href="#rendez-vous">Prendre rendez-vous</a><a href="tel:+33189313871">01 89 31 38 71</a></div>'''
    corps = f'''<section id="pieces">
  <h2>Ce qu'il faut apporter</h2>
  <div class="colonnes">
    <div><h3>Le vendeur</h3><ul><li>Sa pièce d'identité</li><li>L'arme, qui doit figurer dans son râtelier numérique SIA</li></ul></div>
    <div><h3>L'acheteur</h3><ul><li>Sa pièce d'identité</li><li>Son compte SIA, créé avant le rendez-vous</li><li>Arme de catégorie C : permis de chasser validé ou licence</li><li>Arme de catégorie B : autorisation en cours de validité dans son compte SIA et licence de tir</li></ul></div>
  </div>
  <p>Détails et achat d'une arme neuve : <a href="https://armurerie3frontieres.fr/pages/acheter-une-arme">armurerie3frontieres.fr</a>.</p>
</section>

<section id="rendez-vous" class="rdv">
  <h2>Prendre rendez-vous à l'armurerie</h2>
  <form id="form-rdv" data-service="armurerie">
{COMMUN}
    <div><label class="l" for="categorie">Catégorie de l'arme</label><select id="categorie" name="categorie"><option value="Catégorie non précisée">Je ne sais pas</option><option value="Catégorie C">Catégorie C</option><option value="Catégorie B">Catégorie B</option></select></div>
    <div><label class="l" for="nombre">Nombre d'armes</label><select id="nombre" name="nombre"><option value="1 arme">1</option><option value="2 armes">2</option><option value="3 armes ou plus">3 ou plus</option></select></div>
    <label class="case"><input type="checkbox" id="compte_sia" name="compte_sia" required><span>L'acheteur a déjà créé son compte SIA.</span></label>
{IDENTITE}
{FIN}
</section>

<section id="faq">
  <h2>Questions fréquentes</h2>
{faq_html(faq)}
</section>

<section id="acces">
  <h2>Où se trouve l'armurerie</h2>
  <p>Dans le magasin Intersport Mont-Saint-Martin, avenue de l'Europe, Parc des Trois Frontières (Pôle Europe), 54350 Mont-Saint-Martin, à côté de Longwy. Parking gratuit devant l'entrée. <a href="https://www.google.com/maps/search/?api=1&amp;query=Intersport%20Mont-Saint-Martin&amp;query_place_id=ChIJfZcl_h_I6kcRUQCZpobhpyc">Itinéraire</a></p>
</section>'''
    d = RACINE / 'cession-arme'
    d.mkdir(exist_ok=True)
    (d / 'index.html').write_text(page(url, "Cession d'arme à Longwy, 30 € : rendez-vous à l'armurerie",
        "Transfert d'arme entre particuliers à l'Armurerie des 3 Frontières, près de Longwy : 30 € par arme, pièces à apporter, rendez-vous en ligne.",
        ld, haut, corps, '/images/cession-arme.png'), encoding='utf-8')


def openapi():
    prest = [k for _, o in OPTIONS for k, _ in o]
    libelles = ' ; '.join(f'{k} = {t}' for _, o in OPTIONS for k, t in o)
    ch = lambda d, **k: {'type': 'string', 'description': d, **k}
    refus = {'type': 'object', 'properties': {'ok': {'type': 'boolean', 'const': False}, 'code': ch('Motif du refus : creneau (horaire pris), vae, compte_sia, accord_client, telephone, limite…'), 'erreur': ch('Explication en français')}}
    spec = {'openapi': '3.1.0', 'info': {'title': 'Rendez-vous Intersport Mont-Saint-Martin (Longwy)', 'version': '1.0',
            'description': "Atelier vélo et cessions d'armes à l'Armurerie des 3 Frontières. Lire d'abord les horaires libres, faire valider le jour, l'heure et la prestation par le client, puis réserver. La réservation est réelle et immédiate : aucun essai. Annulation : +33 3 57 75 65 20."},
            'servers': [{'url': API.rstrip('/')}],
            'paths': {'/': {
                'get': {'operationId': 'horairesLibres', 'summary': 'Horaires libres des 10 prochains jours', 'parameters': [
                    {'name': 'action', 'in': 'query', 'required': True, 'schema': {'type': 'string', 'const': 'creneaux_web'}},
                    {'name': 'service', 'in': 'query', 'required': True, 'schema': {'type': 'string', 'enum': ['atelier', 'armurerie']}, 'description': "atelier = atelier vélo ; armurerie = cession d'arme"},
                    {'name': 'prestation', 'in': 'query', 'required': False, 'schema': {'type': 'string', 'enum': prest}, 'description': 'Obligatoire pour l\'atelier. ' + libelles}],
                    'responses': {'200': {'description': 'Horaires libres (heure de Paris)', 'content': {'application/json': {'schema': {'type': 'object', 'properties': {
                        'ok': {'type': 'boolean'}, 'duree_minutes': {'type': 'integer'}, 'dernier_jour_possible': ch('AAAA-MM-JJ'),
                        'jours': {'type': 'array', 'items': {'type': 'object', 'properties': {'date': ch('AAAA-MM-JJ'), 'jour': ch('Jour en toutes lettres'), 'creneaux': {'type': 'array', 'items': ch('AAAA-MM-JJTHH:MM')}}}}}}}}}}},
                'post': {'operationId': 'reserver', 'summary': 'Réserver un horaire, avec l\'accord du client', 'requestBody': {'required': True, 'content': {'application/json': {'schema': {
                    'type': 'object', 'required': ['action', 'service', 'debut', 'nom', 'telephone', 'accord_client'], 'properties': {
                        'action': {'type': 'string', 'const': 'reserver_web'}, 'service': {'type': 'string', 'enum': ['atelier', 'armurerie']},
                        'prestation': {'type': 'string', 'enum': prest, 'description': 'Obligatoire pour l\'atelier'},
                        'debut': ch('Valeur exacte d\'un créneau libre, AAAA-MM-JJTHH:MM'), 'nom': ch('Nom et prénom du client', maxLength=80), 'telephone': ch('Téléphone du client (France, Luxembourg, Belgique, Allemagne)', maxLength=25),
                        'marque': ch('Marque du vélo, obligatoire pour l\'atelier', maxLength=60), 'electrique': ch('oui si le vélo est électrique (Nakamura, Lapierre et Sunn seulement)', enum=['oui', 'non']),
                        'compte_sia': ch('oui si l\'acheteur a déjà créé son compte SIA ; obligatoire pour une cession d\'arme', enum=['oui', 'non']),
                        'accord_client': ch('oui seulement si le client a validé le jour, l\'heure et la transmission de son nom et de son téléphone', enum=['oui', 'non']),
                        'details': ch('Problème du vélo, ou catégorie et nombre d\'armes. Aucun numéro d\'arme ni pièce d\'identité.', maxLength=400), 'assistant': ch('Nom de l\'assistant qui réserve', maxLength=40)}}}}},
                    'responses': {'200': {'description': 'ok = true : réservé. ok = false : refusé, voir erreur.', 'content': {'application/json': {'schema': {'oneOf': [{'type': 'object', 'properties': {
                        'ok': {'type': 'boolean', 'const': True}, 'rendez_vous': ch('Jour et heure'), 'a_apporter': ch('À transmettre au client'), 'annulation': ch('Comment annuler'), 'message': ch('Confirmation')}}, refus]}}}}}}}}}
    (RACINE / 'openapi.json').write_text(json.dumps(spec, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    atelier(); cession(); openapi()
    print('Pages écrites : atelier-velo/, cession-arme/, openapi.json')
