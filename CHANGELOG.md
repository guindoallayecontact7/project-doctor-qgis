# Changelog

## 1.0.4 (09/12/2026)

- Panneau Diagnostic : le texte des constats prend toute la largeur libre ; les boutons de réparation ne le tronquent plus.
- GIF de démonstration dans le README (`docs/demo.gif`, refait par `scripts/demo_gif.py`).

## 1.0.3 (09/12/2026)

Premiers essais dans l'intégration continue GitHub, sous Linux avec QGIS 3.40, 3.44 et 4.4 : les 68 tests et le test d'interface passent sur les trois versions.

- Recherche de fichiers de remplacement : le nom du fichier est extrait quel que soit le séparateur, pour les chemins Windows (« X:\… ») lus sous Linux ou macOS.
- Onglet QGIS 4 : sous QGIS 4, `Qt.AlignLeft` n'existe plus ; l'analyse propose `Qt.AlignmentFlag.AlignLeft` au lieu de dire seulement que le nom n'existe pas.

## 1.0.2 (09/12/2026, non publiée)

Retours du test sur le projet Rotocu (112 couches).

- Nouveau contrôle SRC-07 : couches qui s'ouvrent sur ce poste mais sont rangées hors du dossier du projet (Téléchargements, Documents, OneDrive personnel). Le projet principal Rotocu en avait 21, que rien ne signalait alors qu'un collègue les aurait vues cassées.
- PERF-03 : les noms de champ de 10 caractères donnent un seul constat d'information pour tout le projet (35 avertissements identiques sur Rotocu) ; `tessellate` et `visibility`, noms standard des KMZ, sont ignorés. La taille proche de 2 Go reste un avertissement par couche.
- SRC-04 : une couche temporaire vide est un avertissement, plus un problème à corriger ; QUAL-02 ne la signale plus une seconde fois.
- Résumé du paquet : pluriels corrects en français (« 108 copiée(s) ») ; un échec n'affiche plus « Paquet créé ».

## 1.0.1 (09/12/2026, non publiée)

- Plantage corrigé quand le projet contient une mise en page avec une légende : le format de texte du style de légende était lu dans un objet que Python avait déjà libéré. Trouvé en testant un vrai projet de 112 couches.

## 1.0.0 (08/12/2026, non publiée)

- Performance : PERF-01 raster de plus de 25 millions de pixels sans pyramides (réparation : pyramides externes `.ovr`), PERF-02 couche fichier d'au moins 10 000 entités sans index spatial (réparation : index spatial), PERF-03 shapefile proche de 2 Go ou avec des noms de champ de 10 caractères.
- Qualité : QUAL-01 géométries invalides (5 000 premières entités par couche), QUAL-02 couche vide.
- Extensions : EXT-01 fonction d'expression inconnue ou module Python absent d'une action, EXT-02 plugin utilisé par le projet et absent de la liste QGIS 4 (si la liste a été téléchargée), EXT-03 modèle de traitement qui appelle un algorithme indisponible.
- SCR-02 couches reprojetées à la volée, SCR-03 mesures en degrés, CAR-04 mise en page qui renvoie à une couche supprimée (carte, table, atlas, légende), PRJ-02 variable de projet qui pointe vers un chemin local.
- Fournisseur de traitements « Project Doctor » : « Diagnostiquer le projet » (rapports HTML et JSON, échec possible s'il reste des problèmes à corriger) et « Empaqueter le projet pour le partage ».
- Interface en anglais et en français, selon la langue de QGIS.
- Guide d'utilisation et liste des contrôles dans `docs/`, en français et en anglais.
- Le contrôle du paquet ne lit plus les entités ni l'index spatial des fichiers copiés : sous Windows, OGR gardait le GeoPackage ouvert et le paquet ne pouvait pas être déplacé tout de suite.
- Passage en version stable (`experimental=False`).

## 0.4.0 (08/12/2026, non publiée)

- Onglet « QGIS 4 » : plugins installés sur le poste et plugins utilisés par le projet, comparés au flux officiel de plugins.qgis.org pour QGIS 4.4 (ou la version de QGIS 4 en cours).
- Le flux n'est téléchargé que sur demande (« Check plugins »), gardé 7 jours dans le dossier du profil et utilisable hors ligne ; un téléchargement raté ou invalide ne remplace pas la copie enregistrée.
- Un plugin est « utilisé par le projet » quand il range des réglages dans le projet ou dans les propriétés d'une couche.
- Statuts : fourni avec QGIS, publié (avec la version publiée et un rappel de mise à jour si la version installée diffère), non publié, hors plugins.qgis.org mais déclarant Qt6, inconnu (pas de liste). Alternatives proposées pour changeDataSource, QPackage et SpatialDataPackageExport.
- Analyse statique (sans exécuter le code) des scripts Processing, fonctions d'expression, startup.py, macros du projet ou d'un dossier choisi : énumérations non qualifiées, exec_() et print_(), types QVariant, imports PyQt5, QRegExp, QDesktopWidget, qApp, QtWebKit, fichiers Python 2.

## 0.3.0 (08/12/2026, non publiée)

- Onglet « Share » : copie du projet, de ses données, SVG et images dans un dossier ou un ZIP. Le projet ouvert n'est pas modifié : le fichier enregistré est relu dans un second projet, dont les sources sont changées avant écriture.
- Les données du dossier du projet gardent leur chemin relatif ; les autres vont dans `data/`, avec leurs fichiers compagnons (shapefile, raster). Les SVG et images extérieurs vont dans `symbols/`.
- Option GeoPackage unique pour les couches vecteur ; les rasters sont copiés tels quels. Les couches temporaires sont toujours enregistrées dans le GeoPackage du paquet.
- Mots de passe de base retirés du projet empaqueté (case cochée par défaut), y compris pour les couches que QGIS n'a pas pu ouvrir.
- README.txt : couches, statut, source d'origine, couches à reconnecter, polices utilisées, avertissements.
- Le paquet est rouvert et diagnostiqué ; le résumé donne la taille, le nombre de fichiers et les couches qui ne s'ouvrent pas.
- Un dossier de paquet existant n'est jamais écrasé (suffixe `_2`, `_3`…).

## 0.2.0 (08/12/2026, non publiée)

- Remplacement d'une police manquante partout où elle sert : étiquettes simples et par règles, symboles de police, étiquettes, barres d'échelle et légendes des mises en page. La police proposée par défaut est installée sur le poste.
- SVG et images introuvables : relier au fichier trouvé près du projet ou en choisir un.
- Nouveau contrôle CAR-03 : SVG ou image pris hors du dossier du projet (hors bibliothèque QGIS), copié dans `symbols/` en un clic.
- SRC-01 : quand plusieurs couches d'un même dossier se retrouvent ensemble ailleurs, un seul bouton « Relink all » ; choix dans une liste quand plusieurs fichiers conviennent, sélecteur de fichier quand aucun n'est trouvé.
- Bouton « Undo last repair » (polices, SVG, couches, chemins relatifs ; l'enregistrement d'une couche temporaire ne s'annule pas).
- Sauvegardes : les 20 dernières copies par projet sont gardées, sans collision de noms.

## 0.1.0 (08/12/2026)

- Moteur de contrôle indépendant de l'interface (registre `@check`, instantané du projet en données simples).
- Contrôles : SRC-01 source introuvable, SRC-02 chemins absolus, SRC-03 données sur un autre lecteur ou un partage réseau, SRC-04 couche temporaire, SRC-05 services en ligne, SRC-06 mot de passe de base stocké dans le projet, CAR-01 police non installée (étiquettes, symboles de police, mises en page), CAR-02 SVG ou image introuvable (styles, images de mise en page), SCR-01 couche sans SCR, PRJ-01 projet non enregistré.
- Réparations : relier une couche à un fichier de même nom trouvé près du projet, passer en chemins relatifs, enregistrer une couche temporaire en GeoPackage. Copie de sauvegarde du projet avant chaque réparation.
- Panneau ancrable et rapport HTML ; export JSON.
