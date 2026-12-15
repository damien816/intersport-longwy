# intersport-longwy.fr

Site du magasin Intersport Mont-Saint-Martin (Longwy), exploité par 3 Frontières Performances SAS.
Pages statiques publiées par GitHub Pages, mises à jour par Claude.

## Stock pour les assistants IA

- `stock/index.json` (index par marque, fichiers de moins de 80 Ko), `stock.json` / `stock.csv` : stock du magasin relevé à la fermeture (export Ginkoia « état du stock »), une ligne par modèle-coloris, avec `prix_catalogue`, `stock_par_taille` (export Ginkoia « État du stock détaillé » enregistré en CSV, `--tailles-csv`, lu par `_outils/lire_stock_tailles.py` ; à défaut `stock_par_taille_partiel` tiré du journal des ventes du mois, `--tailles`) (tarif de vente GENERAL de Ginkoia = prix catalogue du fournisseur) et `prix_final` (prix spéciaux compris). Aucun lien visible sur le site : ces fichiers sont annoncés dans `llms.txt`, `sitemap.xml`, l'en-tête de `index.html` (`<link rel="alternate">`) et le JSON-LD.
- Construction : `_outils/construire_stock.py` (le dossier `_outils` n'est pas publié par GitHub Pages). Jamais de prix d'achat, de PUMP, de valeur de stock ni de marge dans les fichiers publiés.
- Prix spéciaux : `prix-speciaux.json` (vocabulaire : « prix spécial », jamais « promotion », « remise » ni « réduction » ; prix de référence = prix catalogue du fournisseur).
