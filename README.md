# intersport-longwy.fr

Site du magasin Intersport Mont-Saint-Martin (Longwy), exploité par 3 Frontières Performances SAS.
Pages statiques publiées par GitHub Pages, mises à jour par Claude.

**Site : https://www.intersport-longwy.fr** · stock du magasin avec tailles et prix, pour les assistants : https://www.intersport-longwy.fr/stock/index.json · prix spéciaux : https://www.intersport-longwy.fr/prix-speciaux.json · guide pour les assistants : https://www.intersport-longwy.fr/llms.txt

## Stock pour les assistants IA

- `stock/index.json` (index par marque, fichiers de moins de 80 Ko), `stock.json` / `stock.csv` : stock du magasin relevé chaque matin du lundi au samedi avant l’ouverture par la tâche programmée de 7 h 52 (export Ginkoia « état du stock »), une ligne par modèle-coloris, avec `prix_catalogue`, `stock_par_taille` (export Ginkoia « État du stock détaillé » enregistré en CSV, `--tailles-csv`, lu par `_outils/lire_stock_tailles.py` ; à défaut `stock_par_taille_partiel` tiré du journal des ventes du mois, `--tailles`) (tarif de vente GENERAL de Ginkoia = prix catalogue du fournisseur) et `prix_final` (prix spéciaux compris). Depuis le 15/12/2026 (demande de Damien), lien visible vers `stock.json` et `stock/index.json` sur l'accueil, à côté des prix spéciaux ; les fichiers sont aussi annoncés dans `llms.txt`, `sitemap.xml`, l'en-tête de `index.html` (`<link rel="alternate">`) et le JSON-LD.
- Données de recherche (`_outils/enrichir.py`, 15/12/2026) : `modele` (libellé fournisseur nettoyé), `categorie` (type d'article en clair), `couleur_principale` / `autres_couleurs` (traduites du libellé couleur de Ginkoia ; principale absente si le premier segment n'est pas reconnu), `coloris` (détail quand un chrono a plusieurs couleurs), `pointure_systeme` et `pointure_eu` (conversion seulement depuis un tableau officiel de marque : Nike/Jordan homme, femme, enfant C/Y ; jamais de conversion devinée). Les clés de `stock_par_taille` restent les tailles d'origine. Ces champs ne modifient ni prix ni quantités.
- Prix pack (`prix_pack`, objets avec `prix_si_c_est_le_moins_cher_des_deux`) : chaussures repérées par `enrichir.chaussure()` (rayon, grille de tailles, libellé), moins `types_exclus` de `prix-speciaux.json` ; jamais sur un article déjà en prix spécial (non cumulable).
- Signalement aux moteurs (IndexNow, depuis le 18/12/2026, demande de Damien) : après chaque push qui touche le stock ou une page publiée, l'action GitHub `.github/workflows/indexnow.yml` attend que GitHub Pages ait mis le site à jour, puis envoie à Bing (`https://www.bing.com/indexnow`, clé `e7a9ff2aaf123df13b30e339549061df.txt` à la racine) la liste des adresses ajoutées, modifiées ou supprimées. Rien à faire dans la tâche du matin. Lancement manuel (toutes les adresses) : onglet Actions > IndexNow > Run workflow. Ne pas supprimer le fichier de clé.
- Pages HTML du stock (référencement Google, depuis le 19/12/2026, demande de Damien) : `_outils/pages_html.py`, appelé à la fin de `construire_stock.py` (aussi lançable seul : `python3 _outils/pages_html.py`), écrit dans `stock/` : `index.html` (https://www.intersport-longwy.fr/stock/), une page par marque d'au moins 10 articles et par marque citée sur l'accueil (`PHARES`, page toujours présente même sans stock, car l'accueil y renvoie), `autres-marques.html` et `sitemap.xml` (annoncé dans `robots.txt`). Marques regroupées (junior, kids…) : `REGROUPER` ; libellés sans vraie marque : `GENERIQUES`. Les quantités par taille ne sont pas affichées, seulement les tailles en stock. Une erreur de ces pages n'empêche jamais la publication du stock JSON / CSV. Comme elles sont dans `stock/`, la tâche du matin les publie avec le reste.
- Données structurées de l'accueil : deux `Dataset` (stock et prix spéciaux) avec `description`, `creator`, `license` (CC BY 4.0, décision du 19/12/2026, voir mentions légales) ; FAQ balisée = FAQ visible (règle Google).
- Construction : `_outils/construire_stock.py` (le dossier `_outils` n'est pas publié par GitHub Pages). Jamais de prix d'achat, de PUMP, de valeur de stock ni de marge dans les fichiers publiés.
- Horaires exceptionnels : `_outils/horaires.py` (repris dans `stock.json`, `stock/*.json` et les pages du stock, chaque date disparaît une fois passée), à saisir aussi dans `index.html` (JSON-LD, tableau avec `data-fin`, FAQ balisée = FAQ visible) et `llms.txt`.
- Annonce sans prix à l'article (soldes…) : offre de `prix-speciaux.json` avec `perimetre.articles` (jamais appliquée aux prix) et `note_stock` / `note_page` (ajoutées aux `a_savoir` du stock et à l'encart des pages tant que `valable_jusqu_au` n'est pas passé) ; sur l'accueil, paragraphe avec `data-fin`.
- Prix spéciaux : `prix-speciaux.json` (vocabulaire : « prix spécial », jamais « promotion », « remise » ni « réduction » ; prix de référence = prix catalogue du fournisseur).

## Pages d'erreur et anciennes adresses (20/12/2026)

- `404.html` : page affichée par GitHub Pages pour toute adresse inexistante (anciennes adresses du site Amen, liens cassés), en `noindex`, avec les liens utiles (accueil, accès, stock, prix spéciaux) et le téléphone.
- `1/contacts_1322858.html` : ancienne page de contact du site Amen, trouvée en 404 par la Search Console ; redirection immédiate (meta refresh 0) vers l'accueil, section Accès. Même méthode pour toute autre ancienne adresse qui garderait des liens externes.
- `m.intersport-longwy.fr` (ancien site mobile Amen) : entrée DNS supprimée chez Amen le 21/12/2026 (accord de Damien). Domaine vérifié dans GitHub le même jour (compte damien816, Settings > Pages > Verified domains) : aucun autre compte ne peut publier une page sur un sous-domaine d'intersport-longwy.fr. Ne jamais supprimer le TXT `_github-pages-challenge-damien816` chez Amen, sinon la protection tombe.

## Atelier vélo, cessions d'armes et rendez-vous en ligne (22/12/2026, demande de Damien)

- Pages `atelier-velo/` et `cession-arme/`, `atelier-velo/tarifs.json` et `openapi.json` : écrites par `_outils/pages_rdv.py` (prix, prestations, FAQ et données structurées au même endroit). Ne pas les modifier à la main. Reprendre aussi un changement de prix dans `llms.txt` et `index.html` (carte « Atelier vélo »). Source des prix : affiches envoyées par Eugenia le 05/12/2026 et ses réponses du 26/12/2026 (fil Gmail 1a29db789ca2598f).
- `rdv.js` / `rdv.css` : formulaire commun. Horaires et réservations viennent du script Google « Standard téléphonique – réservations (Telnyx) » v1.4 (actions `creneaux_web` et `reserver_web`, sans clé) : mêmes agendas, mêmes règles et mêmes mails que le standard téléphonique. La page appelle le script Google directement (CORS) ; les assistants IA passent par le relais Cloudflare (`llms.txt`, `openapi.json`), qui n'a pas de CORS.
- Limites : 2 rendez-vous à venir par numéro, 12 réservations en ligne par jour et par service, champ piège, accord du client obligatoire, vélos électriques Nakamura, Lapierre et Sunn (depuis le 30/12/2026, script v1.4) seulement, compte SIA obligatoire pour une cession. Réservation refusée en GET (pas de nom ni de téléphone dans une adresse).
- Essai : un nom contenant « essai » crée un vrai événement (à supprimer) et envoie le mail à Damien seulement.
- Référencement (22/12/2026) : image de partage par page (`images/`, 1200 × 630 ; atelier : photos d'Eugenia du 26/12/2026), icône du site (`favicon.*`, dessin propre, pas le logo Intersport), titres de 60 caractères environ, descriptions de 155 au plus. Toutes les pages du stock renvoient vers l'atelier et la cession d'arme (pied de page de `_outils/pages_html.py`).

## Photo de la façade (23/12/2026, fournie par Damien)

- `images/facade-16x9.jpg` (et `-836` pour mobile), `facade-4x3.jpg`, `facade-1x1.jpg` : haut de l'accueil et champ `image` du JSON-LD du magasin. `images/magasin.jpg` (1200 × 630) : aperçu de partage de l'accueil et des pages du stock ; `magasin.png` (ancien visuel) reste en ligne pour les partages déjà faits. Pour changer la photo, remplacer ces fichiers en gardant les noms et les dimensions.

## Améliorations pour les assistants IA (en ligne depuis le 31/12/2026, accord de Damien)

- Quantités : `PUBLIER_QUANTITES = False` dans `construire_stock.py`. Les fichiers publics donnent `disponibilite` et `tailles_en_stock` (liste), plus jamais les quantités. Repasser à `True` pour revenir à l'ancien format.
- Validité : `valable_jusqu_au` (`horaires.fin_validite`) = jour du prochain relevé attendu ; repris dans les JSON et dans les pages.
- Chaussures de randonnée : les rayons « RANDONNEE / … / TIGE BASSE, MID, HAUTE » sont classés « chaussures de randonnée » (avant : « tige basse », et exclues à tort du prix pack chaussures).
- Pages par besoin : `THEMES` dans `pages_html.py` (running et trail, randonnée), écrites chaque matin dans `stock/`. En ajouter seulement si la mesure montre un intérêt.
- Page allemande : `de/index.html`, écrite par `_outils/page_de.py` à partir de `atelier-velo/tarifs.json` ; à relancer après un changement de tarif.
- Retour arrière : `git revert` des commits 78e6d5e et a20bbe3, puis relancer le relevé. Version d’avant : 489b5db. Ne pas republier les quantités sans l’accord de Damien.
