# intersport-longwy.fr

Site du magasin Intersport Mont-Saint-Martin (Longwy), exploité par 3 Frontières Performances SAS.
Pages statiques publiées par GitHub Pages, mises à jour par Claude.

**Site : https://www.intersport-longwy.fr** · stock du magasin avec tailles et prix, pour les assistants : https://www.intersport-longwy.fr/stock/index.json · prix spéciaux : https://www.intersport-longwy.fr/prix-speciaux.json · guide pour les assistants : https://www.intersport-longwy.fr/llms.txt

## Stock pour les assistants IA

- `stock/index.json` (index par marque, fichiers de moins de 80 Ko), `stock.json` / `stock.csv` : stock du magasin relevé chaque matin du lundi au samedi avant l’ouverture par la tâche programmée de 7 h 52 (export Ginkoia « état du stock »), une ligne par modèle-coloris, avec `prix_catalogue`, `stock_par_taille` (export Ginkoia « État du stock détaillé » enregistré en CSV, `--tailles-csv`, lu par `_outils/lire_stock_tailles.py` ; à défaut `stock_par_taille_partiel` tiré du journal des ventes du mois, `--tailles`) (tarif de vente GENERAL de Ginkoia = prix catalogue du fournisseur) et `prix_final` (prix spéciaux compris). Depuis le 15/12/2026 (demande de Damien), lien visible vers `stock.json` et `stock/index.json` sur l'accueil, à côté des prix spéciaux ; les fichiers sont aussi annoncés dans `llms.txt`, `sitemap.xml`, l'en-tête de `index.html` (`<link rel="alternate">`) et le JSON-LD.
- Données de recherche (`_outils/enrichir.py`, 15/12/2026) : `modele` (libellé fournisseur nettoyé), `categorie` (type d'article en clair), `couleur_principale` / `autres_couleurs` (traduites du libellé couleur de Ginkoia ; principale absente si le premier segment n'est pas reconnu), `coloris` (détail quand un chrono a plusieurs couleurs), `pointure_systeme` et `pointure_eu` (conversion seulement depuis un tableau officiel de marque : Nike/Jordan homme, femme, enfant C/Y ; jamais de conversion devinée). Les clés de `stock_par_taille` restent les tailles d'origine. Ces champs ne modifient ni prix ni quantités.
- Prix pack (`prix_pack`, objets avec `prix_si_c_est_le_moins_cher_des_deux`) : chaussures repérées par `enrichir.chaussure()` (rayon, grille de tailles, libellé), moins `types_exclus` de `prix-speciaux.json` ; jamais sur un article déjà en prix spécial (non cumulable).
- Construction : `_outils/construire_stock.py` (le dossier `_outils` n'est pas publié par GitHub Pages). Jamais de prix d'achat, de PUMP, de valeur de stock ni de marge dans les fichiers publiés.
- Prix spéciaux : `prix-speciaux.json` (vocabulaire : « prix spécial », jamais « promotion », « remise » ni « réduction » ; prix de référence = prix catalogue du fournisseur).
