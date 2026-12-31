#!/usr/bin/env python3
"""Page allemande unique (de/index.html) : infos pratiques, atelier vélo, marques. 31/12/2026.

    python3 _outils/page_de.py
Les prix de l'atelier viennent de atelier-velo/tarifs.json : relancer ce script après tout changement de tarif.
Aucun stock ni horaire exceptionnel recopié ici (renvoi vers les pages françaises, mises à jour chaque matin).
"""
import html, json, pathlib

R = pathlib.Path(__file__).resolve().parent.parent
T = json.loads((R / 'atelier-velo/tarifs.json').read_text(encoding='utf-8'))
SITE = 'https://www.intersport-longwy.fr'
NOMS = {
    'Forfait Standard': 'Inspektion Standard', 'Forfait Premium': 'Inspektion Premium (komplett)',
    'Forfait Électrique': 'Inspektion E-Bike (Nakamura, Lapierre, Sunn)',
    'Changement de pneu ou de chambre à air (crevaison)': 'Reifen oder Schlauch wechseln (Reifenpanne)',
    'Réglage du dérailleur': 'Gangschaltung einstellen',
    'Réglage des freins ou changement des patins': 'Bremsen einstellen oder Bremsklötze wechseln',
    'Changement des plaquettes de frein': 'Scheibenbremsbeläge wechseln',
    "Changement d'un câble ou d'une gaine": 'Zug oder Hülle wechseln', 'Changement de la chaîne': 'Kette wechseln',
    'Changement de la cassette': 'Kassette wechseln', "Remplacement d'un rayon": 'Speiche ersetzen',
    "Entretien d'un moyeu de roue à billes": 'Nabe mit Kugellager warten',
    'Purge de frein hydraulique': 'Hydraulische Bremse entlüften',
    'Dévoilage de roue': 'Laufrad zentrieren (nur Fahrräder ohne Motor)',
    'Passage à la valise de diagnostic (vélo électrique)': 'E-Bike-Diagnose am Diagnosegerät',
    "Montage d'un accessoire": 'Zubehör montieren', 'Identification du vélo (MFC)': 'Fahrradregistrierung (MFC)',
}
eur = lambda p: f'{p:.2f}'.replace('.', ',') + ' €' if p != int(p) else f'{int(p)} €'
lignes = ''.join(f'<tr><td>{html.escape(NOMS[x["nom"]])}</td><td>{eur(x["prix"])}</td></tr>'
                 for x in T['forfaits'] + T['reparations'])  # KeyError voulu si une prestation n'est pas traduite
h_mo = ', '.join(f'{x["duree"].replace("minutes", "Minuten")}: {eur(x["prix"])}' for x in T['main_d_oeuvre'])
FAQ = [
    ('Wo kann man in der Nähe von Pétange oder Rodange ein E-Bike reparieren lassen?',
     'Bei Intersport Mont-Saint-Martin (Frankreich), etwa 2 km von Rodange. Die Werkstatt repariert E-Bikes der Marken Nakamura, '
     'Lapierre und Sunn sowie Fahrräder ohne Motor aller Marken, außer Räder, die auf ausländischen Internetseiten gekauft wurden. '
     'Nur mit Termin, Montag bis Freitag.'),
    ('Wo kann man in der Nähe von Pétange Laufschuhe oder Wanderschuhe kaufen?',
     'Bei Intersport Mont-Saint-Martin: Laufschuhe unter anderem von ASICS, Nike, adidas, Brooks, Hoka und Puma, Wanderschuhe unter '
     'anderem von Merrell, Salomon und adidas Terrex. Verfügbare Größen und Preise stehen auf den täglich aktualisierten Bestandsseiten.'),
    ('Wann ist das Geschäft geöffnet?',
     'Montag bis Samstag von 9 bis 19 Uhr, sonntags geschlossen. Abweichende Öffnungszeiten an Feiertagen stehen auf der Startseite.'),
]
ld = {'@context': 'https://schema.org', '@graph': [
    {'@type': 'WebPage', '@id': SITE + '/de/', 'url': SITE + '/de/', 'inLanguage': 'de', 'about': {'@id': SITE + '/#magasin'}},
    {'@type': 'FAQPage', 'inLanguage': 'de', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]}]}
titre = 'Intersport Longwy: Sportgeschäft und Fahrradwerkstatt nahe Rodange'
desc = ('Intersport Mont-Saint-Martin bei Longwy, 2 km von Rodange (Luxemburg): Laufschuhe, Wanderschuhe, Fahrradwerkstatt mit '
        'Preisen und Termin. Mo–Sa 9–19 Uhr.')
page = f'''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titre}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{SITE}/de/">
<link rel="alternate" hreflang="fr" href="{SITE}/">
<link rel="alternate" hreflang="de" href="{SITE}/de/">
<link rel="alternate" hreflang="x-default" href="{SITE}/">
<meta property="og:locale" content="de_DE">
<meta property="og:title" content="{titre}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{SITE}/de/">
<meta property="og:image" content="{SITE}/images/magasin.jpg">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>
body{{margin:0;font-family:Arial,Helvetica,sans-serif;color:#1f2937;line-height:1.5}}
header{{background:#002f6c;color:#fff;padding:24px 20px}}header h1{{margin:0 0 6px;font-size:1.5rem}}header p{{margin:0}}header a{{color:#fff}}
main{{max-width:900px;margin:0 auto;padding:16px 20px}}h2{{color:#002f6c;border-bottom:3px solid #d6001c;padding-bottom:4px;font-size:1.2rem}}
h3{{color:#002f6c;font-size:1rem}}a{{color:#002f6c}}table{{border-collapse:collapse;width:100%}}
td,th{{text-align:left;padding:7px 8px;border-bottom:1px solid #ddd}}td:last-child{{white-space:nowrap}}
</style>
</head>
<body>
<header><h1>Intersport Mont-Saint-Martin (Longwy)</h1>
<p>Sportgeschäft und Fahrradwerkstatt in Frankreich, etwa 2 km von Rodange (Luxemburg) · <a href="/" hreflang="fr" lang="fr">Version française</a></p></header>
<main>
<h2>Adresse, Telefon, Öffnungszeiten</h2>
<p>Avenue de l'Europe, Parc des Trois Frontières (Pôle Europe), 54350 Mont-Saint-Martin, Frankreich, gegenüber dem Auchan-Hypermarkt.<br>
Telefon: <a href="tel:+33357756520">+33 3 57 75 65 20</a><br>
Montag bis Samstag 9–19 Uhr, sonntags geschlossen. Abweichende Zeiten an Feiertagen: <a href="/#infos">Startseite</a> (auf Französisch).</p>
<p>Kostenloser Parkplatz ohne Zeitbegrenzung vor dem Eingang, ebenerdiger Zugang für Rollstühle.
Bus: RGTR 703 (Luxemburg – Pétange – Athus – Aubange – Mont-Saint-Martin), Haltestelle Mont-Saint-Martin Auchan.
<a href="https://www.google.com/maps/search/?api=1&amp;query=Intersport%20Mont-Saint-Martin&amp;query_place_id=ChIJfZcl_h_I6kcRUQCZpobhpyc">Route</a></p>
<h2>Fahrradwerkstatt: Preise und Termin</h2>
<p>Nur mit Termin, Montag bis Freitag. E-Bikes: Nakamura, Lapierre und Sunn. Fahrräder ohne Motor: alle Marken, außer Räder, die auf
ausländischen Internetseiten gekauft wurden. <a href="/atelier-velo/">Termin online buchen</a> (auf Französisch) oder telefonisch.</p>
<table><tr><th>Leistung</th><th>Preis</th></tr>{lignes}</table>
<p>Preise inkl. MwSt., ohne Ersatzteile. Andere Reparaturen nach Zeitaufwand ({h_mo}).</p>
<h2>Bestand und Preise</h2>
<p>Der Bestand wird montags bis samstags jeden Morgen vor der Öffnung aktualisiert (Seiten auf Französisch):
<a href="/stock/chaussures-running.html">Laufschuhe</a> · <a href="/stock/chaussures-randonnee.html">Wanderschuhe</a> ·
<a href="/stock/">alle Marken</a>. Bitte vor der Anfahrt telefonisch bestätigen lassen, ob ein Artikel noch da ist.</p>
<h2>Häufige Fragen</h2>
{''.join(f'<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>' for q, a in FAQ)}
</main>
</body>
</html>
'''
(R / 'de').mkdir(exist_ok=True)
(R / 'de/index.html').write_text(page, encoding='utf-8')
print('de/index.html écrit,', len(page), 'caractères ; titre', len(titre), '; description', len(desc))
